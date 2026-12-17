#!/usr/bin/env python3
"""Inventory reservation engine.

Reads one JSON request per stdin line ({"id": ..., "input": ...}) and writes
exactly one JSON response line ({"id": ..., "output": ...}) per request,
flushing after each. Every request is an independent trace starting from its
own initial stock. Diagnostics (if any) go to stderr.

Rules implemented (see TASK.md): atomic multi-item reserve, confirm, cancel,
logical-clock expiration, available queries, and idempotent mutations via `request_id`: the first
command and its response are remembered for the whole trace, identical
resends replay the saved response with no effects, and a different command
on the same key gets `idempotency_conflict` without touching the saved entry.

Performance notes (single CPU, latency per trace is what counts):
  * json.loads (C scanner) is used for parsing. A regex tokeniser over the
    canonical json.dumps layout was tried and measured slower end to end
    (its tuple-driven loop cost more than it saved on parsing).
  * The operation loop binds everything to locals and appends shared,
    pre-serialized result fragments instead of allocating a dict per result.
    Results are joined as text; only `available` and `reservations` go
    through the C JSON encoder.
  * The cyclic GC is disabled (nothing here creates reference cycles), stdin
    is read through a 1 MiB buffer, responses go out with a single
    os.write, and the stdio pipes are enlarged when the kernel allows it so a
    whole request/response fits without writer/reader ping-pong.
"""

import gc
import os
import sys
from heapq import heappop, heappush
from json import loads as _loads, dumps as _dumps

gc.disable()

# Pre-serialized result fragments. Status strings are also the ledger states.
R_EXPIRED = '{"status":"expired"}'
R_HELD = '{"status":"held"}'
R_REJECTED = '{"status":"rejected"}'
R_CONFIRMED = '{"status":"confirmed"}'
R_CANCELLED = '{"status":"cancelled"}'
R_CONFLICT = '{"status":"conflict"}'
R_MISSING = '{"status":"missing"}'
R_IDEMPOTENCY_CONFLICT = '{"status":"idempotency_conflict"}'

# Command kinds stored in the request-key table (compared by identity).
RESERVE = "reserve"
CONFIRM = "confirm"
CANCEL = "cancel"

EXPIRED = "expired"
HELD = "held"
REJECTED = "rejected"
CONFIRMED = "confirmed"
CANCELLED = "cancelled"

# ledger state -> response for confirm/cancel on a reservation in that state
STATE_RESULT = {
    EXPIRED: R_EXPIRED,
    HELD: R_HELD,
    REJECTED: R_REJECTED,
    CONFIRMED: R_CONFIRMED,
    CANCELLED: R_CANCELLED,
}


