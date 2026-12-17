"""Streaming inventory reservation engine."""

import json
import sys
from heapq import heappop, heappush


# Operation results have a fixed shape, so their JSON can be assembled directly.
_HELD = '{"status":"held"}'
_CONFIRMED = '{"status":"confirmed"}'
_CANCELLED = '{"status":"cancelled"}'
_REJECTED = '{"status":"rejected"}'
_EXPIRED = '{"status":"expired"}'
_CONFLICT = '{"status":"conflict"}'
_MISSING = '{"status":"missing"}'
_IDEMPOTENCY_CONFLICT = '{"status":"idempotency_conflict"}'
_STATE_RESULTS = {
    "held": _HELD,
    "confirmed": _CONFIRMED,
    "cancelled": _CANCELLED,
    "rejected": _REJECTED,
    "expired": _EXPIRED,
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

    for operation in data["operations"]:
        now = operation.get("now", 0)
        while deadlines and deadlines[0][0] <= now:
            _, reservation_id = heappop(deadlines)
            # An earlier confirm or cancel may have removed this hold.
            items = held.pop(reservation_id, None)
            if items is not None:
                for sku, quantity in items.items():
                    stock[sku] += quantity
                reservations[reservation_id] = "expired"

        op = operation["op"]

        if op == "available":
            append_result(f'{{"available":{stock[operation["sku"]]}}}')
            continue

        request_id = operation.get("request_id")
        reservation_id = operation["reservation_id"]
        is_reserve = op == "reserve"
        ttl = operation.get("ttl") if is_reserve else None
        items = operation["items"] if is_reserve else None
        if request_id is not None:
            identity = (op, reservation_id, items, ttl)
            saved = idempotency.get(request_id)
            if saved is not None:
                saved_identity, saved_result = saved
                append_result(
                    saved_result if saved_identity == identity else _IDEMPOTENCY_CONFLICT
                )
                continue

        if is_reserve:
            if reservation_id in reservations:
                result = _CONFLICT
            else:
                for sku, quantity in items.items():
                    if quantity > stock[sku]:
                        reservations[reservation_id] = "rejected"
                        result = _REJECTED
                        break
                else:
                    if ttl == 0:
                        reservations[reservation_id] = "expired"
                        result = _EXPIRED
                    else:
                        for sku, quantity in items.items():
                            stock[sku] -= quantity
                        reservations[reservation_id] = "held"
                        held[reservation_id] = items
                        if ttl is not None:
                            heappush(deadlines, (now + ttl, reservation_id))
                        result = _HELD

        else:  # confirm or cancel
            state = reservations.get(reservation_id)
            if state == "held":
                items = held.pop(reservation_id)
                if op == "confirm":
                    state = "confirmed"
                else:
                    for sku, quantity in items.items():
                        stock[sku] += quantity
                    state = "cancelled"
                reservations[reservation_id] = state
            result = _STATE_RESULTS.get(state, _MISSING)

        if request_id is not None:
            idempotency[request_id] = (identity, result)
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
