"""Process independent inventory traces over JSON lines."""

import gc
import json
import sys
from heapq import heappop, heappush
from json.encoder import encode_basestring_ascii


STATUS_JSON = {
    state: '{"status":"' + state + '"}'
    for state in ("held", "confirmed", "cancelled", "expired", "rejected", "missing", "conflict",
                  "idempotency_conflict")
}
LEDGER_ENCODER = json.JSONEncoder(separators=(",", ":"))


def reply(line):
    request = json.loads(line)
    trace = request["input"]
    available = trace["initial"]
    states = {}
    held_items = {}
    deadlines = []
    requests = {}
    results = []
    append = results.append

    for operation in trace["operations"]:
        now = operation.get("now", 0)
        # Even cached responses and conflicts advance the clock. IDs are never
        # reused, so a removed basket means this deadline can safely be skipped.
        while deadlines and deadlines[0][0] <= now:
            _, expired_id = heappop(deadlines)
            basket = held_items.pop(expired_id, None)
            if basket is not None:
                for sku, quantity in basket:
                    available[sku] += quantity
                states[expired_id] = "expired"

        kind = operation["op"]
        if kind == "available":
            amount = available[operation["sku"]]
            append('{"available":' + str(amount) + '}')
            continue

        rid = operation["reservation_id"]
        key = operation.get("request_id")
        if key is not None:
            saved = requests.get(key)
            if saved is not None:
                original, response = saved
                # Compare only on replay. Dict equality ignores basket key order.
                same = (original["op"] == kind and original["reservation_id"] == rid
                        and original.get("ttl") == operation.get("ttl")
                        and original.get("items") == operation.get("items"))
                append(response if same else STATUS_JSON["idempotency_conflict"])
                continue

        if kind == "reserve":
            if rid in states:
                state = "conflict"
            else:
                basket = operation["items"].items()
                for sku, quantity in basket:
                    if available[sku] < quantity:
                        state = "rejected"
                        break
                else:
                    ttl = operation.get("ttl")
                    if ttl == 0:
                        state = "expired"
                    else:
                        for sku, quantity in basket:
                            available[sku] -= quantity
                        held_items[rid] = basket
                        state = "held"
                        if ttl is not None:
                            heappush(deadlines, (now + ttl, rid))
                states[rid] = state
        else:
            state = states.get(rid, "missing")
            if state == "held":
                basket = held_items.pop(rid)
                if kind == "cancel":
                    for sku, quantity in basket:
                        available[sku] += quantity
                    state = "cancelled"
                else:
                    state = "confirmed"
                states[rid] = state
        response = STATUS_JSON[state]
        if key is not None:
            requests[key] = operation, response
        append(response)

    # Reuse encoded status objects. All caller-supplied strings go through
    # the standard JSON encoder, including the envelope ID and ledger keys.
    return "".join((
        '{"id":', encode_basestring_ascii(request["id"]),
        ',"output":{"results":[', ",".join(results),
        '],"available":', LEDGER_ENCODER.encode(available),
        ',"reservations":', LEDGER_ENCODER.encode(states), '}}\n',
    ))


def main():
    # Parsed JSON and per-trace state are acyclic and released by refcounting.
    gc.disable()
    output = sys.stdout.buffer
    for line in sys.stdin.buffer:
        output.write(reply(line.decode("utf-8")).encode("ascii"))
        output.flush()


if __name__ == "__main__":
    main()
