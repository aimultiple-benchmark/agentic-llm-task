"""Process independent inventory traces over JSON lines."""

import gc
import json
import sys
from heapq import heappop, heappush
from json.encoder import encode_basestring_ascii


STATUS_JSON = {
    state: '{"status":"' + state + '"}'
    for state in ("held", "confirmed", "cancelled", "rejected", "missing", "conflict",
                  "expired", "idempotency_conflict")
}
LEDGER_ENCODER = json.JSONEncoder(separators=(",", ":"))


def reply(line):
    request = json.loads(line)
    trace = request["input"]
    available = trace["initial"]
    states = {}
    held_items = {}
    expirations = []  # min-heap of (deadline, reservation_id) for live timed holds
    requests = {}
    results = []
    append = results.append

    for operation in trace["operations"]:
        # Injected logical clock only: release every held reservation whose
        # deadline is at or before now, ahead of any key or state handling.
        now = operation.get("now", 0)
        while expirations and expirations[0][0] <= now:
            rid = heappop(expirations)[1]
            if states[rid] == "held":
                states[rid] = "expired"
                for sku, quantity in held_items.pop(rid):
                    available[sku] += quantity

        kind = operation["op"]
        if kind == "available":
            amount = available[operation["sku"]]
            append('{"available":' + str(amount) + '}')
            continue

        rid = operation["reservation_id"]
        key = operation.get("request_id")
        if key is not None:
            # Command identity excludes now and request_id; for reserves it
            # includes the basket (key order insensitive) and TTL (null when
            # missing).
            if kind == "reserve":
                identity = (kind, rid, operation["items"], operation.get("ttl"))
            else:
                identity = (kind, rid)
            saved = requests.get(key)
            if saved is not None:
                original, response = saved
                # Cached responses replay without reapplying effects, so
                # retries never extend a deadline or resurrect a hold.
                append(response if original == identity
                       else STATUS_JSON["idempotency_conflict"])
                continue

        if kind == "reserve":
            if rid in states:
                state = "conflict"
            else:
                basket = tuple(operation["items"].items())
                for sku, quantity in basket:
                    if available[sku] < quantity:
                        state = "rejected"
                        break
                else:
                    ttl = operation.get("ttl")
                    if ttl == 0:
                        # Sufficient stock but an immediate deadline: record
                        # the attempt as expired without consuming stock.
                        state = "expired"
                    else:
                        for sku, quantity in basket:
                            available[sku] -= quantity
                        held_items[rid] = basket
                        if ttl is not None:
                            heappush(expirations, (now + ttl, rid))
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
            requests[key] = identity, response
        append(response)

    # The ledger is taken at the last operation's time: no sweep beyond it.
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
