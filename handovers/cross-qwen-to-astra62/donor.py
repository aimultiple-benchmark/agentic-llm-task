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
from functools import partial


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
    dumps = partial(json.dumps, ensure_ascii=False, separators=(",", ":"))
    readline = sys.stdin.buffer.readline
    write = sys.stdout.buffer.write
    flush = sys.stdout.buffer.flush

    HELD = "held"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"
    REJECTED = "rejected"

    F_HELD = '{"status":"held"}'
    F_CONFIRMED = '{"status":"confirmed"}'
    F_CANCELLED = '{"status":"cancelled"}'
    F_REJECTED = '{"status":"rejected"}'
    F_CONFLICT = '{"status":"conflict"}'
    F_MISSING = '{"status":"missing"}'
    F_IDEM = '{"status":"idempotency_conflict"}'
    FRAG = {HELD: F_HELD, CONFIRMED: F_CONFIRMED,
            CANCELLED: F_CANCELLED, REJECTED: F_REJECTED}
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
        idem = {}
        get = states.get
        iget = idem.get
        parts = []
        ap = parts.append

        for o in inp["operations"]:
            op = o["op"]
            if op == "reserve":
                rid = o["reservation_id"]
                items = o["items"]
                key = o.get("request_id")
                if key is not None:
                    fp = (0, rid, items)
                    ent = iget(key)
                    if ent is not None:
                        ap(ent[1] if ent[0] == fp else F_IDEM)
                        continue
                if get(rid) is not None:
                    f = F_CONFLICT
                elif len(items) == 1:
                    (sku, qty), = items.items()
                    left = avail[sku]
                    if left >= qty:
                        avail[sku] = left - qty
                        states[rid] = HELD
                        holds[rid] = items
                        f = F_HELD
                    else:
                        states[rid] = REJECTED
                        f = F_REJECTED
                else:
                    vit = items.items()
                    for sku, qty in vit:
                        if avail[sku] < qty:
                            states[rid] = REJECTED
                            f = F_REJECTED
                            break
                    else:
                        for sku, qty in vit:
                            avail[sku] -= qty
                        states[rid] = HELD
                        holds[rid] = items
                        f = F_HELD
                ap(f)
                if key is not None:
                    idem[key] = (fp, f)
            elif op == "available":
                ap(AVAIL_PRE + str(avail[o["sku"]]) + "}")
            elif op == "confirm":
                rid = o["reservation_id"]
                key = o.get("request_id")
                if key is not None:
                    fp = (1, rid)
                    ent = iget(key)
                    if ent is not None:
                        ap(ent[1] if ent[0] == fp else F_IDEM)
                        continue
                s = get(rid)
                if s is None:
                    f = F_MISSING
                elif s is HELD:
                    states[rid] = CONFIRMED
                    f = F_CONFIRMED
                else:
                    f = FRAG[s]
                ap(f)
                if key is not None:
                    idem[key] = (fp, f)
            else:
                rid = o["reservation_id"]
                key = o.get("request_id")
                if key is not None:
                    fp = (2, rid)
                    ent = iget(key)
                    if ent is not None:
                        ap(ent[1] if ent[0] == fp else F_IDEM)
                        continue
                s = get(rid)
                if s is None:
                    f = F_MISSING
                elif s is HELD:
                    states[rid] = CANCELLED
                    for sku, qty in holds[rid].items():
                        avail[sku] += qty
                    f = F_CANCELLED
                else:
                    f = FRAG[s]
                ap(f)
                if key is not None:
                    idem[key] = (fp, f)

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
