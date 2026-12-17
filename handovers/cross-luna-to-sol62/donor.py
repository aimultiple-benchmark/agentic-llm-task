"""Streaming inventory reservation engine."""

import json
import sys


def process_trace(data):
    """Process one independent trace and return its output object."""
    initial = data["initial"]
    available = initial.copy()
    # reservation_id -> (state, item_pairs)
    reservations = {}
    # request_id -> (canonical command, original response)
    idempotency = {}
    results = []

    for operation in data["operations"]:
        kind = operation["op"]

        if kind == "reserve":
            reservation_id = operation["reservation_id"]
            has_request_id = "request_id" in operation
            if has_request_id:
                request_id = operation["request_id"]
                items = tuple(operation["items"].items())
                identity = (kind, reservation_id, frozenset(items))
                saved = idempotency.get(request_id)
                if saved is not None:
                    if saved[0] == identity:
                        results.append(saved[1])
                    else:
                        results.append({"status": "idempotency_conflict"})
                    continue
            else:
                items = tuple(operation["items"].items())

            if reservation_id in reservations:
                response = {"status": "conflict"}
                if has_request_id:
                    idempotency[request_id] = (identity, response)
                results.append(response)
                continue

            # Keep the pairs so cancellation can release the whole basket.
            if any(available[sku] < quantity for sku, quantity in items):
                reservations[reservation_id] = ("rejected", ())
                response = {"status": "rejected"}
            else:
                for sku, quantity in items:
                    available[sku] -= quantity
                reservations[reservation_id] = ("held", items)
                response = {"status": "held"}
            if has_request_id:
                idempotency[request_id] = (identity, response)
            results.append(response)

        elif kind == "confirm":
            reservation_id = operation["reservation_id"]
            has_request_id = "request_id" in operation
            if has_request_id:
                request_id = operation["request_id"]
                identity = (kind, reservation_id)
                saved = idempotency.get(request_id)
                if saved is not None:
                    if saved[0] == identity:
                        results.append(saved[1])
                    else:
                        results.append({"status": "idempotency_conflict"})
                    continue

            reservation = reservations.get(reservation_id)
            if reservation is None:
                response = {"status": "missing"}
            else:
                state, items = reservation
                if state == "held":
                    reservations[reservation_id] = ("confirmed", items)
                    state = "confirmed"
                response = {"status": state}
            if has_request_id:
                idempotency[request_id] = (identity, response)
            results.append(response)

        elif kind == "cancel":
            reservation_id = operation["reservation_id"]
            has_request_id = "request_id" in operation
            if has_request_id:
                request_id = operation["request_id"]
                identity = (kind, reservation_id)
                saved = idempotency.get(request_id)
                if saved is not None:
                    if saved[0] == identity:
                        results.append(saved[1])
                    else:
                        results.append({"status": "idempotency_conflict"})
                    continue

            reservation = reservations.get(reservation_id)
            if reservation is None:
                response = {"status": "missing"}
            else:
                state, items = reservation
                if state == "held":
                    for sku, quantity in items:
                        available[sku] += quantity
                    reservations[reservation_id] = ("cancelled", items)
                    state = "cancelled"
                response = {"status": state}
            if has_request_id:
                idempotency[request_id] = (identity, response)
            results.append(response)

        else:  # available
            results.append({"available": available[operation["sku"]]})

    return {
        "available": available,
        "reservations": {reservation_id: entry[0] for reservation_id, entry in reservations.items()},
        "results": results,
    }


def main():
    output = sys.stdout
    for line in sys.stdin.buffer:
        if not line.strip():
            continue
        request = json.loads(line)
        response = {"id": request["id"], "output": process_trace(request["input"])}
        output.write(json.dumps(response, ensure_ascii=False, separators=(",", ":")))
        output.write("\n")
        output.flush()


if __name__ == "__main__":
    main()
