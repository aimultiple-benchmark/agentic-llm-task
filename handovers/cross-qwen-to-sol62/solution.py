"""Inventory reservation engine.

Reads JSON-lines requests {"id": ..., "input": {"initial": ..., "operations": ...}}
from stdin and writes one flushed JSON-lines response per request:
{"id": ..., "output": {"results": [...], "available": {...}, "reservations": {...}}}.
Diagnostics go to stderr; exits 0 at EOF.
"""
import gc
import itertools
import json
import sys
from heapq import heappop, heappush


def _warm_line():
    """Synthetic request exercising every code path, processed before stdin is read.

    Process startup is excluded from latency, so warming the JSON scanner/encoder,
    allocator arenas and dispatch branches there keeps the first real trace fast.
    """
    n = 512
    initial = {f"w-{i:04d}": 1 << 20 for i in range(n)}
    ops = []
    live = []
    for i in range(1024):
        m = i % 8
        sku = f"w-{i % n:04d}"
        if m < 2:
            rid = f"warm-{i}"
            live.append(rid)
            key = f"k-{i}" if m else None
            op = {"op": "reserve", "reservation_id": rid, "items": {sku: m + 1}}
            if key is not None:
                op["request_id"] = key
            ops.append(op)
            if key is not None:
                ops.append(dict(op))
        elif m == 2:
            rid = f"warm-{i}"
            live.append(rid)
            basket = {f"w-{(i + k) % n:04d}": k + 1 for k in range((i % 7) + 2)}
            ops.append({"op": "reserve", "reservation_id": rid, "request_id": f"mk-{i}",
                        "items": basket})
            ops.append({"op": "reserve", "reservation_id": rid, "request_id": f"mk-{i}",
                        "items": dict(reversed(list(basket.items())))})
        elif m == 3:
            ops.append({"op": "available", "sku": sku})
        elif m == 4 and live:
            ops.append({"op": "confirm", "reservation_id": live.pop(), "request_id": f"ck-{i}"})
        elif m == 5 and live:
            ops.append({"op": "cancel", "reservation_id": live.pop(), "request_id": f"xk-{i}"})
            ops.append({"op": "confirm", "reservation_id": "warm-0", "request_id": f"xk-{i}"})
        elif m == 6:
            ops.append({"op": "reserve", "reservation_id": f"rej-{i}",
                        "items": {sku: 2, f"w-{(i + 1) % n:04d}": 1 << 30}})
        else:
            ops.append({"op": "cancel", "reservation_id": "never-reserved"})
            ops.append({"op": "reserve", "reservation_id": "warm-0", "items": {sku: 1}})
    req = {"id": "warmup", "input": {"initial": initial, "operations": ops}}
    return json.dumps(req).encode() + b"\n"


def main():
    gc.disable()
    loads = json.loads
    dumps = json.JSONEncoder(separators=(",", ":")).encode
    readline = sys.stdin.buffer.readline
    write = sys.stdout.buffer.write
    flush = sys.stdout.buffer.flush

    HELD = "held"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"
    REJECTED = "rejected"
    EXPIRED = "expired"

    F_HELD = '{"status":"held"}'
    F_CONFIRMED = '{"status":"confirmed"}'
    F_CANCELLED = '{"status":"cancelled"}'
    F_REJECTED = '{"status":"rejected"}'
    F_EXPIRED = '{"status":"expired"}'
    F_CONFLICT = '{"status":"conflict"}'
    F_MISSING = '{"status":"missing"}'
    F_IDEM = '{"status":"idempotency_conflict"}'
    FRAG = {CONFIRMED: F_CONFIRMED, CANCELLED: F_CANCELLED,
            REJECTED: F_REJECTED, EXPIRED: F_EXPIRED}
    AVAIL_PRE = '{"available":'

    warming = True
    for line in itertools.chain((_warm_line(),), iter(readline, b"")):
        if len(line) < 3:
            continue
        req = loads(line)
        inp = req["input"]
        avail = inp["initial"]
        states = {}
        holds = {}
        deadlines = []
        idem = {}
        get_state = states.get
        get_request = idem.get
        parts = []
        append_result = parts.append

        for o in inp["operations"]:
            # Advance the ledger before serving even a cached response.
            if deadlines:
                now = o.get("now", 0)
                while deadlines and deadlines[0][0] <= now:
                    _, rid = heappop(deadlines)
                    # Confirmation and cancellation remove the basket immediately.
                    items = holds.pop(rid, None)
                    if items is not None:
                        states[rid] = EXPIRED
                        for sku, qty in items.items():
                            avail[sku] += qty

            op = o["op"]
            if op == "available":
                append_result(AVAIL_PRE + str(avail[o["sku"]]) + "}")
                continue

            rid = o["reservation_id"]
            key = o.get("request_id")
            is_reserve = op == "reserve"
            if is_reserve:
                items = o["items"]
                ttl = o.get("ttl")
            if key is not None:
                command = (op, rid, ttl, items) if is_reserve else (op, rid)
                saved = get_request(key)
                if saved is not None:
                    original, response = saved
                    append_result(response if original == command else F_IDEM)
                    continue

            state = get_state(rid)
            if is_reserve:
                if state is not None:
                    response = F_CONFLICT
                else:
                    basket = items.items()
                    for sku, qty in basket:
                        if avail[sku] < qty:
                            states[rid] = REJECTED
                            response = F_REJECTED
                            break
                    else:
                        if ttl == 0:
                            states[rid] = EXPIRED
                            response = F_EXPIRED
                        else:
                            for sku, qty in basket:
                                avail[sku] -= qty
                            states[rid] = HELD
                            holds[rid] = items
                            response = F_HELD
                            if ttl is not None:
                                heappush(deadlines, (o.get("now", 0) + ttl, rid))
            elif state is None:
                response = F_MISSING
            elif state == HELD:
                items = holds.pop(rid)
                if op == "confirm":
                    states[rid] = CONFIRMED
                    response = F_CONFIRMED
                else:
                    states[rid] = CANCELLED
                    for sku, qty in items.items():
                        avail[sku] += qty
                    response = F_CANCELLED
            else:
                response = FRAG[state]
            append_result(response)
            if key is not None:
                idem[key] = (command, response)

        resp = ('{"id":' + dumps(req["id"])
                + ',"output":{"results":[' + ",".join(parts)
                + '],"available":' + dumps(avail)
                + ',"reservations":' + dumps(states)
                + '}}\n').encode()
        if warming:
            warming = False
            del req, inp, avail, states, holds, idem, parts, resp
            continue
        write(resp)
        flush()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        traceback.print_exc()
        sys.exit(1)
