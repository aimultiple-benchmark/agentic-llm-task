import gc
import json
import sys
from heapq import heappop, heappush


S_HELD = {"status": "held"}
S_REJECTED = {"status": "rejected"}
S_CONFLICT = {"status": "conflict"}
S_CONFIRMED = {"status": "confirmed"}
S_CANCELLED = {"status": "cancelled"}
S_EXPIRED = {"status": "expired"}
S_MISSING = {"status": "missing"}
S_IDEM_CONFLICT = {"status": "idempotency_conflict"}
TERMINAL_RESPONSES = {
    response["status"]: response
    for response in (S_REJECTED, S_CONFIRMED, S_CANCELLED, S_EXPIRED)
}


def run():
    stdin = sys.stdin.buffer
    write = sys.stdout.buffer.write
    flush = sys.stdout.buffer.flush
    loads = json.loads
    encode = json.JSONEncoder(ensure_ascii=False, separators=(",", ":")).encode

    for line in stdin:
        if line.isspace():
            continue
        req = loads(line)
        inp = req["input"]

        stock = inp["initial"]
        results = []
        reservations = {}
        held_items = {}
        deadlines = []
        idem = {}
        res_append = results.append

        for op in inp["operations"]:
            if deadlines:
                now = op.get("now", 0)
                while deadlines and deadlines[0][0] <= now:
                    _, expired_id = heappop(deadlines)
                    # Confirmed and cancelled holds leave stale heap entries.
                    expired_items = held_items.pop(expired_id, None)
                    if expired_items is not None:
                        reservations[expired_id] = "expired"
                        for sku, qty in expired_items.items():
                            stock[sku] += qty

            kind = op["op"]
            if kind == "available":
                res_append({"available": stock[op["sku"]]})
                continue

            rid = op["reservation_id"]
            key = op.get("request_id")
            if kind == "reserve":
                items = op["items"]
                ttl = op.get("ttl")

            if key is not None:
                # Dict equality compares baskets regardless of SKU key order.
                command = (kind, rid, ttl, items) if kind == "reserve" else (kind, rid)
                saved = idem.get(key)
                if saved is not None:
                    res_append(saved[1] if saved[0] == command else S_IDEM_CONFLICT)
                    continue

            if kind == "reserve":
                if rid in reservations:
                    result = S_CONFLICT
                else:
                    for sku, qty in items.items():
                        if stock[sku] < qty:
                            reservations[rid] = "rejected"
                            result = S_REJECTED
                            break
                    else:
                        if ttl == 0:
                            reservations[rid] = "expired"
                            result = S_EXPIRED
                        else:
                            for sku, qty in items.items():
                                stock[sku] -= qty
                            reservations[rid] = "held"
                            held_items[rid] = items
                            result = S_HELD
                            if ttl is not None:
                                heappush(deadlines, (op.get("now", 0) + ttl, rid))
            else:  # confirm or cancel
                items = held_items.pop(rid, None)
                if items is None:
                    result = TERMINAL_RESPONSES.get(reservations.get(rid), S_MISSING)
                elif kind == "confirm":
                    reservations[rid] = "confirmed"
                    result = S_CONFIRMED
                else:
                    for sku, qty in items.items():
                        stock[sku] += qty
                    reservations[rid] = "cancelled"
                    result = S_CANCELLED
            if key is not None:
                idem[key] = (command, result)
            res_append(result)

        out = {
            "id": req["id"],
            "output": {
                "results": results,
                "available": stock,
                "reservations": reservations,
            },
        }
        response = encode(out) + "\n"
        write(response.encode("utf-8", errors="backslashreplace"))
        flush()


if __name__ == "__main__":
    # Parsed JSON and the per-trace state are acyclic, so refcounting suffices.
    gc.disable()
    run()
