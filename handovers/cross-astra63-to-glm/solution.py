"""Process independent inventory traces over JSON lines."""

import gc
import heapq
import json
import sys
from json.encoder import encode_basestring_ascii


# Reuse the serialized forms of the status results.
STATUS = {
    state: '{"status":"' + state + '"}'
    for state in ("held", "confirmed", "cancelled", "expired", "rejected",
                  "missing", "conflict", "idempotency_conflict")
}
encode_map = json.JSONEncoder(separators=(",", ":")).encode


def process(request):
    """Consume one decoded request and return its complete JSON response."""
    trace = request["input"]
    stock = trace["initial"]
    ledger = {}
    holds = {}
    deadlines = []
    push_deadline = heapq.heappush
    pop_deadline = heapq.heappop
    results = []
    held, rejected, conflict = STATUS["held"], STATUS["rejected"], STATUS["conflict"]
    expired, idem_conflict = STATUS["expired"], STATUS["idempotency_conflict"]
    stock_results = {}
    operations = trace["operations"]
    first_request = {}
    for operation in operations:
        # Time only advances when an operation says so. Deadlines live in a
        # min-heap ordered by expiry time; entries whose hold was released
        # early are skipped. Reservation IDs are never reused, so each live
        # hold appears at most once and expiry at deadline == now is exact.
        if deadlines:
            now = operation.get("now", 0)
            if deadlines[0][0] <= now:
                while deadlines and deadlines[0][0] <= now:
                    ending = pop_deadline(deadlines)[1]
                    items = holds.pop(ending, None)
                    if items is not None:
                        ledger[ending] = "expired"
                        for sku, quantity in items.items():
                            stock[sku] += quantity

        op = operation["op"]
        if op == "available":
            quantity = stock[operation["sku"]]
            if quantity not in stock_results:
                stock_results[quantity] = f'{{"available":{quantity}}}'
            results.append(stock_results[quantity])
            continue

        rid = operation["reservation_id"]
        identity = None
        if "request_id" in operation:
            # Identity covers operation, reservation ID and reserve items plus
            # TTL (missing equals null); `now` is excluded so a retry replays
            # the original response without extending or reviving the hold.
            identity = ((op, rid, operation["items"], operation.get("ttl"))
                        if op == "reserve" else (op, rid))
            entry = first_request.get(operation["request_id"])
            if entry is not None:
                if entry[0] == identity:
                    results.append(results[entry[1]])
                else:
                    results.append(idem_conflict)
                continue

        if op == "reserve":
            if rid in ledger:
                results.append(conflict)
            else:
                # Validate the entire basket before making the first deduction.
                items = operation["items"]
                for sku, quantity in items.items():
                    if stock[sku] < quantity:
                        ledger[rid] = "rejected"
                        results.append(rejected)
                        break
                else:
                    ttl = operation.get("ttl")
                    if ttl is None or ttl > 0:
                        for sku, quantity in items.items():
                            stock[sku] -= quantity
                        holds[rid] = items
                        ledger[rid] = "held"
                        results.append(held)
                        if ttl is not None:
                            push_deadline(
                                deadlines, (operation.get("now", 0) + ttl, rid))
                    else:
                        # A zero TTL never takes stock: it is born expired.
                        ledger[rid] = "expired"
                        results.append(expired)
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

        if identity is not None:
            # Each operation produces one result, so one index identifies both
            # the original command and its response, including failed attempts.
            first_request[operation["request_id"]] = (identity, len(results) - 1)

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
