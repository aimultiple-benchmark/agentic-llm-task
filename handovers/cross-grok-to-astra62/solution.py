#!/usr/bin/env python3
"""Inventory reservation engine: line-delimited JSON traces on stdin."""

import gc
import sys
from heapq import heappop, heappush
from json import JSONEncoder, loads

S_EXPIRED = "expired"
S_HELD = "held"
S_CONFIRMED = "confirmed"
S_CANCELLED = "cancelled"
S_REJECTED = "rejected"

R_EXPIRED = '{"status":"expired"}'
R_HELD = '{"status":"held"}'
R_CONFIRMED = '{"status":"confirmed"}'
R_CANCELLED = '{"status":"cancelled"}'
R_REJECTED = '{"status":"rejected"}'
R_CONFLICT = '{"status":"conflict"}'
R_MISSING = '{"status":"missing"}'
R_IDEM_CONFLICT = '{"status":"idempotency_conflict"}'
_MISSING = object()

STATUS_JSON = {
    S_EXPIRED: R_EXPIRED,
    S_HELD: R_HELD,
    S_CONFIRMED: R_CONFIRMED,
    S_CANCELLED: R_CANCELLED,
    S_REJECTED: R_REJECTED,
}

AVAIL_JSON = tuple(f'{{"available":{i}}}' for i in range(4096))
AVAIL_N = 4096

_encode = JSONEncoder(
    ensure_ascii=False, separators=(",", ":"), check_circular=False
).encode


def process(req_id, inp, encode=_encode):
    stock = inp["initial"]
    reservations = {}
    held = {}
    deadlines = []
    idem = {}
    results = []
    append = results.append
    res_get = reservations.get
    held_pop = held.pop
    idem_get = idem.get
    avail_json = AVAIL_JSON
    missing = _MISSING

    for op in inp["operations"]:
        now = op.get("now", 0)
        while deadlines and deadlines[0][0] <= now:
            _, due_id = heappop(deadlines)
            # Confirm and cancel already removed their baskets. IDs are never reused.
            basket = held_pop(due_id, None)
            if basket is not None:
                for sku, qty in basket.items():
                    stock[sku] += qty
                reservations[due_id] = S_EXPIRED

        kind = op["op"]
        if kind == "available":
            n = stock[op["sku"]]
            append(avail_json[n] if n < AVAIL_N else f'{{"available":{n}}}')
            continue

        rid = op["reservation_id"]
        items = op["items"] if kind == "reserve" else None
        ttl = op.get("ttl") if kind == "reserve" else None
        req_key = op.get("request_id", missing)
        if req_key is not missing:
            prev = idem_get(req_key)
            if prev is not None:
                prior_kind, prior_id, prior_items, prior_ttl, response = prev
                if prior_kind == kind and prior_id == rid and prior_ttl == ttl and prior_items == items:
                    append(response)
                else:
                    append(R_IDEM_CONFLICT)
                continue

        if kind == "reserve":
            if rid in reservations:
                append(R_CONFLICT)
            else:
                for sku, qty in items.items():
                    if stock[sku] < qty:
                        reservations[rid] = S_REJECTED
                        append(R_REJECTED)
                        break
                else:
                    if ttl == 0:
                        reservations[rid] = S_EXPIRED
                        append(R_EXPIRED)
                    else:
                        for sku, qty in items.items():
                            stock[sku] -= qty
                        reservations[rid] = S_HELD
                        held[rid] = items
                        if ttl is not None:
                            heappush(deadlines, (now + ttl, rid))
                        append(R_HELD)
        elif kind == "confirm":
            state = res_get(rid)
            if state is None:
                append(R_MISSING)
            elif state == S_HELD:
                reservations[rid] = S_CONFIRMED
                held_pop(rid)
                append(R_CONFIRMED)
            else:
                append(STATUS_JSON[state])
        else:
            state = res_get(rid)
            if state is None:
                append(R_MISSING)
            elif state == S_HELD:
                for sku, qty in held_pop(rid).items():
                    stock[sku] += qty
                reservations[rid] = S_CANCELLED
                append(R_CANCELLED)
            else:
                append(STATUS_JSON[state])

        if req_key is not missing:
            idem[req_key] = (kind, rid, items, ttl, results[-1])

    payload = '{"id":%s,"output":{"results":[%s],"available":%s,"reservations":%s}}\n' % (
        encode(req_id),
        ",".join(results),
        encode(stock),
        encode(reservations),
    )
    return payload.encode("utf-8", "backslashreplace")


def main():
    gc.disable()
    loads_json = loads
    write = sys.stdout.buffer.write
    flush = sys.stdout.buffer.flush
    encode = _encode
    for line in sys.stdin.buffer:
        req = loads_json(line)
        write(process(req["id"], req["input"], encode))
        flush()


if __name__ == "__main__":
    main()
