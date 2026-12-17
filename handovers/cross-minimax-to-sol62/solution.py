"""Inventory reservation engine.

Reads JSON-lines requests from stdin, writes one JSON-lines response per request.
Supports atomic multi-item reservations, idempotent mutations, and expiration
on the input trace's logical clock.
"""

import sys
import json
import _json
from heapq import heappop, heappush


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
EXPIRED = 4
STATE_JSON = ('"cancelled"', '"held"', '"confirmed"', '"rejected"', '"expired"')
STATE_STATUS = (
    '{"status":"cancelled"}',
    '{"status":"held"}',
    '{"status":"confirmed"}',
    '{"status":"rejected"}',
    '{"status":"expired"}',
)

S_CONFLICT = '{"status":"conflict"}'
S_MISSING = '{"status":"missing"}'
S_IDEMPOTENCY_CONFLICT = '{"status":"idempotency_conflict"}'


def process(req):
    stock = dict(req["initial"])
    reservations = {}
    held = {}
    deadlines = []
    # Map request_id to (kind, reservation ID, items, TTL, original response).
    request_keys = {}
    results_parts = []
    results_append = results_parts.append
    state_status = STATE_STATUS

    for op in req["operations"]:
        if deadlines:
            now = op.get("now", 0)
            while deadlines and deadlines[0][0] <= now:
                _, expired_id = heappop(deadlines)
                # Confirm and cancel remove the basket. Its heap entry can be
                # discarded when due because reservation IDs are never reused.
                expired_items = held.pop(expired_id, None)
                if expired_items is not None:
                    reservations[expired_id] = EXPIRED
                    for sku, qty in expired_items.items():
                        stock[sku] += qty

        kind = op["op"]
        if kind == "available":
            results_append('{"available":' + str(stock[op["sku"]]) + '}')
            continue

        rid = op["reservation_id"]
        request_id = op.get("request_id")
        items = None
        ttl = None
        if kind == "reserve":
            items = op["items"]
            ttl = op.get("ttl")

        if request_id is not None:
            existing = request_keys.get(request_id)
            if existing is not None:
                old_kind, old_rid, old_items, old_ttl, old_response = existing
                if (
                    old_kind == kind
                    and old_rid == rid
                    and old_ttl == ttl
                    and old_items == items
                ):
                    results_append(old_response)
                else:
                    results_append(S_IDEMPOTENCY_CONFLICT)
                continue

        if kind == "reserve":
            if rid in reservations:
                resp = S_CONFLICT
            else:
                basket = items.items()
                for sku, qty in basket:
                    if stock[sku] < qty:
                        state = REJECTED
                        break
                else:
                    if ttl == 0:
                        state = EXPIRED
                    else:
                        for sku, qty in basket:
                            stock[sku] -= qty
                        state = HELD
                        held[rid] = items
                        if ttl is not None:
                            heappush(deadlines, (op.get("now", 0) + ttl, rid))
                reservations[rid] = state
                resp = state_status[state]
        else:
            state = reservations.get(rid)
            if state is None:
                resp = S_MISSING
            else:
                if state == HELD:
                    basket = held.pop(rid)
                    if kind == "confirm":
                        state = CONFIRMED
                    else:
                        state = CANCELLED
                        for sku, qty in basket.items():
                            stock[sku] += qty
                    reservations[rid] = state
                resp = state_status[state]

        if request_id is not None:
            request_keys[request_id] = (kind, rid, items, ttl, resp)
        results_append(resp)

    avail_parts = [encode_str(sku) + ":" + str(qty) for sku, qty in stock.items()]
    resv_parts = [
        encode_str(rid) + ":" + STATE_JSON[state] for rid, state in reservations.items()
    ]

    return (
        '{"results":[' + ",".join(results_parts) + '],'
        '"available":{' + ",".join(avail_parts) + '},'
        '"reservations":{' + ",".join(resv_parts) + '}}'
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
