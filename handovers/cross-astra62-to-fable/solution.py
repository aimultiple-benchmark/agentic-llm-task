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
    held_items = {}      # rid -> basket items view, only while held
    requests = {}        # request_id -> (command identity, response)
    deadlines = []       # heap of (deadline, rid) for held reservations with a TTL
    results = []
    append = results.append

    for operation in trace["operations"]:
        now = operation.get("now", 0)

        # Expire holds whose deadline has passed, before anything else.
        if deadlines and deadlines[0][0] <= now:
            while deadlines and deadlines[0][0] <= now:
                _, rid = heappop(deadlines)
                basket = held_items.pop(rid, None)
                if basket is not None:
                    for sku, quantity in basket:
                        available[sku] += quantity
                    states[rid] = "expired"

        kind = operation["op"]
        if kind == "available":
            append('{"available":' + str(available[operation["sku"]]) + '}')
            continue

        rid = operation["reservation_id"]
        key = operation.get("request_id")
        if key is not None:
            # Command identity: op, reservation ID, items and TTL (missing TTL is null).
            # `now` and the key itself are excluded; dict equality ignores key order.
            if kind == "reserve":
                command = (kind, rid, operation["items"], operation.get("ttl"))
            else:
                command = (kind, rid, None, None)
            saved = requests.get(key)
            if saved is not None:
                original, response = saved
                append(response if original == command else STATUS_JSON["idempotency_conflict"])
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
                        if ttl is not None:
                            heappush(deadlines, (now + ttl, rid))
                        state = "held"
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
            requests[key] = command, response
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
