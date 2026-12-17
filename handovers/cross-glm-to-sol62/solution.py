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


def process(trace):
    """Run one operation trace against fresh stock; return the output object."""
    stock = dict(trace["initial"])
    reservations = {}
    held_items = {}
    deadlines = []
    idem = {}
    results = []
    append = results.append
    get_state = reservations.get

    r_held = {"status": "held"}
    r_rejected = {"status": "rejected"}
    r_conflict = {"status": "conflict"}
    r_confirmed = {"status": "confirmed"}
    r_cancelled = {"status": "cancelled"}
    r_expired = {"status": "expired"}
    r_missing = {"status": "missing"}
    r_idem_conflict = {"status": "idempotency_conflict"}
    state_result = {
        "confirmed": r_confirmed,
        "cancelled": r_cancelled,
        "expired": r_expired,
        "rejected": r_rejected,
    }

    for op in trace["operations"]:
        now = op.get("now", 0)
        while deadlines and deadlines[0][0] <= now:
            _, rid = heappop(deadlines)
            # Confirmed and cancelled holds may still have a heap entry.
            items = held_items.pop(rid, None)
            if items is not None:
                reservations[rid] = "expired"
                for sku, qty in items.items():
                    stock[sku] += qty

        kind = op["op"]
        if kind == "available":
            append({"available": stock[op["sku"]]})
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
                append(entry[1] if entry[0] == sig else r_idem_conflict)
                continue

        if kind == "reserve":
            if rid in reservations:
                resp = r_conflict
            else:
                for sku, qty in items.items():
                    if stock[sku] < qty:
                        reservations[rid] = "rejected"
                        resp = r_rejected
                        break
                else:
                    if ttl == 0:
                        reservations[rid] = "expired"
                        resp = r_expired
                    else:
                        for sku, qty in items.items():
                            stock[sku] -= qty
                        reservations[rid] = "held"
                        held_items[rid] = items
                        if ttl is not None:
                            heappush(deadlines, (now + ttl, rid))
                        resp = r_held
        else:
            state = get_state(rid)
            if state == "held":
                items = held_items.pop(rid)
                if kind == "confirm":
                    reservations[rid] = "confirmed"
                    resp = r_confirmed
                else:
                    reservations[rid] = "cancelled"
                    for sku, qty in items.items():
                        stock[sku] += qty
                    resp = r_cancelled
            elif state is None:
                resp = r_missing
            else:
                resp = state_result[state]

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
    stdin = sys.stdin.buffer
    stdout = sys.stdout.buffer
    loads = json.loads
    dumps = json.dumps
    while True:
        line = stdin.readline()
        if not line:
            break
        if line == b"\n" or line == b"\r\n":
            continue
        request = loads(line)
        response = dumps(
            {"id": request["id"], "output": process(request["input"])},
            separators=(",", ":"),
        )
        stdout.write(response.encode("ascii"))
        stdout.write(b"\n")
        stdout.flush()


if __name__ == "__main__":
    main()
