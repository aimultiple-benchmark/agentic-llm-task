"""Process independent inventory traces over JSON lines."""

import gc
import json
import sys
from heapq import heappop, heappush
from json.encoder import encode_basestring_ascii


# Reuse the serialized forms of the status results.
STATUS = {
    state: '{"status":"' + state + '"}'
    for state in ("held", "confirmed", "cancelled", "rejected", "missing",
                  "conflict", "idempotency_conflict", "expired")
}
encode_map = json.JSONEncoder(separators=(",", ":")).encode


def process(request):
    """Consume one decoded request and return its complete JSON response."""
    trace = request["input"]
    stock = trace["initial"]
    ledger = {}
    holds = {}
    expiring = []
    results = []
    held, rejected, conflict, expired = (
        STATUS["held"], STATUS["rejected"], STATUS["conflict"],
        STATUS["expired"])
    idempotency_conflict = STATUS["idempotency_conflict"]
    stock_results = {}
    operations = trace["operations"]
    first_request = {}
    now = 0
    for operation in operations:
        op_now = operation.get("now", 0)
        if op_now > now:
            now = op_now
            # Held reservations expire exactly when the clock reaches their
            # deadline; releases happen before any other effect of this
            # operation, including idempotency replays.
            while expiring and expiring[0][0] <= now:
                _, rid = heappop(expiring)
                items = holds.pop(rid, None)
                if items is not None:
                    for sku, quantity in items.items():
                        stock[sku] += quantity
                    ledger[rid] = "expired"

        op = operation["op"]
        if op == "available":
            quantity = stock[operation["sku"]]
            if quantity not in stock_results:
                stock_results[quantity] = f'{{"available":{quantity}}}'
            results.append(stock_results[quantity])
            continue

        rid = operation["reservation_id"]
        if "request_id" in operation:
            # Command identity covers the operation, reservation ID, basket
            # and TTL (missing TTL equals null) but never the clock, so a
            # retry neither extends a deadline nor recreates a hold.
            if op == "reserve":
                identity = (op, rid, frozenset(operation["items"].items()),
                            operation.get("ttl"))
            else:
                identity = (op, rid)
            # Each operation produces one result, so one index identifies both
            # the original command and its response, including failed attempts.
            index = len(results)
            first = first_request.setdefault(operation["request_id"],
                                             (index, identity))
            if first[0] != index:
                if first[1] == identity:
                    results.append(results[first[0]])
                else:
                    results.append(idempotency_conflict)
                continue

        if op == "reserve":
            if rid in ledger:
                results.append(conflict)
                continue

            # Validate the entire basket before making the first deduction.
            items = operation["items"]
            for sku, quantity in items.items():
                if stock[sku] < quantity:
                    ledger[rid] = "rejected"
                    results.append(rejected)
                    break
            else:
                ttl = operation.get("ttl")
                if ttl == 0:
                    # A zero-TTL reservation never consumes stock.
                    ledger[rid] = "expired"
                    results.append(expired)
                else:
                    for sku, quantity in items.items():
                        stock[sku] -= quantity
                    holds[rid] = items
                    ledger[rid] = "held"
                    if ttl is not None:
                        heappush(expiring, (now + ttl, rid))
                    results.append(held)
        else:
            state = ledger.get(rid, "missing")
            if state == "held":
                items = holds.pop(rid)
                if op == "confirm":
                    state = "confirmed"
                else:
                    for sku, quantity in items.items():
                        stock[sku] += quantity
                    state = "cancelled"
                ledger[rid] = state
            results.append(STATUS[state])

    return "".join((
        '{"id":', encode_basestring_ascii(request["id"]),
        ',"output":{"results":[', ",".join(results),
        '],"available":', encode_map(stock),
        ',"reservations":', encode_map(ledger), '}}\n',
    ))


def main():
    # Decoded JSON and the per-trace containers are acyclic.
    gc.disable()
    output = sys.stdout.buffer
    sys.stdin.reconfigure(encoding="utf-8", newline="\n")
    for line in sys.stdin:
        response = process(json.loads(line))
        del line
        output.write(response.encode("ascii"))
        output.flush()


if __name__ == "__main__":
    main()
