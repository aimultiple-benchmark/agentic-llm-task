"""Inventory reservation engine: reads JSON-lines requests from stdin, writes JSON-lines responses to stdout."""
import sys
import json


def process_trace(data):
    stock = dict(data["initial"])
    reservations = {}
    request_keys = {}
    results = []

    for op in data["operations"]:
        kind = op["op"]

        if kind == "reserve":
            rid = op["reservation_id"]
            items = op["items"]
            request_id = op.get("request_id")

            if request_id is not None:
                identity = ("reserve", rid, items)
                prior = request_keys.get(request_id)
                if prior is not None:
                    results.append(prior[1] if prior[0] == identity else {"status": "idempotency_conflict"})
                    continue

            if rid in reservations:
                result = {"status": "conflict"}
            elif len(items) == 1:
                ((sku, qty),) = items.items()
                if stock[sku] >= qty:
                    stock[sku] -= qty
                    reservations[rid] = ["held", items]
                    result = {"status": "held"}
                else:
                    reservations[rid] = ["rejected", items]
                    result = {"status": "rejected"}
            elif all(stock[sku] >= qty for sku, qty in items.items()):
                for sku, qty in items.items():
                    stock[sku] -= qty
                reservations[rid] = ["held", items]
                result = {"status": "held"}
            else:
                reservations[rid] = ["rejected", items]
                result = {"status": "rejected"}

            results.append(result)
            if request_id is not None:
                request_keys[request_id] = (identity, result)

        elif kind == "confirm":
            rid = op["reservation_id"]
            request_id = op.get("request_id")

            if request_id is not None:
                identity = ("confirm", rid)
                prior = request_keys.get(request_id)
                if prior is not None:
                    results.append(prior[1] if prior[0] == identity else {"status": "idempotency_conflict"})
                    continue

            entry = reservations.get(rid)
            if entry is None:
                result = {"status": "missing"}
            else:
                if entry[0] == "held":
                    entry[0] = "confirmed"
                result = {"status": entry[0]}

            results.append(result)
            if request_id is not None:
                request_keys[request_id] = (identity, result)

        elif kind == "cancel":
            rid = op["reservation_id"]
            request_id = op.get("request_id")

            if request_id is not None:
                identity = ("cancel", rid)
                prior = request_keys.get(request_id)
                if prior is not None:
                    results.append(prior[1] if prior[0] == identity else {"status": "idempotency_conflict"})
                    continue

            entry = reservations.get(rid)
            if entry is None:
                result = {"status": "missing"}
            else:
                if entry[0] == "held":
                    entry[0] = "cancelled"
                    for sku, qty in entry[1].items():
                        stock[sku] += qty
                result = {"status": entry[0]}

            results.append(result)
            if request_id is not None:
                request_keys[request_id] = (identity, result)

        else:  # available
            results.append({"available": stock[op["sku"]]})

    return {
        "results": results,
        "available": stock,
        "reservations": {rid: entry[0] for rid, entry in reservations.items()},
    }


def main():
    stdin = sys.stdin
    stdout = sys.stdout
    loads = json.loads
    dumps = json.dumps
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
        write(dumps({"id": request["id"], "output": output}))
        write("\n")
        flush()


if __name__ == "__main__":
    main()
