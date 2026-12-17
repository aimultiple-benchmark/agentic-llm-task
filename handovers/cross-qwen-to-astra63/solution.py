"""Process independent inventory traces over a flushed JSON-lines stream."""
import gc
import json
import sys
from heapq import heappop, heappush


# Reuse encoded results for the small set of possible mutation responses.
STATUS = {s: '{"status":"' + s + '"}' for s in (
    "held", "confirmed", "cancelled", "expired", "rejected",
    "missing", "conflict", "idempotency_conflict",
)}
encode = json.JSONEncoder(ensure_ascii=False, separators=(",", ":")).encode


def process(req):
    trace = req["input"]
    available = trace["initial"]
    operations = trace["operations"]
    states = {}
    holds = {}
    deadlines = []
    requests = {}
    results = []
    append = results.append

    # Later deadlines cannot affect any operation or the final ledger.
    end = operations[-1].get("now", 0) if operations else 0
    for cmd in operations:
        now = end and cmd.get("now", 0)
        while deadlines and deadlines[0][0] <= now:
            _, rid = heappop(deadlines)
            # IDs are never reused. Confirmation and cancellation remove
            # the basket, so their pending deadlines are harmless.
            basket = holds.pop(rid, None)
            if basket is not None:
                states[rid] = "expired"
                for sku, qty in basket.items():
                    available[sku] += qty

        op = cmd["op"]
        if op == "available":
            append('{"available":' + str(available[cmd["sku"]]) + '}')
            continue

        rid = cmd["reservation_id"]
        key = cmd.get("request_id")
        if key is not None:
            saved = requests.get(key)
            if saved is not None:
                # Compare only on replay. The clock is never part of identity.
                first, response = saved
                if first["op"] != op or first["reservation_id"] != rid:
                    response = STATUS["idempotency_conflict"]
                elif op == "reserve" and (
                    first.get("ttl") != cmd.get("ttl") or first["items"] != cmd["items"]
                ):
                    response = STATUS["idempotency_conflict"]
                append(response)
                continue

        if op == "reserve":
            if rid in states:
                status = "conflict"
            else:
                items = cmd["items"]
                pairs = items.items()
                for sku, qty in pairs:
                    if available[sku] < qty:
                        status = "rejected"
                        break
                else:
                    ttl = cmd.get("ttl")
                    if ttl == 0:
                        status = "expired"
                    else:
                        status = "held"
                        for sku, qty in pairs:
                            available[sku] -= qty
                        holds[rid] = items
                        if ttl is not None and (deadline := now + ttl) <= end:
                            heappush(deadlines, (deadline, rid))
                states[rid] = status
        else:
            status = states.get(rid, "missing")
            if status == "held":
                basket = holds.pop(rid)
                if op == "cancel":
                    status = "cancelled"
                    for sku, qty in basket.items():
                        available[sku] += qty
                else:
                    status = "confirmed"
                states[rid] = status

        response = STATUS[status]
        append(response)
        if key is not None:
            requests[key] = (cmd, response)

    return ('{"id":' + encode(req["id"])
            + ',"output":{"results":[' + ",".join(results)
            + '],"available":' + encode(available)
            + ',"reservations":' + encode(states) + '}}\n').encode()


def main():
    gc.disable()  # Trace data is acyclic.
    stdout = sys.stdout.buffer
    for line in sys.stdin.buffer:
        stdout.write(process(json.loads(line)))
        stdout.flush()


if __name__ == "__main__":
    main()
