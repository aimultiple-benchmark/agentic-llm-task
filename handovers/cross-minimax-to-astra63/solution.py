"""Process independent inventory reservation traces over JSON lines."""

import gc
import json
import sys
from heapq import heappop, heappush


# Reuse the serialized results for mutations, including cached replies.
STATUS = {
    state: '{"status":"' + state + '"}'
    for state in (
        "held", "confirmed", "cancelled", "expired", "rejected",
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
    append = results.append

    for op in req["operations"]:
        now = op.get("now", 0)
        while deadlines and deadlines[0][0] <= now:
            _, rid = heappop(deadlines)
            # IDs are never reused, so a stale deadline can safely be skipped.
            basket = held.pop(rid, None)
            if basket is not None:
                reservations[rid] = "expired"
                for sku, qty in basket.items():
                    stock[sku] += qty

        kind = op["op"]
        if kind == "available":
            append('{"available":' + str(stock[op["sku"]]) + '}')
            continue

        rid = op["reservation_id"]
        key = op.get("request_id")
        if key is not None:
            # Keep the original operation to compare baskets without sorting.
            cached = request_keys.get(key)
            if cached is not None:
                original, reply = cached
                if (original["op"] != kind or original["reservation_id"] != rid
                        or (kind == "reserve" and (
                            original.get("ttl") != op.get("ttl")
                            or original["items"] != op["items"]
                        ))):
                    reply = STATUS["idempotency_conflict"]
                append(reply)
                continue

        if kind == "reserve":
            if rid in reservations:
                state = "conflict"
            else:
                items = op["items"]
                for sku, qty in items.items():
                    if stock[sku] < qty:
                        state = "rejected"
                        break
                else:
                    ttl = op.get("ttl")
                    if ttl == 0:
                        state = "expired"
                    else:
                        state = "held"
                        for sku, qty in items.items():
                            stock[sku] -= qty
                        held[rid] = items
                        if ttl is not None:
                            heappush(deadlines, (now + ttl, rid))
                reservations[rid] = state
        else:
            state = reservations.get(rid, "missing")
            if state == "held":
                basket = held.pop(rid)
                if kind == "confirm":
                    state = "confirmed"
                else:
                    state = "cancelled"
                    for sku, qty in basket.items():
                        stock[sku] += qty
                reservations[rid] = state

        reply = STATUS[state]
        if key is not None:
            request_keys[key] = (op, reply)
        append(reply)

    return (
        '{"results":[' + ",".join(results) + '],"available":'
        + json.dumps(stock, separators=(",", ":"))
        + ',"reservations":' + json.dumps(reservations, separators=(",", ":")) + '}'
    )


def main():
    # JSON trees and the trace-local indexes are acyclic. Avoid scanning them
    # for cycles while decoding thousands of short-lived operation dictionaries.
    gc.disable()
    for line in sys.stdin:
        req = json.loads(line)
        output = process(req["input"])
        sys.stdout.write('{"id":' + json.dumps(req["id"]) + ',"output":' + output + '}\n')
        sys.stdout.flush()


if __name__ == "__main__":
    main()
