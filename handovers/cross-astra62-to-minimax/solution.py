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
    available = dict(trace["initial"])
    states = {}
    held_items = {}
    heap = []
    requests = {}
    results = []
    append = results.append

    def expire_to(now):
        while heap and heap[0][0] <= now:
            _, rid = heappop(heap)
            if states.get(rid) != "held":
                continue
            basket = held_items.pop(rid)
            for sku, qty in basket:
                available[sku] += qty
            states[rid] = "expired"

    for operation in trace["operations"]:
        kind = operation["op"]
        now = operation.get("now", 0)
        expire_to(now)

        if kind == "available":
            append('{"available":' + str(available[operation["sku"]]) + '}')
            continue

        key = operation.get("request_id")
        op_id = None
        if key is not None:
            op_id = dict(operation)
            op_id.pop("now", None)
            op_id.setdefault("ttl", None)
            saved = requests.get(key)
            if saved is not None:
                saved_id, response = saved
                append(response if op_id == saved_id else STATUS_JSON["idempotency_conflict"])
                continue

        rid = operation["reservation_id"]
        if kind == "reserve":
            if rid in states:
                state = "conflict"
            else:
                basket = operation["items"].items()
                sufficient = True
                for sku, qty in basket:
                    if available[sku] < qty:
                        sufficient = False
                        break
                if not sufficient:
                    states[rid] = state = "rejected"
                else:
                    ttl = operation.get("ttl")
                    if ttl == 0:
                        states[rid] = state = "expired"
                    else:
                        for sku, qty in basket:
                            available[sku] -= qty
                        held_items[rid] = basket
                        if ttl is not None:
                            heappush(heap, (now + ttl, rid))
                        states[rid] = state = "held"
        else:
            state = states.get(rid, "missing")
            if state == "held":
                basket = held_items.pop(rid)
                if kind == "cancel":
                    for sku, qty in basket:
                        available[sku] += qty
                    state = "cancelled"
                else:
                    state = "confirmed"
                states[rid] = state

        response = STATUS_JSON[state]
        if key is not None:
            requests[key] = op_id, response
        append(response)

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
