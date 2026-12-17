"""Streaming inventory reservation engine."""

import json
import sys
from heapq import heappop, heappush


def process_trace(data):
    """Process one independent trace and return its output object."""
    available = data["initial"].copy()
    reservations = {}
    held_items = {}
    deadlines = []
    idempotency = {}
    results = []
    responses = {
        status: {"status": status}
        for status in (
            "held", "confirmed", "cancelled", "rejected", "expired",
            "missing", "conflict", "idempotency_conflict",
        )
    }

    for operation in data["operations"]:
        now = operation.get("now", 0)
        while deadlines and deadlines[0][0] <= now:
            _, expired_id = heappop(deadlines)
            # A confirmation or cancellation can leave a stale heap entry.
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
        if kind == "reserve":
            items = operation["items"]
            ttl = operation.get("ttl")

        request_id = operation.get("request_id")
        if request_id is not None:
            # Dict equality compares reserve items regardless of key order.
            identity = (kind, reservation_id, items, ttl) if kind == "reserve" else (kind, reservation_id)
            saved = idempotency.get(request_id)
            if saved is not None:
                command, response = saved
                results.append(response if command == identity else responses["idempotency_conflict"])
                continue

        state = reservations.get(reservation_id)
        if kind == "reserve":
            if state is not None:
                status = "conflict"
            else:
                for sku, quantity in items.items():
                    if available[sku] < quantity:
                        status = "rejected"
                        break
                else:
                    if ttl == 0:
                        status = "expired"
                    else:
                        for sku, quantity in items.items():
                            available[sku] -= quantity
                        held_items[reservation_id] = items
                        status = "held"
                        if ttl is not None:
                            heappush(deadlines, (now + ttl, reservation_id))
                reservations[reservation_id] = status
        elif state == "held":
            basket = held_items.pop(reservation_id)
            if kind == "cancel":
                for sku, quantity in basket.items():
                    available[sku] += quantity
                status = "cancelled"
            else:  # confirm
                status = "confirmed"
            reservations[reservation_id] = status
        else:
            status = state if state is not None else "missing"

        response = responses[status]
        if request_id is not None:
            idempotency[request_id] = (identity, response)
        results.append(response)

    return {"results": results, "available": available, "reservations": reservations}


def main():
    output = sys.stdout
    encode = json.JSONEncoder(separators=(",", ":")).encode
    for line in sys.stdin.buffer:
        if line.isspace():
            continue
        request = json.loads(line)
        response = {"id": request["id"], "output": process_trace(request["input"])}
        output.write(encode(response) + "\n")
        output.flush()


if __name__ == "__main__":
    main()
