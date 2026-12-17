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
    requests = {}
    results = []
    append = results.append
    deadlines = []

    for operation in trace["operations"]:
        kind = operation["op"]

        # Only the injected clock; expiry runs before every other rule.
        now = operation.get("now", 0)
        while deadlines and deadlines[0][0] <= now:
            rid = heappop(deadlines)[1]
            if states[rid] == "held":
                basket = held_items.pop(rid)
                for sku, quantity in basket:
                    available[sku] += quantity
                states[rid] = "expired"

        if kind == "available":
            append('{"available":' + str(available[operation["sku"]]) + '}')
            continue

        key = operation.get("request_id")
        identity = None
        if key is not None:
            # Parsed command and basket dictionaries compare independent of key order.
            if kind == "reserve":
                identity = (kind, operation["reservation_id"],
                            tuple(sorted(operation["items"].items())), operation.get("ttl"))
            else:
                identity = (kind, operation["reservation_id"])
            saved = requests.get(key)
            if saved is not None:
                # Replays return the first response even after later expiry.
                append(saved[1] if saved[0] == identity else STATUS_JSON["idempotency_conflict"])
                continue

        rid = operation["reservation_id"]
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
                    if ttl is None or ttl > 0:
                        for sku, quantity in basket:
                            available[sku] -= quantity
                        held_items[rid] = basket
                        if ttl is not None:
                            heappush(deadlines, (now + ttl, rid))
                        state = "held"
                    else:
                        # Zero TTL expires at once without consuming stock.
                        state = "expired"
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
            requests[key] = identity, response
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