"""Streaming inventory reservation engine."""

from heapq import heappop, heappush
import json
import sys


def process_trace(data):
    """Process one independent trace and return its output object."""
    available = data["initial"].copy()
    reservations = {}
    held_items = {}
    deadlines = []
    idempotency = {}
    results = []

    for operation in data["operations"]:
        now = operation.get("now", 0)
        while deadlines and deadlines[0][0] <= now:
            _, expired_id = heappop(deadlines)
            # Confirm and cancel remove the basket. IDs are never reused.
            basket = held_items.pop(expired_id, None)
            if basket is not None:
                for sku, quantity in basket.items():
                    available[sku] += quantity
                reservations[expired_id] = "expired"

        kind = operation["op"]
        if kind == "available":
            results.append({"available": available[operation["sku"]]})
            continue

        reservation_id = operation["reservation_id"]
        items = operation.get("items")
        ttl = operation.get("ttl")
        request_id = operation.get("request_id")
        if request_id is not None:
            # Dictionary equality compares basket contents regardless of key order.
            identity = (kind, reservation_id, items, ttl)
            saved = idempotency.get(request_id)
            if saved is not None:
                response = saved[1] if saved[0] == identity else {"status": "idempotency_conflict"}
                results.append(response)
                continue

        if kind == "reserve":
            if reservation_id in reservations:
                state = "conflict"
            else:
                for sku, quantity in items.items():
                    if available[sku] < quantity:
                        state = "rejected"
                        break
                else:
                    if ttl == 0:
                        state = "expired"
                    else:
                        state = "held"
                        for sku, quantity in items.items():
                            available[sku] -= quantity
                        held_items[reservation_id] = items
                        if ttl is not None:
                            heappush(deadlines, (now + ttl, reservation_id))
                reservations[reservation_id] = state
        else:
            state = reservations.get(reservation_id, "missing")
            if state == "held":
                basket = held_items.pop(reservation_id)
                if kind == "confirm":
                    state = "confirmed"
                else:
                    state = "cancelled"
                    for sku, quantity in basket.items():
                        available[sku] += quantity
                reservations[reservation_id] = state

        response = {"status": state}
        if request_id is not None:
            idempotency[request_id] = (identity, response)
        results.append(response)

    return {"available": available, "reservations": reservations, "results": results}


def main():
    output = sys.stdout.buffer
    for line in sys.stdin.buffer:
        if not line.strip():
            continue
        request = json.loads(line)
        response = {"id": request["id"], "output": process_trace(request["input"])}
        wire = json.dumps(response, ensure_ascii=False, separators=(",", ":"))
        output.write(wire.encode("utf-8", errors="backslashreplace"))
        output.write(b"\n")
        output.flush()


if __name__ == "__main__":
    main()
