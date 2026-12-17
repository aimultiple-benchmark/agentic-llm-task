import json
import sys
from heapq import heappop, heappush


STATUS = {
    state: {"status": state}
    for state in (
        "held", "expired", "rejected", "confirmed", "cancelled",
        "conflict", "missing", "idempotency_conflict",
    )
}


def process_trace(trace):
    stock = trace["initial"].copy()
    reservations = {}
    held_items = {}
    deadlines = []
    saved_requests = {}
    results = []

    for op in trace["operations"]:
        now = op.get("now", 0)
        while deadlines and deadlines[0][0] <= now:
            _, rid = heappop(deadlines)
            # IDs cannot be reused, so a removed basket is already settled.
            items = held_items.pop(rid, None)
            if items is not None:
                for sku, quantity in items.items():
                    stock[sku] += quantity
                reservations[rid] = "expired"

        kind = op["op"]
        if kind == "available":
            results.append({"available": stock[op["sku"]]})
            continue

        rid = op["reservation_id"]
        key = op.get("request_id")
        if kind == "reserve":
            items = op["items"]
            ttl = op.get("ttl")

        if key is not None:
            # Input baskets are immutable here. Dict equality ignores key order.
            command = (kind, rid, ttl, items) if kind == "reserve" else (kind, rid)
            saved = saved_requests.get(key)
            if saved is not None:
                results.append(saved[1] if command == saved[0] else STATUS["idempotency_conflict"])
                continue

        if kind == "reserve":
            if rid in reservations:
                state = "conflict"
            else:
                for sku, quantity in items.items():
                    if stock[sku] < quantity:
                        state = "rejected"
                        break
                else:
                    if ttl == 0:
                        state = "expired"
                    else:
                        state = "held"
                        for sku, quantity in items.items():
                            stock[sku] -= quantity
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
                    for sku, quantity in basket.items():
                        stock[sku] += quantity
                    state = "cancelled"
                reservations[rid] = state

        result = STATUS[state]
        if key is not None:
            saved_requests[key] = (command, result)
        results.append(result)

    return {"results": results, "available": stock, "reservations": reservations}


def run():
    stdout = sys.stdout.buffer
    for line in sys.stdin.buffer:
        if not line.strip():
            continue
        request = json.loads(line)
        response = {"id": request["id"], "output": process_trace(request["input"])}
        stdout.write(json.dumps(response, separators=(",", ":")).encode("ascii") + b"\n")
        stdout.flush()


if __name__ == "__main__":
    run()
