"""Process independent inventory traces over JSON lines."""

import gc
import json
import sys
from heapq import heappop, heappush
from json.encoder import encode_basestring_ascii


INF = 1 << 60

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
    append = results.append
    ledger_get = ledger.get
    holds_pop = holds.pop
    held = STATUS["held"]
    confirmed = STATUS["confirmed"]
    cancelled = STATUS["cancelled"]
    rejected = STATUS["rejected"]
    conflict = STATUS["conflict"]
    expired = STATUS["expired"]
    idempotency_conflict = STATUS["idempotency_conflict"]
    status_map = STATUS
    stock_results = {}
    stock_results_get = stock_results.get
    operations = trace["operations"]
    first_request = {}
    first_setdefault = first_request.setdefault
    expiring = []
    by_deadline = {}
    by_deadline_get = by_deadline.get
    by_deadline_pop = by_deadline.pop
    next_deadline = INF

    for operation in operations:
        if expiring:
            now = operation.get("now", 0)
            if now >= next_deadline:
                while expiring and expiring[0] <= now:
                    for expired_rid in by_deadline_pop(heappop(expiring)):
                        items = holds_pop(expired_rid, None)
                        if items is not None:
                            for sku, quantity in items.items():
                                stock[sku] += quantity
                            ledger[expired_rid] = "expired"
                next_deadline = expiring[0] if expiring else INF

        op = operation["op"]
        if op == "available":
            quantity = stock[operation["sku"]]
            res = stock_results_get(quantity)
            if res is None:
                res = stock_results[quantity] = f'{{"available":{quantity}}}'
            append(res)
            continue

        request_id = operation.get("request_id")
        if request_id is not None:
            # Each operation produces one result, so one index identifies both
            # the original command and its response, including failed attempts.
            index = len(results)
            first = first_setdefault(request_id, index)
            if first != index:
                orig = operations[first]
                if (
                    orig["op"] == op
                    and orig["reservation_id"] == operation["reservation_id"]
                    and (
                        op != "reserve"
                        or (
                            orig["items"] == operation["items"]
                            and orig.get("ttl") == operation.get("ttl")
                        )
                    )
                ):
                    append(results[first])
                else:
                    append(idempotency_conflict)
                continue

        rid = operation["reservation_id"]
        if op == "reserve":
            if rid in ledger:
                append(conflict)
                continue

            # Validate the entire basket before making the first deduction.
            items = operation["items"]
            for sku, quantity in items.items():
                if stock[sku] < quantity:
                    ledger[rid] = "rejected"
                    append(rejected)
                    break
            else:
                ttl = operation.get("ttl")
                if ttl is None:
                    for sku, quantity in items.items():
                        stock[sku] -= quantity
                    holds[rid] = items
                    ledger[rid] = "held"
                    append(held)
                elif ttl:
                    for sku, quantity in items.items():
                        stock[sku] -= quantity
                    holds[rid] = items
                    ledger[rid] = "held"
                    deadline = operation.get("now", 0) + ttl
                    bucket = by_deadline_get(deadline)
                    if bucket is None:
                        by_deadline[deadline] = [rid]
                        heappush(expiring, deadline)
                        if deadline < next_deadline:
                            next_deadline = deadline
                    else:
                        bucket.append(rid)
                    append(held)
                else:
                    ledger[rid] = "expired"
                    append(expired)
        else:
            state = ledger_get(rid, "missing")
            if state == "held":
                items = holds_pop(rid)
                if op == "confirm":
                    ledger[rid] = "confirmed"
                    append(confirmed)
                else:
                    for sku, quantity in items.items():
                        stock[sku] += quantity
                    ledger[rid] = "cancelled"
                    append(cancelled)
                if not holds and expiring:
                    expiring.clear()
                    by_deadline.clear()
                    next_deadline = INF
            else:
                append(status_map[state])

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
