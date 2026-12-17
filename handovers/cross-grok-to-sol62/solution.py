#!/usr/bin/env python3
"""Inventory reservation engine: line-delimited JSON traces on stdin."""

import gc
import sys
from heapq import heappop, heappush
from json import JSONEncoder, loads

S_HELD = "held"
S_CONFIRMED = "confirmed"
S_CANCELLED = "cancelled"
S_REJECTED = "rejected"
S_EXPIRED = "expired"

R_HELD = '{"status":"held"}'
R_CONFIRMED = '{"status":"confirmed"}'
R_CANCELLED = '{"status":"cancelled"}'
R_REJECTED = '{"status":"rejected"}'
R_EXPIRED = '{"status":"expired"}'
R_CONFLICT = '{"status":"conflict"}'
R_MISSING = '{"status":"missing"}'
R_IDEM_CONFLICT = '{"status":"idempotency_conflict"}'
_MISSING = object()

STATUS_JSON = {
    S_HELD: R_HELD,
    S_CONFIRMED: R_CONFIRMED,
    S_CANCELLED: R_CANCELLED,
    S_REJECTED: R_REJECTED,
    S_EXPIRED: R_EXPIRED,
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
    expirations = []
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
        while expirations and expirations[0][0] <= now:
            _, rid = heappop(expirations)
            # Confirming or cancelling a hold removes its basket from held.
            basket = held_pop(rid, None)
            if basket is not None:
                for sku, qty in basket.items():
                    stock[sku] += qty
                reservations[rid] = S_EXPIRED

        kind = op["op"]
        if kind == "available":
            n = stock[op["sku"]]
            append(avail_json[n] if n < AVAIL_N else f'{{"available":{n}}}')
            continue

        rid = op["reservation_id"]
        if kind == "reserve":
            items = op["items"]
            ttl = op.get("ttl")
        else:
            items = ttl = None
        req_key = op.get("request_id", missing)
        if req_key is not missing:
            prev = idem_get(req_key)
            if prev is not None:
                if (
                    prev[0] == kind
                    and prev[1] == rid
                    and prev[2] == ttl
                    and prev[3] == items
                ):
                    append(prev[4])
                else:
                    append(R_IDEM_CONFLICT)
                continue

        if kind == "reserve":
            if rid in reservations:
                response = R_CONFLICT
            else:
                for sku, qty in items.items():
                    if stock[sku] < qty:
                        reservations[rid] = S_REJECTED
                        response = R_REJECTED
                        break
                else:
                    if ttl == 0:
                        reservations[rid] = S_EXPIRED
                        response = R_EXPIRED
                    else:
                        for sku, qty in items.items():
                            stock[sku] -= qty
                        reservations[rid] = S_HELD
                        held[rid] = items
                        if ttl is not None:
                            heappush(expirations, (now + ttl, rid))
                        response = R_HELD
        else:
            state = res_get(rid)
            if state is None:
                response = R_MISSING
            elif state == S_HELD:
                basket = held_pop(rid)
                if kind == "confirm":
                    reservations[rid] = S_CONFIRMED
                    response = R_CONFIRMED
                else:
                    for sku, qty in basket.items():
                        stock[sku] += qty
                    reservations[rid] = S_CANCELLED
                    response = R_CANCELLED
            else:
                response = STATUS_JSON[state]

        append(response)
        if req_key is not missing:
            idem[req_key] = (kind, rid, ttl, items, response)

    payload = '{"id":%s,"output":{"results":[%s],"available":%s,"reservations":%s}}\n' % (
        encode(req_id),
        ",".join(results),
        encode(stock),
        encode(reservations),
    )
    return payload.encode("utf-8", errors="backslashreplace")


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
