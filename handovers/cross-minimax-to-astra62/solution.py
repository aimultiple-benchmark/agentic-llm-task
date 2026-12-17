"""Process independent inventory traces on a request-supplied logical clock."""

import gc
from heapq import heappop, heappush
import json
import sys


STATUS = {
    state: '{"status":"' + state + '"}'
    for state in (
        "held", "confirmed", "cancelled", "rejected", "expired",
        "missing", "conflict", "idempotency_conflict",
    )
}


def process(req):
    stock = req["initial"].copy()
    reservations = {}
    held = {}
    deadlines = []
    request_keys = {}
    results = []

    for op in req["operations"]:
        now = op.get("now", 0)
        while deadlines and deadlines[0][0] <= now:
            _, rid = heappop(deadlines)
            # IDs are never reused, so stale entries can simply be discarded.
            basket = held.pop(rid, None)
            if basket is not None:
                for sku, qty in basket.items():
                    stock[sku] += qty
                reservations[rid] = "expired"

        kind = op["op"]
        if kind == "available":
            results.append('{"available":' + str(stock[op["sku"]]) + '}')
            continue

        rid = op["reservation_id"]
        key = op.get("request_id")
        if key is not None:
            signature = (kind, rid, op.get("items"), op.get("ttl"))
            previous = request_keys.get(key)
            if previous is not None:
                saved_signature, response = previous
                if signature != saved_signature:
                    response = STATUS["idempotency_conflict"]
                results.append(response)
                continue

        if kind == "reserve":
            if rid in reservations:
                state = "conflict"
            else:
                basket = op["items"]
                ttl = op.get("ttl")
                for sku, qty in basket.items():
                    if stock[sku] < qty:
                        state = "rejected"
                        break
                else:
                    if ttl == 0:
                        state = "expired"
                    else:
                        state = "held"
                        held[rid] = basket
                        for sku, qty in basket.items():
                            stock[sku] -= qty
                        if ttl is not None:
                            heappush(deadlines, (now + ttl, rid))
                reservations[rid] = state
        else:
            state = reservations.get(rid, "missing")
            if state == "held":
                basket = held.pop(rid)
                if kind == "cancel":
                    for sku, qty in basket.items():
                        stock[sku] += qty
                    state = "cancelled"
                else:
                    state = "confirmed"
                reservations[rid] = state

        response = STATUS[state]
        if key is not None:
            request_keys[key] = (signature, response)
        results.append(response)

    return (
        '{"results":[' + ",".join(results) + '],"available":' + json.dumps(stock)
        + ',"reservations":' + json.dumps(reservations) + '}'
    )


def main():
    # Parsed JSON and trace state are acyclic and reclaimed by reference counting.
    gc.disable()
    for line in sys.stdin:
        req = json.loads(line)
        output = process(req["input"])
        sys.stdout.write('{"id":' + json.dumps(req["id"]) + ',"output":' + output + '}\n')
        sys.stdout.flush()


if __name__ == "__main__":
    main()
