"""Process independent inventory traces over JSON lines."""

import gc
import json
import sys
from heapq import heappop, heappush
from json.encoder import encode_basestring_ascii


STATUS_JSON = {
    state: '{"status":"' + state + '"}'
    for state in ("held", "confirmed", "cancelled", "rejected", "expired", "missing",
                  "conflict", "idempotency_conflict")
}
IDEMPOTENCY_CONFLICT_JSON = STATUS_JSON["idempotency_conflict"]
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
    status_json = STATUS_JSON
    conflict_json = IDEMPOTENCY_CONFLICT_JSON

    for operation in trace["operations"]:
        # Expire due holds on the injected clock before anything else, so even
        # cached or conflicting idempotent replays see the released stock.
        if deadlines:
            now = operation.get("now", 0)
            if deadlines[0][0] <= now:
                while True:
                    _, rid = heappop(deadlines)
                    if states[rid] == "held":
                        states[rid] = "expired"
                        for sku, quantity in held_items.pop(rid):
                            available[sku] += quantity
                    if not deadlines or deadlines[0][0] > now:
                        break

        kind = operation["op"]
        if kind == "available":
            append('{"available":' + str(available[operation["sku"]]) + '}')
            continue

        rid = operation["reservation_id"]
        key = operation.get("request_id")
        if key is not None:
            # Command identity excludes the clock; a missing TTL equals null.
            if kind == "reserve":
                identity = (kind, rid, operation["items"], operation.get("ttl"))
            else:
                identity = (kind, rid)
            saved = requests.get(key)
            if saved is not None:
                original, response = saved
                # Parsed command and basket dictionaries compare independent of key order.
                append(response if original == identity else conflict_json)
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
                            heappush(deadlines, (operation.get("now", 0) + ttl, rid))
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
        response = status_json[state]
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
    write = output.write
    flush = output.flush
    for line in sys.stdin.buffer:
        write(reply(line.decode("utf-8")).encode("ascii"))
        flush()


if __name__ == "__main__":
    main()
