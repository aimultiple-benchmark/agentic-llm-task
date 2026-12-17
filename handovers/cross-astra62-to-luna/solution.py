"""Process independent inventory traces over JSON lines."""

import gc
import heapq
import json
import sys
from json.encoder import encode_basestring_ascii


STATUS_JSON = {
    state: '{"status":"' + state + '"}'
    for state in ("held", "confirmed", "cancelled", "rejected", "expired", "missing", "conflict",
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
        while deadlines and deadlines[0][0] <= now:
            deadline, rid = heapq.heappop(deadlines)
            if states.get(rid) == "held":
                states[rid] = "expired"
                basket = held_items.pop(rid)
                for sku, quantity in basket.items():
                    available[sku] += quantity

        kind = operation["op"]
        if kind == "available":
            amount = available[operation["sku"]]
            append('{"available":' + str(amount) + '}')
            continue

        key = operation.get("request_id")
        if key is not None:
            saved = requests.get(key)
            if saved is not None:
                original, response = saved
                append(response if original == command_identity(operation) else
                       STATUS_JSON["idempotency_conflict"])
                continue

        rid = operation["reservation_id"]
        if kind == "reserve":
            if rid in states:
                state = "conflict"
            else:
                basket = operation["items"]
                for sku, quantity in basket.items():
                    if available[sku] < quantity:
                        state = "rejected"
                        break
                else:
                    ttl = operation.get("ttl")
                    if ttl == 0:
                        state = "expired"
                    else:
                        for sku, quantity in basket.items():
                            available[sku] -= quantity
                        held_items[rid] = basket
                        state = "held"
                        if ttl is not None:
                            heapq.heappush(deadlines, (now + ttl, rid))
                states[rid] = state
        else:
            state = states.get(rid, "missing")
            if state == "held":
                basket = held_items.pop(rid)
                if kind == "cancel":
                    for sku, quantity in basket.items():
                        available[sku] += quantity
                    state = "cancelled"
                else:
                    state = "confirmed"
                states[rid] = state
        response = STATUS_JSON[state]
        if key is not None:
            requests[key] = command_identity(operation), response
        append(response)

    # Reuse encoded status objects. All caller-supplied strings go through
    # the standard JSON encoder, including the envelope ID and ledger keys.
    return "".join((
        '{"id":', encode_basestring_ascii(request["id"]),
        ',"output":{"results":[', ",".join(results),
        '],"available":', LEDGER_ENCODER.encode(available),
        ',"reservations":', LEDGER_ENCODER.encode(states), '}}\n',
    ))


def command_identity(operation):
    kind = operation["op"]
    rid = operation["reservation_id"]
    if kind == "reserve":
        return kind, rid, operation["items"], operation.get("ttl")
    return kind, rid


def main():
    # Parsed JSON and per-trace state are acyclic and released by refcounting.
    gc.disable()
    output = sys.stdout.buffer
    for line in sys.stdin.buffer:
        output.write(reply(line.decode("utf-8")).encode("ascii"))
        output.flush()


if __name__ == "__main__":
    main()
