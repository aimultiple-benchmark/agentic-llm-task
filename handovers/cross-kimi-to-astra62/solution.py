"""Process independent inventory traces using each operation's logical time."""

import json
import sys
from heapq import heappop, heappush


# Mutation results repeat frequently. Encode each once for reuse in the JSON
# results array, including when replaying a saved response.
STATUS_JSON = {
    state: json.dumps({"status": state}, separators=(",", ":"))
    for state in (
        "held", "confirmed", "cancelled", "expired", "rejected",
        "missing", "conflict", "idempotency_conflict",
    )
}
encode = json.JSONEncoder(separators=(",", ":")).encode


def process(request):
    trace = request["input"]
    stock = trace["initial"]
    states = {}
    holds = {}
    deadlines = []
    seen = {}
    results = []

    for op in trace["operations"]:
        now = op.get("now", 0)
        while deadlines and deadlines[0][0] <= now:
            _, expired_id = heappop(deadlines)
            # IDs are never reused. A missing basket was already confirmed
            # or cancelled while its deadline was still in the heap.
            basket = holds.pop(expired_id, None)
            if basket is not None:
                for sku, qty in basket.items():
                    stock[sku] += qty
                states[expired_id] = "expired"

        kind = op["op"]
        if kind == "available":
            results.append('{"available":%d}' % stock[op["sku"]])
            continue

        rid = op["reservation_id"]
        key = op.get("request_id")
        if key is not None:
            # Dict equality ignores basket ordering. Omitted and null TTLs
            # both decode to None here, and time is outside command identity.
            command = (kind, rid, op.get("items"), op.get("ttl"))
            saved = seen.get(key)
            if saved is not None:
                results.append(saved[1] if saved[0] == command else STATUS_JSON["idempotency_conflict"])
                continue

        if kind == "reserve":
            if rid in states:
                status = "conflict"
            else:
                items = op["items"]
                ttl = op.get("ttl")
                for sku, qty in items.items():
                    if stock[sku] < qty:
                        status = "rejected"
                        break
                else:
                    if ttl == 0:
                        status = "expired"
                    else:
                        for sku, qty in items.items():
                            stock[sku] -= qty
                        holds[rid] = items
                        status = "held"
                        if ttl is not None:
                            heappush(deadlines, (now + ttl, rid))
                states[rid] = status
        else:
            status = states.get(rid, "missing")
            if status == "held":
                items = holds.pop(rid)
                if kind == "confirm":
                    status = "confirmed"
                else:
                    for sku, qty in items.items():
                        stock[sku] += qty
                    status = "cancelled"
                states[rid] = status

        result = STATUS_JSON[status]
        if key is not None:
            seen[key] = (command, result)
        results.append(result)

    return "".join((
        '{"id":', encode(request["id"]), ',"output":{"results":[',
        ",".join(results), '],"available":', encode(stock),
        ',"reservations":', encode(states), '}}\n',
    ))


def main() -> None:
    out = sys.stdout.buffer
    for line in sys.stdin.buffer:
        if line != b"\n":
            out.write(process(json.loads(line)).encode("ascii"))
            out.flush()


if __name__ == "__main__":
    main()
