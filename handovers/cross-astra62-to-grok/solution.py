"""Process independent inventory traces over JSON lines."""

import gc
import json
import sys
from heapq import heappop, heappush
from json.encoder import encode_basestring_ascii


STATUS_JSON = {
    state: '{"status":"' + state + '"}'
    for state in ("held", "confirmed", "cancelled", "rejected", "missing", "conflict",
                  "idempotency_conflict", "expired")
}
LEDGER_ENCODER = json.JSONEncoder(separators=(",", ":"))


def reply(line):
    request = json.loads(line)
    trace = request["input"]
    available = trace["initial"]
    states = {}
    held_items = {}
    requests = {}
    expire_at = []
    results = []
    append = results.append
    push_deadline = heappush
    pop_deadline = heappop

    for operation in trace["operations"]:
        now = operation.get("now", 0)
        while expire_at and expire_at[0][0] <= now:
            rid = pop_deadline(expire_at)[1]
            if states[rid] == "held":
                for sku, quantity in held_items.pop(rid):
                    available[sku] += quantity
                states[rid] = "expired"

        kind = operation["op"]
        if kind == "available":
            append('{"available":' + str(available[operation["sku"]]) + '}')
            continue

        key = operation.get("request_id")
        rid = operation["reservation_id"]
        if key is not None:
            if kind == "reserve":
                ident = (kind, rid, operation["items"], operation.get("ttl"))
            else:
                ident = (kind, rid)
            saved = requests.get(key)
            if saved is not None:
                original, response = saved
                # Identity ignores now and object-key order; missing TTL equals null.
                append(response if original == ident else STATUS_JSON["idempotency_conflict"])
                continue
        else:
            ident = None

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
                            push_deadline(expire_at, (now + ttl, rid))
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
            requests[key] = ident, response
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
