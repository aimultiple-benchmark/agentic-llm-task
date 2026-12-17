"""Inventory reservation engine.

Reads one JSON request per stdin line ({"id": str, "input": trace}) and
writes exactly one flushed JSON response line per request
({"id": str, "output": {"results", "available", "reservations"}}) before
reading the next request. See TASK.md for the full contract.
"""

import gc
from heapq import heappop, heappush
import json
import sys


STATES = (
    "held", "confirmed", "cancelled", "expired", "rejected",
    "conflict", "missing", "idempotency_conflict",
)


def process(trace):
    """Run one operation trace against fresh stock; return the output object."""
    responses = {state: {"status": state} for state in STATES}
    return _run(trace, responses, lambda qty: {"available": qty})


def _run(trace, responses, available_result):
    """Use the caller's result format for both live and cached responses."""
    stock = dict(trace["initial"])
    reservations = {}
    held_items = {}
    idem = {}
    results = []
    append = results.append
    get_state = reservations.get

    deadlines = []
    for op in trace["operations"]:
        now = op.get("now", 0)
        while deadlines and deadlines[0][0] <= now:
            _, rid = heappop(deadlines)
            # IDs are never reused, so a stale deadline can safely be skipped.
            items = held_items.pop(rid, None)
            if items is not None:
                reservations[rid] = "expired"
                for sku, qty in items.items():
                    stock[sku] += qty

        kind = op["op"]
        if kind == "available":
            append(available_result(stock[op["sku"]]))
            continue

        rid = op["reservation_id"]
        key = op.get("request_id")
        if kind == "reserve":
            items = op["items"]
            ttl = op.get("ttl")
        if key is not None:
            sig = (kind, rid, items, ttl) if kind == "reserve" else (kind, rid)
            entry = idem.get(key)
            if entry is not None:
                append(entry[1] if entry[0] == sig else responses["idempotency_conflict"])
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
                        for sku, qty in items.items():
                            stock[sku] -= qty
                        state = "held"
                        held_items[rid] = items
                        if ttl is not None:
                            heappush(deadlines, (now + ttl, rid))
                reservations[rid] = state
        else:
            state = get_state(rid, "missing")
            if state == "held":
                items = held_items.pop(rid)
                if kind == "confirm":
                    state = "confirmed"
                else:
                    state = "cancelled"
                    for sku, qty in items.items():
                        stock[sku] += qty
                reservations[rid] = state

        resp = responses[state]
        append(resp)
        if key is not None:
            idem[key] = (sig, resp)

    return {
        "results": results,
        "available": stock,
        "reservations": reservations,
    }


def main():
    gc.disable()
    stdout = sys.stdout.buffer
    decode = json.JSONDecoder().decode
    # The output contains only acyclic dictionaries, lists and scalar values.
    encode = json.JSONEncoder(check_circular=False, separators=(",", ":")).encode
    # Serialize each fixed status once. Only integer quantities are formatted
    # directly, and the JSON encoder handles every user-supplied string.
    responses = {state: encode({"status": state}) for state in STATES}

    def available_result(qty):
        return '{"available":%d}' % qty

    for line in sys.stdin.buffer:
        if line == b"\n" or line == b"\r\n":
            continue
        request = decode(line.decode())
        output = _run(request["input"], responses, available_result)
        response = (
            '{"id":' + encode(request["id"])
            + ',"output":{"results":[' + ",".join(output["results"])
            + '],"available":' + encode(output["available"])
            + ',"reservations":' + encode(output["reservations"]) + '}}'
        )
        stdout.write(response.encode("ascii"))
        stdout.write(b"\n")
        stdout.flush()


if __name__ == "__main__":
    main()
