import gc
import json
import sys
from heapq import heappop, heappush


# Mutation results come from a fixed vocabulary. Encode each just once.
STATUS_JSON = {
    state: json.dumps({"status": state}, separators=(",", ":"))
    for state in (
        "held", "rejected", "expired", "confirmed", "cancelled",
        "conflict", "missing", "idempotency_conflict",
    )
}
encode = json.JSONEncoder(ensure_ascii=False, separators=(",", ":")).encode


def process(req):
    inp = req["input"]
    stock = inp["initial"].copy()
    reservations = {}
    held_items = {}
    deadlines = []
    idem = {}
    results = []
    append = results.append

    for op in inp["operations"]:
        now = op.get("now", 0)
        # IDs cannot be reused, so a stale deadline can never hit a new hold.
        while deadlines and deadlines[0][0] <= now:
            _, rid = heappop(deadlines)
            basket = held_items.pop(rid, None)
            if basket is not None:
                for sku, qty in basket.items():
                    stock[sku] += qty
                reservations[rid] = "expired"

        kind = op["op"]
        if kind == "available":
            append('{"available":' + str(stock[op["sku"]]) + '}')
            continue

        rid = op["reservation_id"]
        key = op.get("request_id")
        if key is not None:
            # Input baskets are never mutated. Dict equality ignores SKU order.
            command = (kind, rid, op.get("items"), op.get("ttl"))
            saved = idem.get(key)
            if saved is not None:
                append(saved[1] if saved[0] == command else STATUS_JSON["idempotency_conflict"])
                continue

        if kind == "reserve":
            if rid in reservations:
                state = "conflict"
            else:
                items = op["items"]
                ttl = op.get("ttl")
                for sku, qty in items.items():
                    if stock[sku] < qty:
                        state = "rejected"
                        break
                else:
                    if ttl == 0:
                        state = "expired"
                    else:
                        for sku, qty in items.items():
                            stock[sku] -= qty
                        state = "held"
                        held_items[rid] = items
                        if ttl is not None:
                            heappush(deadlines, (now + ttl, rid))
                reservations[rid] = state
        else:
            state = reservations.get(rid, "missing")
            if state == "held":
                basket = held_items.pop(rid)
                if kind == "confirm":
                    state = "confirmed"
                else:
                    for sku, qty in basket.items():
                        stock[sku] += qty
                    state = "cancelled"
                reservations[rid] = state

        response = STATUS_JSON[state]
        if key is not None:
            idem[key] = (command, response)
        append(response)

    return "".join((
        '{"id":', encode(req["id"]), ',"output":{"results":[',
        ",".join(results), '],"available":', encode(stock),
        ',"reservations":', encode(reservations), '}}\n',
    ))


def run():
    # All per-request objects are acyclic and freed by reference counting.
    gc.disable()
    stdout = sys.stdout.buffer
    for line in sys.stdin.buffer:
        if line.strip():
            response = process(json.loads(line))
            stdout.write(response.encode("utf-8", "backslashreplace"))
            stdout.flush()


if __name__ == "__main__":
    run()
