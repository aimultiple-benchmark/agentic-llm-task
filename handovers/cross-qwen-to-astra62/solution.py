"""Process independent inventory traces over a flushed JSON-lines stream."""

import gc
import json
import sys
from heapq import heappop, heappush


# Only fixed status fragments are shared. Identifiers go through the JSON encoder.
STATUS = {state: '{"status":"' + state + '"}' for state in (
    "held", "confirmed", "cancelled", "rejected", "expired", "conflict",
    "missing", "idempotency_conflict",
)}
encode_json = json.JSONEncoder(separators=(",", ":")).encode


def process(request):
    trace = request["input"]
    stock = trace["initial"]
    states = {}
    holds = {}
    deadlines = []
    requests = {}
    results = []

    for command in trace["operations"]:
        now = command.get("now", 0)
        while deadlines and deadlines[0][0] <= now:
            _, rid = heappop(deadlines)
            # Confirm and cancel remove the basket, invalidating its queued deadline.
            basket = holds.pop(rid, None)
            if basket is not None:
                states[rid] = "expired"
                for sku, quantity in basket.items():
                    stock[sku] += quantity

        op = command["op"]
        if op == "available":
            results.append('{"available":' + str(stock[command["sku"]]) + "}")
            continue

        rid = command["reservation_id"]
        key = command.get("request_id")
        if op == "reserve":
            items = command["items"]
            ttl = command.get("ttl")
            if key is not None:
                fingerprint = (op, rid, items, ttl)
        elif key is not None:
            fingerprint = (op, rid)

        if key is not None:
            saved = requests.get(key)
            if saved is not None:
                results.append(saved[1] if saved[0] == fingerprint else STATUS["idempotency_conflict"])
                continue

        if op == "reserve":
            if rid in states:
                state = "conflict"
            else:
                entries = items.items()
                for sku, quantity in entries:
                    if stock[sku] < quantity:
                        state = "rejected"
                        break
                else:
                    if ttl == 0:
                        state = "expired"
                    else:
                        for sku, quantity in entries:
                            stock[sku] -= quantity
                        state = "held"
                        holds[rid] = items
                        if ttl is not None:
                            heappush(deadlines, (now + ttl, rid))
                states[rid] = state
        else:
            state = states.get(rid, "missing")
            if state == "held":
                basket = holds.pop(rid)
                if op == "cancel":
                    for sku, quantity in basket.items():
                        stock[sku] += quantity
                    state = "cancelled"
                else:
                    state = "confirmed"
                states[rid] = state

        result = STATUS[state]
        results.append(result)
        if key is not None:
            requests[key] = (fingerprint, result)

    return ('{"id":' + encode_json(request["id"])
            + ',"output":{"results":[' + ",".join(results)
            + '],"available":' + encode_json(stock)
            + ',"reservations":' + encode_json(states) + '}}\n').encode()


def main():
    # Parsed JSON trees and the per-trace indexes contain no cycles.
    gc.disable()
    output = sys.stdout.buffer
    for line in sys.stdin.buffer:
        if len(line) < 3:
            continue
        output.write(process(json.loads(line)))
        output.flush()


if __name__ == "__main__":
    main()
