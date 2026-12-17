"""Process independent inventory traces over JSON lines."""

import gc
import json
from heapq import heappop, heappush
import sys
from json.encoder import encode_basestring_ascii


STATUS_JSON = {
    state: '{"status":"' + state + '"}'
    for state in ("held", "confirmed", "cancelled", "rejected", "expired", "missing",
                  "conflict", "idempotency_conflict")
}
LEDGER_ENCODER = json.JSONEncoder(separators=(",", ":"))


def reply(line):
    request = json.loads(line)
    trace = request["input"]
    available = trace["initial"]
    states = {}
    held_items = {}
    requests = {}
    # Min-heap of (deadline, reservation ID) for held reservations with a TTL.
    # Entries for holds confirmed or cancelled first are skipped when popped.
    deadlines = []
    results = []
    append = results.append

    for operation in trace["operations"]:
        if deadlines:
            now = operation.get("now", 0)
            while deadlines and deadlines[0][0] <= now:
                expiring = heappop(deadlines)[1]
                basket = held_items.pop(expiring, None)
                if basket is not None:
                    for sku, quantity in basket:
                        available[sku] += quantity
                    states[expiring] = "expired"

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
                # Identity excludes the clock; a missing TTL equals null. Parsed
                # basket dictionaries compare independent of key order.
                if (original["op"] != kind or original["reservation_id"] != rid
                        or original.get("items") != operation.get("items")
                        or original.get("ttl") != operation.get("ttl")):
                    response = STATUS_JSON["idempotency_conflict"]
                append(response)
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
