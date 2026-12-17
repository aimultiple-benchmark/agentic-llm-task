"""Process independent inventory traces over JSON lines."""

import gc
import heapq
import json
import sys
from json.encoder import encode_basestring_ascii


STATUS = {
    state: '{"status":"' + state + '"}'
    for state in ("held", "confirmed", "cancelled", "rejected", "missing",
                  "conflict", "expired", "idempotency_conflict")
}
IDEM_CONFLICT = STATUS["idempotency_conflict"]
HELD = STATUS["held"]
REJECTED = STATUS["rejected"]
CONFLICT = STATUS["conflict"]
EXPIRED = STATUS["expired"]
encode_map = json.JSONEncoder(separators=(",", ":")).encode


def process(request):
    """Consume one decoded request and return its complete JSON response."""
    trace = request["input"]
    stock = dict(trace["initial"])
    ledger = {}
    holds = {}
    expiration = []
    seq = 0
    saved = {}
    results = []
    stock_results = {}
    operations = trace["operations"]
    heappop = heapq.heappop
    heappush = heapq.heappush

    for operation in operations:
        op = operation["op"]
        now = operation.get("now", 0)

        while expiration and expiration[0][0] <= now:
            _, _, rid = heappop(expiration)
            if ledger.get(rid) == "held":
                items = holds.pop(rid)
                for sku, qty in items.items():
                    stock[sku] += qty
                ledger[rid] = "expired"

        request_id = operation.get("request_id")
        if request_id is not None and op != "available":
            if request_id in saved:
                saved_cmd, saved_status = saved[request_id]
                if op == "reserve":
                    items = operation.get("items", {})
                    current_cmd = (op, operation["reservation_id"],
                                   tuple(sorted(items.items())),
                                   operation.get("ttl"))
                else:
                    current_cmd = (op, operation["reservation_id"])
                if current_cmd == saved_cmd:
                    results.append(saved_status)
                else:
                    results.append(IDEM_CONFLICT)
                continue

        if op == "available":
            sku = operation["sku"]
            quantity = stock[sku]
            cached = stock_results.get(quantity)
            if cached is None:
                cached = '{"available":' + str(quantity) + '}'
                stock_results[quantity] = cached
            results.append(cached)
            continue

        rid = operation["reservation_id"]
        if op == "reserve":
            if rid in ledger:
                status_str = CONFLICT
            else:
                items = operation["items"]
                enough = True
                for sku, qty in items.items():
                    if stock[sku] < qty:
                        enough = False
                        break
                ttl = operation.get("ttl")
                if not enough:
                    ledger[rid] = "rejected"
                    status_str = REJECTED
                elif ttl == 0:
                    ledger[rid] = "expired"
                    status_str = EXPIRED
                else:
                    for sku, qty in items.items():
                        stock[sku] -= qty
                    holds[rid] = items
                    ledger[rid] = "held"
                    if ttl is not None:
                        deadline = now + ttl
                        heappush(expiration, (deadline, seq, rid))
                        seq += 1
                    status_str = HELD
        else:
            state = ledger.get(rid, "missing")
            if state == "held":
                items = holds.pop(rid)
                if op == "confirm":
                    state = "confirmed"
                else:
                    for sku, qty in items.items():
                        stock[sku] += qty
                    state = "cancelled"
                ledger[rid] = state
            status_str = STATUS[state]

        if request_id is not None:
            if op == "reserve":
                items = operation.get("items", {})
                cmd = (op, rid, tuple(sorted(items.items())),
                       operation.get("ttl"))
            else:
                cmd = (op, rid)
            saved[request_id] = (cmd, status_str)

        results.append(status_str)

    return "".join((
        '{"id":', encode_basestring_ascii(request["id"]),
        ',"output":{"results":[', ",".join(results),
        '],"available":', encode_map(stock),
        ',"reservations":', encode_map(ledger), '}}\n',
    ))


def main():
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
