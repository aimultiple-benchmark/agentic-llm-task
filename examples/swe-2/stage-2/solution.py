import sys
import json


S_HELD = {"status": "held"}
S_REJECTED = {"status": "rejected"}
S_CONFLICT = {"status": "conflict"}
S_CONFIRMED = {"status": "confirmed"}
S_CANCELLED = {"status": "cancelled"}
S_MISSING = {"status": "missing"}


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
        res_append = results.append

        for op in inp["operations"]:
            kind = op["op"]
            if kind == "reserve":
                rid = op["reservation_id"]
                if rid in reservations:
                    res_append(S_CONFLICT)
                    continue
                items = op["items"]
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
                    res_append(S_HELD)
                else:
                    reservations[rid] = "rejected"
                    res_append(S_REJECTED)
            elif kind == "confirm":
                rid = op["reservation_id"]
                state = reservations.get(rid)
                if state == "held":
                    reservations[rid] = "confirmed"
                    held_items.pop(rid, None)
                    res_append(S_CONFIRMED)
                elif state is None:
                    res_append(S_MISSING)
                else:
                    res_append({"status": state})
            elif kind == "cancel":
                rid = op["reservation_id"]
                state = reservations.get(rid)
                if state == "held":
                    for sku, qty in held_items.pop(rid).items():
                        stock[sku] += qty
                    reservations[rid] = "cancelled"
                    res_append(S_CANCELLED)
                elif state is None:
                    res_append(S_MISSING)
                else:
                    res_append({"status": state})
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
