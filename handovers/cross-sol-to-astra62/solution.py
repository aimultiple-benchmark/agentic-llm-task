"""Inventory reservation engine using a JSON-lines protocol."""

from __future__ import annotations

from heapq import heappop, heappush
import json
import sys
from typing import Any

_NO_REQUEST_ID = object()


def process_trace(request: dict[str, Any]) -> dict[str, Any]:
    """Process one independent operation trace."""
    available = request["initial"].copy()
    states: dict[str, str] = {}
    # Only held reservations can ever return stock, so no item data is needed
    # for reservations after they are confirmed or cancelled.
    held_items: dict[str, dict[str, int]] = {}
    deadlines: list[tuple[int, str]] = []
    # request_id -> (operation, reservation_id, reserve items, TTL, first response)
    idempotency: dict[
        str, tuple[str, str, dict[str, int] | None, int | None, dict[str, str]]
    ] = {}
    results: list[dict[str, Any]] = []

    for operation in request["operations"]:
        now = operation.get("now", 0)
        while deadlines and deadlines[0][0] <= now:
            _, due_id = heappop(deadlines)
            # Confirm and cancel remove the basket. IDs are never reused.
            basket = held_items.pop(due_id, None)
            if basket is not None:
                for sku, quantity in basket.items():
                    available[sku] += quantity
                states[due_id] = "expired"

        op = operation["op"]

        if op == "available":
            results.append({"available": available[operation["sku"]]})
            continue

        reservation_id = operation["reservation_id"]
        ttl = operation.get("ttl") if op == "reserve" else None
        request_id = operation.get("request_id", _NO_REQUEST_ID)
        keyed = request_id is not _NO_REQUEST_ID
        if keyed:
            saved = idempotency.get(request_id)
            if saved is not None:
                saved_op, saved_reservation_id, saved_items, saved_ttl, saved_result = saved
                identical = (
                    op == saved_op
                    and reservation_id == saved_reservation_id
                    and ttl == saved_ttl
                    and (op != "reserve" or operation["items"] == saved_items)
                )
                if identical:
                    results.append(saved_result)
                else:
                    results.append({"status": "idempotency_conflict"})
                continue

        if op == "reserve":
            if reservation_id in states:
                result = {"status": "conflict"}
            else:
                items = operation["items"]
                # Check the complete basket before deducting anything.
                for sku, quantity in items.items():
                    if available[sku] < quantity:
                        states[reservation_id] = "rejected"
                        result = {"status": "rejected"}
                        break
                else:
                    if ttl == 0:
                        states[reservation_id] = "expired"
                        result = {"status": "expired"}
                    else:
                        for sku, quantity in items.items():
                            available[sku] -= quantity
                        states[reservation_id] = "held"
                        held_items[reservation_id] = items
                        if ttl is not None:
                            heappush(deadlines, (now + ttl, reservation_id))
                        result = {"status": "held"}

        elif op == "confirm":
            state = states.get(reservation_id)
            if state is None:
                result = {"status": "missing"}
            elif state == "held":
                states[reservation_id] = "confirmed"
                del held_items[reservation_id]
                result = {"status": "confirmed"}
            else:
                result = {"status": state}

        else:  # cancel is the only remaining valid operation
            state = states.get(reservation_id)
            if state is None:
                result = {"status": "missing"}
            elif state == "held":
                items = held_items.pop(reservation_id)
                for sku, quantity in items.items():
                    available[sku] += quantity
                states[reservation_id] = "cancelled"
                result = {"status": "cancelled"}
            else:
                result = {"status": state}

        results.append(result)
        if keyed:
            idempotency[request_id] = (
                op,
                reservation_id,
                operation["items"] if op == "reserve" else None,
                ttl,
                result,
            )

    return {
        "results": results,
        "available": available,
        "reservations": states,
    }


def main() -> None:
    stdin = sys.stdin.buffer
    stdout = sys.stdout.buffer
    dumps = json.dumps
    loads = json.loads

    while True:
        line = stdin.readline()
        if not line:
            return

        envelope = loads(line)
        response = {
            "id": envelope["id"],
            "output": process_trace(envelope["input"]),
        }
        encoded = dumps(
            response, ensure_ascii=False, separators=(",", ":")
        ).encode("utf-8")
        stdout.write(encoded)
        stdout.write(b"\n")
        stdout.flush()


if __name__ == "__main__":
    main()
