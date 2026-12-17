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
    requests = {}
    expiring = []
    results = []
    append = results.append

    for operation in trace["operations"]:
        now = operation.get("now", 0)
        # Expire held reservations whose deadline has passed before any other
        # handling, including idempotency-key checks.
        while expiring and expiring[0][0] <= now:
            rid = heappop(expiring)[1]
            if states.get(rid) == "held":
                for sku, quantity in held_items.pop(rid).items():
                    available[sku] += quantity
                states[rid] = "expired"

        kind = operation["op"]
        if kind == "available":
            amount = available[operation["sku"]]
            append('{"available":' + str(amount) + '}')
            continue

        key = operation.get("request_id")
        if key is not None:
            saved = requests.get(key)
            if saved is not None:
                identity, response = saved
                # Command identity excludes now/request_id; reserve identity adds
                # its basket (order-insensitive dict equality) and TTL.
                current = (kind, operation["reservation_id"],
                           operation.get("items"), operation.get("ttl"))
                append(response if identity == current else STATUS_JSON["idempotency_conflict"])
                continue

        rid = operation["reservation_id"]
        if kind == "reserve":
            if rid in states:
                state = "conflict"
            else:
                items = operation["items"]
                insufficient = False
                for sku, quantity in items.items():
                    if available[sku] < quantity:
                        insufficient = True
                        break
                if insufficient:
                    state = "rejected"
                elif operation.get("ttl") == 0:
                    # Zero-TTL holds expire immediately without consuming stock.
                    state = "expired"
                else:
                    for sku, quantity in items.items():
                        available[sku] -= quantity
                    held_items[rid] = items
                    ttl = operation.get("ttl")
                    if ttl is not None:
                        heappush(expiring, (now + ttl, rid))
                    state = "held"
                states[rid] = state
        else:
            state = states.get(rid, "missing")
            if state == "held":
                items = held_items.pop(rid)
                if kind == "cancel":
                    for sku, quantity in items.items():
                        available[sku] += quantity
                    state = "cancelled"
                else:
                    state = "confirmed"
                states[rid] = state
        response = STATUS_JSON[state]
        if key is not None:
            requests[key] = ((kind, rid, operation.get("items"),
                              operation.get("ttl")), response)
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
