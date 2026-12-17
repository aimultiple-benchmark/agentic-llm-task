"""Inventory reservation engine.

Reads one JSON request per stdin line ({"id": str, "input": trace}) and
writes exactly one flushed JSON response line per request
({"id": str, "output": {"results", "available", "reservations"}}) before
reading the next request. See TASK.md for the full contract.
"""

import gc
import json
import sys


def process(trace):
    """Run one operation trace against fresh stock; return the output object."""
    stock = dict(trace["initial"])
    reservations = {}
    held_items = {}
    idem = {}
    results = []
    append = results.append
    get_state = reservations.get

    r_held = {"status": "held"}
    r_rejected = {"status": "rejected"}
    r_conflict = {"status": "conflict"}
    r_confirmed = {"status": "confirmed"}
    r_cancelled = {"status": "cancelled"}
    r_missing = {"status": "missing"}
    r_idem_conflict = {"status": "idempotency_conflict"}
    state_result = {
        "confirmed": r_confirmed,
        "cancelled": r_cancelled,
        "rejected": r_rejected,
    }

    for op in trace["operations"]:
        kind = op["op"]
        if kind == "reserve":
            rid = op["reservation_id"]
            key = op.get("request_id")
            if key is not None:
                sig = (kind, rid, op["items"])
                entry = idem.get(key)
                if entry is not None:
                    append(entry[1] if entry[0] == sig else r_idem_conflict)
                    continue
            if rid in reservations:
                resp = r_conflict
            else:
                items = op["items"]
                short = False
                for sku, qty in items.items():
                    if stock[sku] < qty:
                        short = True
                        break
                if short:
                    reservations[rid] = "rejected"
                    resp = r_rejected
                else:
                    for sku, qty in items.items():
                        stock[sku] -= qty
                    reservations[rid] = "held"
                    held_items[rid] = items
                    resp = r_held
            append(resp)
            if key is not None:
                idem[key] = (sig, resp)
        elif kind == "confirm":
            rid = op["reservation_id"]
            key = op.get("request_id")
            if key is not None:
                sig = (kind, rid)
                entry = idem.get(key)
                if entry is not None:
                    append(entry[1] if entry[0] == sig else r_idem_conflict)
                    continue
            state = get_state(rid)
            if state is None:
                resp = r_missing
            elif state == "held":
                reservations[rid] = "confirmed"
                resp = r_confirmed
            else:
                resp = state_result[state]
            append(resp)
            if key is not None:
                idem[key] = (sig, resp)
        elif kind == "cancel":
            rid = op["reservation_id"]
            key = op.get("request_id")
            if key is not None:
                sig = (kind, rid)
                entry = idem.get(key)
                if entry is not None:
                    append(entry[1] if entry[0] == sig else r_idem_conflict)
                    continue
            state = get_state(rid)
            if state is None:
                resp = r_missing
            elif state == "held":
                reservations[rid] = "cancelled"
                for sku, qty in held_items.pop(rid).items():
                    stock[sku] += qty
                resp = r_cancelled
            else:
                resp = state_result[state]
            append(resp)
            if key is not None:
                idem[key] = (sig, resp)
        else:  # "available"
            append({"available": stock[op["sku"]]})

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