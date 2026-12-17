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
IDEMPOTENCY_CONFLICT = STATUS_JSON["idempotency_conflict"]
LEDGER_ENCODER = json.JSONEncoder(separators=(",", ":"))


def reply(line):
    request = json.loads(line)
    trace = request["input"]
    available = trace["initial"]
    states = {}
    held_items = {}
    requests = {}
    # Min-heap of (deadline, reservation ID) for holds that can still expire.
    # Entries are left behind when a hold leaves the held state and skipped on pop.
    deadlines = []
    results = []
    append = results.append

    for operation in trace["operations"]:
        now = operation["now"] if "now" in operation else 0
        # Release every hold whose deadline has been reached, before anything else.
        while deadlines and deadlines[0][0] <= now:
            rid = heappop(deadlines)[1]
            if states[rid] == "held":
                states[rid] = "expired"
                for sku, quantity in held_items.pop(rid):
                    available[sku] += quantity

        kind = operation["op"]
        if kind == "available":
            amount = available[operation["sku"]]
            append('{"available":' + str(amount) + '}')
            continue

        key = operation.get("request_id")
        rid = operation["reservation_id"]
        if kind == "reserve":
            items = operation["items"]
            ttl = operation["ttl"] if "ttl" in operation else None
            # Identity ignores the clock, so a retry is recognised at any later time.
            identity = ("reserve", rid, ttl, items)
            if key is not None:
                saved = requests.get(key)
                if saved is not None:
                    original, response = saved
                    # Parsed baskets compare independent of object-key ordering.
                    append(response if original == identity else IDEMPOTENCY_CONFLICT)
                    continue

            if rid in states:
                state = "conflict"
            else:
                basket = items.items()
                for sku, quantity in basket:
                    if available[sku] < quantity:
                        state = "rejected"
                        break
                else:
                    if ttl == 0:
                        # Already past its deadline: never takes stock.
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
            identity = (kind, rid)
            if key is not None:
                saved = requests.get(key)
                if saved is not None:
                    original, response = saved
                    append(response if original == identity else IDEMPOTENCY_CONFLICT)
                    continue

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
