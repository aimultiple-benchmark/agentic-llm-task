import sys
import json


S_HELD = {"status": "held"}
S_REJECTED = {"status": "rejected"}
S_CONFLICT = {"status": "conflict"}
S_CONFIRMED = {"status": "confirmed"}
S_CANCELLED = {"status": "cancelled"}
S_MISSING = {"status": "missing"}
S_IDEM_CONFLICT = {"status": "idempotency_conflict"}


def run():
    stdin = sys.stdin.buffer
    write = sys.stdout.buffer.write
    flush = sys.stdout.buffer.flush
    loads = json.loads
    dumps = json.dumps

    for line in stdin:
        if not line.strip():
            continue
        req = loads(line)
        inp = req["input"]

        stock = dict(inp["initial"])
        results = []
        reservations = {}
        held_items = {}
        idem = {}
        res_append = results.append

        for op in inp["operations"]:
            kind = op["op"]
            if kind == "reserve":
                rid = op["reservation_id"]
                items = op["items"]
                key = op.get("request_id")
                if key is not None:
                    fp = (kind, rid, frozenset(items.items()))
                    saved = idem.get(key)
                    if saved is not None:
                        res_append(saved[1] if saved[0] == fp else S_IDEM_CONFLICT)
                        continue
                else:
                    fp = None
                if rid in reservations:
                    result = S_CONFLICT
                else:
                    ok = True
                    for sku, qty in items.items():
                        if stock[sku] < qty:
                            ok = False
                            break
                    if ok:
                        for sku, qty in items.items():
                            stock[sku] -= qty
                        reservations[rid] = "held"
                        held_items[rid] = items
                        result = S_HELD
                    else:
                        reservations[rid] = "rejected"
                        result = S_REJECTED
                if key is not None:
                    idem[key] = (fp, result)
                res_append(result)
            elif kind == "confirm" or kind == "cancel":
                rid = op["reservation_id"]
                key = op.get("request_id")
                if key is not None:
                    fp = (kind, rid)
                    saved = idem.get(key)
                    if saved is not None:
                        res_append(saved[1] if saved[0] == fp else S_IDEM_CONFLICT)
                        continue
                else:
                    fp = None
                state = reservations.get(rid)
                if state == "held":
                    if kind == "confirm":
                        reservations[rid] = "confirmed"
                        held_items.pop(rid, None)
                        result = S_CONFIRMED
                    else:
                        for sku, qty in held_items.pop(rid).items():
                            stock[sku] += qty
                        reservations[rid] = "cancelled"
                        result = S_CANCELLED
                elif state is None:
                    result = S_MISSING
                else:
                    result = {"status": state}
                if key is not None:
                    idem[key] = (fp, result)
                res_append(result)
            else:  # available
                res_append({"available": stock[op["sku"]]})

        out = {
            "id": req["id"],
            "output": {
                "results": results,
                "available": stock,
                "reservations": reservations,
            },
        }
        write(dumps(out, ensure_ascii=False).encode() + b"\n")
        flush()


if __name__ == "__main__":
    run()
