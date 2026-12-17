"""Inventory reservation engine using a JSON-lines protocol."""

from __future__ import annotations

import json
import sys
from heapq import heappop, heappush
from typing import Any


def process_trace(request: dict[str, Any]) -> dict[str, Any]:
    """Process one independent operation trace."""
    available = request["initial"].copy()
    states: dict[str, str] = {}
    # Only held reservations can ever return stock, so no item data is needed
    # for reservations after they leave the held state.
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
            _, expired_id = heappop(deadlines)
            # Cancellation and confirmation remove the basket immediately.
            expired_items = held_items.pop(expired_id, None)
            if expired_items is not None:
                for sku, quantity in expired_items.items():
                    available[sku] += quantity
                states[expired_id] = "expired"

        op = operation["op"]

        if op == "available":
            results.append({"available": available[operation["sku"]]})
            continue

        reservation_id = operation["reservation_id"]
        request_id = operation.get("request_id")
        if request_id is not None:
            saved = idempotency.get(request_id)
            if saved is not None:
                saved_op, saved_id, saved_items, saved_ttl, saved_result = saved
                identical = (
                    op == saved_op
                    and reservation_id == saved_id
                    and (
                        op != "reserve"
                        or (
                            operation.get("ttl") == saved_ttl
                            and operation["items"] == saved_items
                        )
                    )
                )
                results.append(saved_result if identical else {"status": "idempotency_conflict"})
                continue

        if op == "reserve":
            items = operation["items"]
            ttl = operation.get("ttl")
            if reservation_id in states:
                status = "conflict"
            else:
                # Check the complete basket before deducting anything.
                for sku, quantity in items.items():
                    if available[sku] < quantity:
                        status = "rejected"
                        break
                else:
                    if ttl == 0:
                        status = "expired"
                    else:
                        status = "held"
                        for sku, quantity in items.items():
                            available[sku] -= quantity
                        held_items[reservation_id] = items
                        if ttl is not None:
                            heappush(deadlines, (now + ttl, reservation_id))
                states[reservation_id] = status
        else:
            items = ttl = None
            status = states.get(reservation_id, "missing")
            if status == "held":
                basket = held_items.pop(reservation_id)
                if op == "confirm":
                    status = "confirmed"
                else:
                    for sku, quantity in basket.items():
                        available[sku] += quantity
                    status = "cancelled"
                states[reservation_id] = status

        result = {"status": status}
        results.append(result)
        if request_id is not None:
            idempotency[request_id] = (op, reservation_id, items, ttl, result)

    return {
        "results": results,
        "available": available,
        "reservations": states,
    }


def main() -> None:
    stdin = sys.stdin.buffer
    stdout = sys.stdout.buffer
    # The response schema only contains acyclic lists and dictionaries.
    encode = json.JSONEncoder(check_circular=False, separators=(",", ":")).encode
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
        stdout.write((encode(response) + "\n").encode("ascii"))
        stdout.flush()


if __name__ == "__main__":
    main()
