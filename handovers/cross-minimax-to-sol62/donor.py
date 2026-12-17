"""Inventory reservation engine.

Reads JSON-lines requests from stdin, writes one JSON-lines response per request.
Supports multi-item reservations with all-or-nothing semantics and request-key
idempotency for mutation operations.
"""

import sys
import json
import _json


def _encode_str(s):
    try:
        return _json.encode_basestring_ascii(s)
    except Exception:
        return _json.encode_basestring(s)


_ENCODE_CACHE = {}
_ENCODE_CACHE_MAX = 1 << 16


def encode_str(s):
    cached = _ENCODE_CACHE.get(s)
    if cached is None:
        cached = _encode_str(s)
        if len(_ENCODE_CACHE) < _ENCODE_CACHE_MAX:
            _ENCODE_CACHE[s] = cached
    return cached


HELD = 1
CONFIRMED = 2
REJECTED = 3
CANCELLED = 0
STATE_NAMES = ("cancelled", "held", "confirmed", "rejected")
STATE_STATUS = (
    '{"status":"cancelled"}',
    '{"status":"held"}',
    '{"status":"confirmed"}',
    '{"status":"rejected"}',
)

S_HELD = '{"status":"held"}'
S_REJECTED = '{"status":"rejected"}'
S_CONFIRMED = '{"status":"confirmed"}'
S_CANCELLED = '{"status":"cancelled"}'
S_CONFLICT = '{"status":"conflict"}'
S_MISSING = '{"status":"missing"}'
S_IDEMPOTENCY_CONFLICT = '{"status":"idempotency_conflict"}'


def process(req):
    initial = req["initial"]
    operations = req["operations"]
    stock = dict(initial)
    reservations = {}
    held = {}
    # Map request_id -> (kind, rid, items_or_None, response_str).
    # Comparing directly avoids building a signature tuple per request.
    request_keys = {}
    results_parts = []
    results_append = results_parts.append
    state_status = STATE_STATUS
    s_idem = S_IDEMPOTENCY_CONFLICT

    for op in operations:
        kind = op["op"]
        # Queries (available) never carry a request_id.
        if kind == "available":
            sku = op["sku"]
            results_append('{"available":' + str(stock[sku]) + '}')
            continue

        request_id = op.get("request_id")
        if request_id is not None:
            rid = op["reservation_id"]
            existing = request_keys.get(request_id)
            if existing is not None:
                old_kind = existing[0]
                if old_kind != kind:
                    results_append(s_idem)
                    continue
                if old_kind == "reserve":
                    # Both reserve: same rid and same items dict?
                    if existing[1] == rid and existing[2] == op["items"]:
                        results_append(existing[3])
                        continue
                    results_append(s_idem)
                    continue
                # confirm/cancel: only rid matters
                if existing[1] == rid:
                    results_append(existing[3])
                    continue
                results_append(s_idem)
                continue

        if kind == "reserve":
            rid = op["reservation_id"]
            items = op["items"]
            if rid in reservations:
                resp = S_CONFLICT
            else:
                if len(items) == 1:
                    (sku,) = items
                    qty = items[sku]
                    if stock[sku] >= qty:
                        stock[sku] -= qty
                        reservations[rid] = HELD
                        held[rid] = [(sku, qty)]
                        resp = S_HELD
                    else:
                        reservations[rid] = REJECTED
                        resp = S_REJECTED
                else:
                    ok = True
                    needed = []
                    for sku, qty in items.items():
                        if stock[sku] < qty:
                            ok = False
                            break
                        needed.append((sku, qty))
                    if not ok:
                        reservations[rid] = REJECTED
                        resp = S_REJECTED
                    else:
                        for sku, qty in needed:
                            stock[sku] -= qty
                        reservations[rid] = HELD
                        held[rid] = needed
                        resp = S_HELD
            if request_id is not None:
                request_keys[request_id] = (kind, rid, items, resp)
        elif kind == "confirm":
            rid = op["reservation_id"]
            state = reservations.get(rid)
            if state is None:
                resp = S_MISSING
            elif state == HELD:
                reservations[rid] = CONFIRMED
                del held[rid]
                resp = S_CONFIRMED
            else:
                resp = state_status[state]
            if request_id is not None:
                request_keys[request_id] = (kind, rid, None, resp)
        elif kind == "cancel":
            rid = op["reservation_id"]
            state = reservations.get(rid)
            if state is None:
                resp = S_MISSING
            elif state == HELD:
                reservations[rid] = CANCELLED
                items = held.pop(rid)
                for sku, qty in items:
                    stock[sku] += qty
                resp = S_CANCELLED
            else:
                resp = state_status[state]
            if request_id is not None:
                request_keys[request_id] = (kind, rid, None, resp)

        results_append(resp)

    avail_parts = []
    avail_append = avail_parts.append
    first = True
    for sku, qty in stock.items():
        if first:
            first = False
        else:
            avail_append(",")
        avail_append(encode_str(sku))
        avail_append(":")
        avail_append(str(qty))

    resv_parts = []
    resv_append = resv_parts.append
    first = True
    for rid, state in reservations.items():
        if first:
            first = False
        else:
            resv_append(",")
        resv_append(encode_str(rid))
        resv_append(":")
        resv_append('"' + STATE_NAMES[state] + '"')

    return (
        '{"results":[' + ",".join(results_parts) + '],'
        '"available":{' + "".join(avail_parts) + '},'
        '"reservations":{' + "".join(resv_parts) + '}}'
    )


def main():
    out = sys.stdout
    write = out.write
    flush = out.flush
    for line in sys.stdin:
        req = json.loads(line)
        output_json = process(req["input"])
        write('{"id":' + encode_str(req["id"]) + ',"output":' + output_json + '}\n')
        flush()


if __name__ == "__main__":
    main()
