"""Read inventory traces and write their results as JSON lines."""

import json
import sys
from heapq import heappop, heappush


def process_trace(data):
    stock = dict(data["initial"])
    reservations = {}
    held_items = {}
    deadlines = []
    request_keys = {}
    results = []
    status_results = {
        state: {"status": state}
        for state in (
            "held", "confirmed", "cancelled", "rejected", "expired",
            "missing", "conflict", "idempotency_conflict",
        )
    }

    for op in data["operations"]:
        now = op.get("now", 0)
        while deadlines and deadlines[0][0] <= now:
            _, rid = heappop(deadlines)
            # Confirm and cancel remove the basket, leaving a stale heap entry.
            items = held_items.pop(rid, None)
            if items is not None:
                reservations[rid] = "expired"
                for sku, qty in items.items():
                    stock[sku] += qty

        kind = op["op"]
        if kind == "available":
            results.append({"available": stock[op["sku"]]})
            continue

        rid = op["reservation_id"]
        request_id = op.get("request_id")
        if kind == "reserve":
            items = op["items"]
            ttl = op.get("ttl")

        if request_id is not None:
            identity = (kind, rid, items, ttl) if kind == "reserve" else (kind, rid)
            prior = request_keys.get(request_id)
            if prior is not None:
                results.append(prior[1] if prior[0] == identity else status_results["idempotency_conflict"])
                continue

        if kind == "reserve":
            if rid in reservations:
                state = "conflict"
            else:
                for sku, qty in items.items():
                    if stock[sku] < qty:
                        state = "rejected"
                        break
                else:
                    if ttl == 0:
                        state = "expired"
                    else:
                        state = "held"
                        for sku, qty in items.items():
                            stock[sku] -= qty
                        held_items[rid] = items
                        if ttl is not None:
                            heappush(deadlines, (now + ttl, rid))
                reservations[rid] = state
        else:
            state = reservations.get(rid, "missing")
            if state == "held":
                items = held_items.pop(rid)
                if kind == "confirm":
                    state = "confirmed"
                else:
                    state = "cancelled"
                    for sku, qty in items.items():
                        stock[sku] += qty
                reservations[rid] = state

        result = status_results[state]
        results.append(result)
        if request_id is not None:
            request_keys[request_id] = (identity, result)

    return {"results": results, "available": stock, "reservations": reservations}


def main():
    stdout = sys.stdout
    loads = json.loads
    encode = json.JSONEncoder(separators=(",", ":")).encode

    for line in sys.stdin:
        if line == "\n":
            continue
        request = loads(line)
        output = process_trace(request["input"])
        stdout.write(encode({"id": request["id"], "output": output}) + "\n")
        stdout.flush()


if __name__ == "__main__":
    main()
