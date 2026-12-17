"""Inventory reservation engine: reads JSON-lines requests from stdin, writes JSON-lines responses to stdout."""
import json
import sys
from heapq import heappop, heappush


def process_trace(data):
    stock = dict(data["initial"])
    reservations = {}
    held_items = {}
    deadlines = []
    request_keys = {}
    results = []

    def release(items):
        for sku, qty in items.items():
            stock[sku] += qty

    for op in data["operations"]:
        now = op.get("now", 0)
        while deadlines and deadlines[0][0] <= now:
            _, rid = heappop(deadlines)
            # Confirm and cancel remove the basket before its deadline.
            basket = held_items.pop(rid, None)
            if basket is not None:
                release(basket)
                reservations[rid] = "expired"

        kind = op["op"]
        if kind == "available":
            results.append({"available": stock[op["sku"]]})
            continue

        rid = op["reservation_id"]
        if kind == "reserve":
            items = op["items"]
            ttl = op.get("ttl")

        request_id = op.get("request_id")
        if request_id is not None:
            identity = (kind, rid, ttl, items) if kind == "reserve" else (kind, rid)
            prior = request_keys.get(request_id)
            if prior is not None:
                status = prior[1] if prior[0] == identity else "idempotency_conflict"
                results.append({"status": status})
                continue

        if kind == "reserve":
            if rid in reservations:
                status = "conflict"
            else:
                for sku, qty in items.items():
                    if stock[sku] < qty:
                        status = "rejected"
                        break
                else:
                    if ttl == 0:
                        status = "expired"
                    else:
                        status = "held"
                        for sku, qty in items.items():
                            stock[sku] -= qty
                        held_items[rid] = items
                        if ttl is not None:
                            heappush(deadlines, (now + ttl, rid))
                reservations[rid] = status
        else:
            status = reservations.get(rid, "missing")
            if status == "held":
                basket = held_items.pop(rid)
                if kind == "cancel":
                    release(basket)
                    status = "cancelled"
                else:
                    status = "confirmed"
                reservations[rid] = status

        results.append({"status": status})
        if request_id is not None:
            request_keys[request_id] = (identity, status)

    return {"results": results, "available": stock, "reservations": reservations}


def main():
    stdin = sys.stdin
    stdout = sys.stdout
    loads = json.loads
    encode = json.JSONEncoder(check_circular=False, separators=(",", ":")).encode
    write = stdout.write
    flush = stdout.flush

    while True:
        line = stdin.readline()
        if not line:
            break
        if line == "\n":
            continue
        request = loads(line)
        output = process_trace(request["input"])
        write(encode({"id": request["id"], "output": output}))
        write("\n")
        flush()


if __name__ == "__main__":
    main()
