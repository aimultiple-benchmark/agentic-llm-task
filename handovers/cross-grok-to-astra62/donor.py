#!/usr/bin/env python3
"""Inventory reservation engine: line-delimited JSON traces on stdin."""

import gc
import sys
from json import JSONEncoder, loads

S_HELD = "held"
S_CONFIRMED = "confirmed"
S_CANCELLED = "cancelled"
S_REJECTED = "rejected"

R_HELD = '{"status":"held"}'
R_CONFIRMED = '{"status":"confirmed"}'
R_CANCELLED = '{"status":"cancelled"}'
R_REJECTED = '{"status":"rejected"}'
R_CONFLICT = '{"status":"conflict"}'
R_MISSING = '{"status":"missing"}'
R_IDEM_CONFLICT = '{"status":"idempotency_conflict"}'
_MISSING = object()

STATUS_JSON = {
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
    idem = {}
    results = []
    append = results.append
    res_get = reservations.get
    held_pop = held.pop
    idem_get = idem.get
    avail_json = AVAIL_JSON
    missing = _MISSING

    for op in inp["operations"]:
        kind = op["op"]
        if kind == "available":
            n = stock[op["sku"]]
            append(avail_json[n] if n < AVAIL_N else f'{{"available":{n}}}')
            continue

        rid = op["reservation_id"]
        items = op["items"] if kind == "reserve" else None
        req_key = op.get("request_id", missing)
        if req_key is not missing:
            prev = idem_get(req_key)
            if prev is not None:
                if prev[0] == kind and prev[1] == rid and prev[2] == items:
                    append(prev[3])
                else:
                    append(R_IDEM_CONFLICT)
                continue

        if kind == "reserve":
            if rid in reservations:
                append(R_CONFLICT)
            elif len(items) == 1:
                (sku, qty), = items.items()
                avail = stock[sku]
                if avail >= qty:
                    stock[sku] = avail - qty
                    reservations[rid] = S_HELD
                    held[rid] = items
                    append(R_HELD)
                else:
                    reservations[rid] = S_REJECTED
                    append(R_REJECTED)
            else:
                for sku, qty in items.items():
                    if stock[sku] < qty:
                        reservations[rid] = S_REJECTED
                        append(R_REJECTED)
                        break
                else:
                    for sku, qty in items.items():
                        stock[sku] -= qty
                    reservations[rid] = S_HELD
                    held[rid] = items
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
            idem[req_key] = (kind, rid, items, results[-1])

    payload = '{"id":%s,"output":{"results":[%s],"available":%s,"reservations":%s}}\n' % (
        encode(req_id),
        ",".join(results),
        encode(stock),
        encode(reservations),
    )
    return payload.encode("utf-8")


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
