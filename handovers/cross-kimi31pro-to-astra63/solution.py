"""Streaming inventory reservation engine."""

import gc
import json
import sys
from heapq import heappop, heappush


# Operation results have a fixed shape, so their JSON can be assembled directly.
_HELD = '{"status":"held"}'
_CONFIRMED = '{"status":"confirmed"}'
_CANCELLED = '{"status":"cancelled"}'
_EXPIRED = '{"status":"expired"}'
_REJECTED = '{"status":"rejected"}'
_CONFLICT = '{"status":"conflict"}'
_MISSING = '{"status":"missing"}'
_IDEMPOTENCY_CONFLICT = '{"status":"idempotency_conflict"}'
_STATE_RESULTS = {
    "held": _HELD,
    "confirmed": _CONFIRMED,
    "cancelled": _CANCELLED,
    "expired": _EXPIRED,
    "rejected": _REJECTED,
}


def _process_trace(data):
    """Return JSON result fragments and the two final ledger objects."""
    stock = data["initial"].copy()
    reservations = {}
    held = {}
    deadlines = []
    idempotency = {}
    results = []
    append_result = results.append

    operations = data["operations"]
    # No operation can observe a deadline beyond the end of this trace.
    last_now = operations[-1].get("now", 0) if operations else 0
    for operation in operations:
        now = operation.get("now", 0)
        while deadlines and deadlines[0][0] <= now:
            _, expired_id = heappop(deadlines)
            # IDs are never reused, so completed holds can be skipped lazily.
            basket = held.pop(expired_id, None)
            if basket is not None:
                for sku, quantity in basket.items():
                    stock[sku] += quantity
                reservations[expired_id] = "expired"

        op = operation["op"]

        if op == "available":
            append_result(f'{{"available":{stock[operation["sku"]]}}}')
            continue

        request_id = operation.get("request_id")
        reservation_id = operation["reservation_id"]
        if request_id is not None:
            saved = idempotency.get(request_id)
            if saved is not None:
                original, saved_result = saved
                identical = (
                    original["op"] == op
                    and original["reservation_id"] == reservation_id
                    and original.get("ttl") == operation.get("ttl")
                    and original.get("items") == operation.get("items")
                )
                append_result(saved_result if identical else _IDEMPOTENCY_CONFLICT)
                continue

        if op == "reserve":
            if reservation_id in reservations:
                result = _CONFLICT
            else:
                items = operation["items"]
                for sku, quantity in items.items():
                    if quantity > stock[sku]:
                        reservations[reservation_id] = "rejected"
                        result = _REJECTED
                        break
                else:
                    ttl = operation.get("ttl")
                    if ttl == 0:
                        reservations[reservation_id] = "expired"
                        result = _EXPIRED
                    else:
                        for sku, quantity in items.items():
                            stock[sku] -= quantity
                        reservations[reservation_id] = "held"
                        held[reservation_id] = items
                        if ttl is not None and (deadline := now + ttl) <= last_now:
                            heappush(deadlines, (deadline, reservation_id))
                        result = _HELD

        elif op == "confirm":
            state = reservations.get(reservation_id)
            if state is None:
                result = _MISSING
            else:
                if state == "held":
                    reservations[reservation_id] = "confirmed"
                    del held[reservation_id]
                    state = "confirmed"
                result = _STATE_RESULTS[state]

        else:  # cancel
            state = reservations.get(reservation_id)
            if state is None:
                result = _MISSING
            else:
                if state == "held":
                    for sku, quantity in held.pop(reservation_id).items():
                        stock[sku] += quantity
                    reservations[reservation_id] = "cancelled"
                    state = "cancelled"
                result = _STATE_RESULTS[state]

        if request_id is not None:
            idempotency[request_id] = (operation, result)
        append_result(result)

    return results, stock, reservations


def process_trace(data):
    """Process one independent trace and return its output object."""
    results, stock, reservations = _process_trace(data)
    return {
        "results": json.loads("[" + ",".join(results) + "]"),
        "available": stock,
        "reservations": reservations,
    }


def main():
    # JSON traces and the engine's per-request structures are acyclic.
    gc.disable()
    loads = json.loads
    encode = json.JSONEncoder(separators=(",", ":"), check_circular=False).encode
    stdin = sys.stdin.buffer
    stdout = sys.stdout.buffer

    for line in stdin:
        request = loads(line)
        results, stock, reservations = _process_trace(request["input"])
        response = (
            '{"id":' + encode(request["id"])
            + ',"output":{"results":[' + ",".join(results)
            + '],"available":' + encode(stock)
            + ',"reservations":' + encode(reservations) + "}}\n"
        )
        stdout.write(response.encode())
        stdout.flush()


if __name__ == "__main__":
    main()
