"""Inventory reservation engine: one JSON trace per stdin line, one response per stdout line."""

import gc
import sys
from heapq import heappop, heappush
from json import loads, JSONEncoder

# ensure_ascii keeps output safe for lone surrogates; compact separators shrink the payload.
_dumps = JSONEncoder(separators=(",", ":")).encode

HELD = '{"status":"held"}'
CONFIRMED = '{"status":"confirmed"}'
CANCELLED = '{"status":"cancelled"}'
REJECTED = '{"status":"rejected"}'
EXPIRED = '{"status":"expired"}'
CONFLICT = '{"status":"conflict"}'
MISSING = '{"status":"missing"}'
IDEMPOTENCY_CONFLICT = '{"status":"idempotency_conflict"}'
# Result fragment for confirm/cancel of a reservation that is not held (or unknown).
STATUS_RESULT = {
    None: MISSING,
    "confirmed": CONFIRMED,
    "cancelled": CANCELLED,
    "rejected": REJECTED,
    "expired": EXPIRED,
}


def process(inp):
    """Run one trace; return (results as JSON fragments, final stock, reservation ledger)."""
    stock = inp["initial"].copy()
    states = {}  # reservation id -> final state, in first-attempt order
    holds = {}  # held reservation id -> its items {sku: quantity}
    deadlines = []  # min-heap of (deadline, reservation id) for finite holds
    keyed = {}  # request_id -> (op, reservation id, items, ttl, response fragment)
    results = []
    emit = results.append
    status_of = states.get
    status_result = STATUS_RESULT

    for op in inp["operations"]:
        now = op.get("now", 0)
        while deadlines and deadlines[0][0] <= now:
            _, rid = heappop(deadlines)
            # IDs are never reused, so entries left by confirm/cancel can be skipped.
            hold = holds.pop(rid, None)
            if hold is not None:
                for sku, qty in hold.items():
                    stock[sku] += qty
                states[rid] = "expired"

        kind = op["op"]
        if kind == "available":
            emit('{"available":%d}' % stock[op["sku"]])
            continue

        rid = op["reservation_id"]
        items = ttl = None
        if kind == "reserve":
            items = op["items"]
            ttl = op.get("ttl")
        key = op.get("request_id")
        if key is not None:
            saved = keyed.get(key)
            if saved is not None:
                # Replay the original response for an identical command (dict == ignores
                # key order); any other command under this key is refused untouched.
                if saved[0] == kind and saved[1] == rid and saved[3] == ttl and saved[2] == items:
                    emit(saved[4])
                else:
                    emit(IDEMPOTENCY_CONFLICT)
                continue

        if kind == "reserve":
            if rid in states:
                res = CONFLICT
            else:
                # All-or-nothing: verify every item (SKUs are distinct) before deducting any.
                for sku, qty in items.items():
                    if stock[sku] < qty:
                        states[rid] = "rejected"
                        res = REJECTED
                        break
                else:
                    if ttl == 0:
                        states[rid] = "expired"
                        res = EXPIRED
                    else:
                        for sku, qty in items.items():
                            stock[sku] -= qty
                        states[rid] = "held"
                        holds[rid] = items
                        if ttl is not None:
                            heappush(deadlines, (now + ttl, rid))
                        res = HELD
        elif kind == "confirm":
            if rid in holds:
                del holds[rid]
                states[rid] = "confirmed"
                res = CONFIRMED
            else:
                res = status_result[status_of(rid)]
        elif kind == "cancel":
            hold = holds.pop(rid, None)
            if hold is not None:
                for sku, qty in hold.items():
                    stock[sku] += qty
                states[rid] = "cancelled"
                res = CANCELLED
            else:
                res = status_result[status_of(rid)]
        else:
            raise ValueError("unknown op %r" % (kind,))

        if key is not None:
            keyed[key] = (kind, rid, items, ttl, res)
        emit(res)

    return results, stock, states


def respond(line):
    req = loads(line)
    results, stock, states = process(req["input"])
    return "".join((
        '{"id":', _dumps(req["id"]),
        ',"output":{"results":[', ",".join(results),
        '],"available":', _dumps(stock),
        ',"reservations":', _dumps(states),
        "}}\n",
    ))


def main():
    # The engine creates no reference cycles, so refcounting alone reclaims everything;
    # cyclic GC passes triggered by parsing thousands of small dicts are pure overhead.
    gc.disable()
    readline = sys.stdin.buffer.readline
    out = sys.stdout.buffer
    write = out.write
    flush = out.flush
    while True:
        line = readline()
        if not line:
            break
        if line.isspace():
            continue
        try:
            resp = respond(line)
        except Exception as exc:  # keep serving; report the failure
            print("error: %r" % (exc,), file=sys.stderr)
            req_id = None
            try:
                req_id = loads(line).get("id")
            except Exception:
                pass
            resp = '{"id":%s,"output":{"error":%s}}\n' % (_dumps(req_id), _dumps(str(exc)))
        write(resp.encode())
        flush()


if __name__ == "__main__":
    main()
