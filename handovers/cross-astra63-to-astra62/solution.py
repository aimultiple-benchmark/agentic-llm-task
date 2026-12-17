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
                  "expired", "conflict", "idempotency_conflict")
}
encode_map = json.JSONEncoder(separators=(",", ":")).encode


def process(request):
    """Consume one decoded request and return its complete JSON response."""
    trace = request["input"]
    stock = trace["initial"]
    ledger = {}
    holds = {}
    deadlines = []
    results = []
    held, rejected, conflict = STATUS["held"], STATUS["rejected"], STATUS["conflict"]
    stock_results = {}
    operations = trace["operations"]
    first_request = {}
    for operation in operations:
        now = operation.get("now", 0)
        while deadlines and deadlines[0][0] <= now:
            _, rid = heappop(deadlines)
            # Confirm and cancel already remove their baskets from holds.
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
            # Each operation produces one result, so one index identifies both
            # the original command and its response, including failed attempts.
            index = len(results)
            first = first_request.setdefault(operation["request_id"], index)
            if first != index:
                original = operations[first]
                if (original["op"] == op and original["reservation_id"] == rid
                        and (op != "reserve" or (
                            original.get("ttl") == operation.get("ttl")
                            and original["items"] == operation["items"]
                        ))):
                    results.append(results[first])
                else:
                    results.append(STATUS["idempotency_conflict"])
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
                    ledger[rid] = "expired"
                    results.append(STATUS["expired"])
                    continue
                if ttl is not None:
                    heappush(deadlines, (now + ttl, rid))
                for sku, quantity in items.items():
                    stock[sku] -= quantity
                holds[rid] = items
                ledger[rid] = "held"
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