def run_trace(inp):
    """Process one parsed trace. Returns (result_fragments, available, reservations)."""
    available = dict(inp["initial"])
    reservations = {}  # reservation_id -> state
    holds = {}         # reservation_id -> its items dict ({sku: qty}) while held
    deadlines = []     # min-heap of (deadline, reservation_id)
    # request_id -> (op, reservation_id, items-or-None[, ttl], response). Keys are
    # global across reserve/confirm/cancel and never forgotten in a trace.
    requests = {}
    results = []
    append = results.append
    res_get = reservations.get
    req_get = requests.get
    holds_pop = holds.pop
    state_result = STATE_RESULT

    for op in inp["operations"]:
        # Even cached or conflicting requests advance the logical clock.
        if deadlines:
            now = op.get("now", 0)
            while deadlines and deadlines[0][0] <= now:
                _, rid = heappop(deadlines)
                # IDs are never reused, so stale entries can be skipped safely.
                basket = holds_pop(rid, None)
                if basket is not None:
                    reservations[rid] = EXPIRED
                    for sku, qty in basket.items():
                        available[sku] += qty

        kind = op["op"]
        if kind == "reserve":
            rid = op["reservation_id"]
            items = op["items"]
            ttl = op.get("ttl")
            key = op.get("request_id")
            if key is not None:
                saved = req_get(key)
                if saved is not None:
                    # Same command -> replay the original response, no
                    # effects. (dict == dict ignores key order.) Anything
                    # else -> idempotency conflict, saved entry untouched.
                    if (saved[0] is RESERVE and saved[1] == rid
                            and saved[3] == ttl and saved[2] == items):
                        append(saved[-1])
                    else:
                        append(R_IDEMPOTENCY_CONFLICT)
                    continue
            if rid in reservations:
                r = R_CONFLICT
            elif ttl == 0:
                # Check the whole basket without ever taking stock.
                for sku, qty in items.items():
                    if qty > available[sku]:
                        reservations[rid] = REJECTED
                        r = R_REJECTED
                        break
                else:
                    reservations[rid] = EXPIRED
                    r = R_EXPIRED
            else:
                # Atomic basket (1..8 distinct SKUs): either every line is
                # deducted or none is. Stock is deducted line by line and
                # rolled back on the first shortfall, which is observably
                # identical to check-then-deduct (nothing else runs in
                # between) but walks a successful basket once instead of
                # twice. JSON objects have distinct keys, so no per-SKU
                # aggregation is needed. A separate one-item fast path was
                # measured slower than this uniform loop.
                for sku, qty in items.items():
                    cur = available[sku]
                    if qty > cur:
                        for s2, q2 in items.items():
                            if s2 == sku:
                                break
                            available[s2] += q2
                        reservations[rid] = REJECTED
                        r = R_REJECTED
                        break
                    available[sku] = cur - qty
                else:
                    reservations[rid] = HELD
                    holds[rid] = items
                    if ttl is not None:
                        heappush(deadlines, (op.get("now", 0) + ttl, rid))
                    r = R_HELD
            if key is not None:
                requests[key] = (RESERVE, rid, items, ttl, r)
            append(r)
        elif kind == "available":
            append('{"available":%d}' % available[op["sku"]])
        elif kind == "confirm":
            rid = op["reservation_id"]
            key = op.get("request_id")
            if key is not None:
                saved = req_get(key)
                if saved is not None:
                    if saved[0] is CONFIRM and saved[1] == rid:
                        append(saved[-1])
                    else:
                        append(R_IDEMPOTENCY_CONFLICT)
                    continue
            state = res_get(rid)
            if state is None:
                r = R_MISSING
            elif state is HELD:
                reservations[rid] = CONFIRMED
                del holds[rid]
                r = R_CONFIRMED
            else:
                r = state_result[state]
            if key is not None:
                requests[key] = (CONFIRM, rid, None, r)
            append(r)
        elif kind == "cancel":
            rid = op["reservation_id"]
            key = op.get("request_id")
            if key is not None:
                saved = req_get(key)
                if saved is not None:
                    if saved[0] is CANCEL and saved[1] == rid:
                        append(saved[-1])
                    else:
                        append(R_IDEMPOTENCY_CONFLICT)
                    continue
            state = res_get(rid)
            if state is None:
                r = R_MISSING
            elif state is HELD:
                reservations[rid] = CANCELLED
                for sku, qty in holds_pop(rid).items():
                    available[sku] += qty
                r = R_CANCELLED
            else:
                r = state_result[state]
            if key is not None:
                requests[key] = (CANCEL, rid, None, r)
            append(r)
        else:
            raise ValueError("unknown op %r" % (kind,))

    return results, available, reservations


def render(req_id, results, available, reservations):
    return "".join((
        '{"id":', _dumps(req_id),
        ',"output":{"results":[', ",".join(results),
        '],"available":', _dumps(available),
        ',"reservations":', _dumps(reservations),
        '}}\n',
    ))


def process_line(line):
    """Request line (str or bytes) -> response line (str)."""
    req = _loads(line)
    results, available, reservations = run_trace(req["input"])
    return render(req["id"], results, available, reservations)


def _write_all(fd, data):
    view = memoryview(data)
    while view:
        n = os.write(fd, view)
        view = view[n:]


def _grow_pipes():
    """Best effort: let a whole request/response sit in the kernel pipe."""
    try:
        import fcntl
        F_SETPIPE_SZ = getattr(fcntl, "F_SETPIPE_SZ", 1031)
        for fd in (0, 1):
            try:
                fcntl.fcntl(fd, F_SETPIPE_SZ, 1 << 20)
            except OSError:
                pass
    except Exception:
        pass


def _warm_up():
    """Run a tiny trace so the first real request does not pay first-call costs."""
    sample = {"initial": {"a": 3, "b": 0}, "operations": [
        {"op": "reserve", "reservation_id": "r1", "items": {"a": 2}},
        {"op": "available", "sku": "a"},
        {"op": "confirm", "reservation_id": "r1"},
        {"op": "reserve", "reservation_id": "r2", "items": {"b": 1}},
        {"op": "cancel", "reservation_id": "r2"},
        {"op": "cancel", "reservation_id": "nope"},
    ]}
    process_line(_dumps({"id": "warm", "input": sample}) + "\n")


def main():
    _grow_pipes()
    _warm_up()
    stdin = open(0, "rb", buffering=1 << 20, closefd=False)
    readline = stdin.readline
    process = process_line
    write_all = _write_all
    while True:
        raw = readline()
        if not raw:
            break
        if raw.isspace():
            continue
        write_all(1, process(raw).encode("utf-8"))


if __name__ == "__main__":
    main()
