"""Process independent inventory traces over JSON lines."""

import gc
import heapq
import json
import sys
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
    results = []
    held, rejected, conflict = STATUS["held"], STATUS["rejected"], STATUS["conflict"]
    expired = STATUS["expired"]
    stock_results = {}
    operations = trace["operations"]
    first_request = {}
    # Pending deadlines as (deadline, reservation ID). Entries whose
    # reservation is no longer held are skipped when they surface.
    deadlines = []
    heappush, heappop = heapq.heappush, heapq.heappop
    for operation in operations:
        now = operation.get("now", 0)
        if deadlines and deadlines[0][0] <= now:
            while deadlines and deadlines[0][0] <= now:
                rid = heappop(deadlines)[1]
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

        if "request_id" in operation:
            # Each operation produces one result, so one index identifies both
            # the original command and its response, including failed attempts.
            index = len(results)
            first = first_request.setdefault(operation["request_id"], index)
            if first != index:
                # Identity ignores the clock; dict equality also ignores key
                # order inside the basket, and a missing TTL equals null.
                original = operations[first]
                if (original["op"] == op
                        and original["reservation_id"] == operation["reservation_id"]
                        and (op != "reserve" or (
                            original["items"] == operation["items"]
                            and original.get("ttl") == operation.get("ttl")))):
                    results.append(results[first])
                else:
                    results.append(STATUS["idempotency_conflict"])
                continue

        rid = operation["reservation_id"]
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
                    # Already past its deadline: never consumes stock.
                    ledger[rid] = "expired"
                    results.append(expired)
                    continue
                for sku, quantity in items.items():
                    stock[sku] -= quantity
                holds[rid] = items
                ledger[rid] = "held"
                results.append(held)
                if ttl is not None:
                    heappush(deadlines, (now + ttl, rid))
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
