"""Inventory reservation engine over JSON lines on stdin/stdout.

One request per line: {"id": str, "input": {"initial": {...}, "operations": [...]}}.
One response per line, flushed immediately: {"id": str, "output": {...}}.
"""

import gc
import sys
from heapq import heappop, heappush
from json import JSONDecoder, JSONEncoder

# Traces are tree-shaped: nothing we build references itself, so every object
# dies by refcount as soon as a request is answered. The cyclic collector would
# only add latency spikes while rescanning the thousands of dicts that a live
# trace holds, so it stays off.
gc.disable()

# Result fragments come from a tiny fixed set, so per-operation answers are
# emitted as pre-rendered JSON bytes instead of dicts handed to the encoder.
# Only "available" needs a number spliced in.
HELD = b'{"status":"held"}'
REJECTED = b'{"status":"rejected"}'
CONFIRMED = b'{"status":"confirmed"}'
CANCELLED = b'{"status":"cancelled"}'
EXPIRED = b'{"status":"expired"}'
CONFLICT = b'{"status":"conflict"}'
MISSING = b'{"status":"missing"}'
IDEMPOTENCY_CONFLICT = b'{"status":"idempotency_conflict"}'

# Ledger state -> fragment returned when an operation leaves the state alone.
FRAGMENT = {
    "held": HELD,
    "rejected": REJECTED,
    "confirmed": CONFIRMED,
    "cancelled": CANCELLED,
    "expired": EXPIRED,
}

# raw_decode skips the whitespace stripping and trailing-garbage scan of loads().
_decode = JSONDecoder().raw_decode
_encode = JSONEncoder(ensure_ascii=False, separators=(",", ":")).encode


def _json_bytes(value):
    return _encode(value).encode("utf-8", "backslashreplace")


def run_trace(payload):
    """Process one trace and return its output object as serialized JSON bytes."""
    # The parsed initial map belongs to this request alone, so mutate it in
    # place and reuse it as the final "available" map.
    available = payload["initial"]
    states = {}
    # A basket in holds marks a live reservation. A heap entry for a settled
    # hold can be discarded at its deadline because IDs are never reused.
    holds = {}
    deadlines = []
    # request_id -> (op, reservation id, items or None, ttl or None, response)
    memo = {}
    parts = []
    emit = parts.append
    state_of = states.get
    memo_of = memo.get

    for operation in payload["operations"]:
        if deadlines and deadlines[0][0] <= (now := operation.get("now", 0)):
            while True:
                _, expired_id = heappop(deadlines)
                basket = holds.pop(expired_id, None)
                if basket is not None:
                    states[expired_id] = "expired"
                    for sku, qty in basket.items():
                        available[sku] += qty
                if not deadlines or deadlines[0][0] > now:
                    break

        op = operation["op"]
        if op == "available":
            # Queries never carry a request key.
            emit(b'{"available":%d}' % available[operation["sku"]])
            continue

        rid = operation["reservation_id"]
        key = operation.get("request_id")
        if key is not None:
            entry = memo_of(key)
            if entry is not None:
                was_op, was_rid, was_items, was_ttl, answer = entry
                # Dict equality ignores item ordering. TTL is part of reserve
                # identity, while now can change on every replay.
                if (
                    was_rid == rid
                    and was_op == op
                    and (
                        was_items is None
                        or (
                            was_ttl == operation.get("ttl")
                            and was_items == operation["items"]
                        )
                    )
                ):
                    emit(answer)  # replay: original response, effects not redone
                else:
                    emit(IDEMPOTENCY_CONFLICT)
                continue

        if op == "reserve":
            items = operation["items"]
            ttl = operation.get("ttl")
            if rid in states:
                answer = CONFLICT
            else:
                basket = items.items()
                for sku, qty in basket:
                    if available[sku] < qty:
                        states[rid] = "rejected"
                        answer = REJECTED
                        break
                else:
                    if ttl == 0:
                        states[rid] = "expired"
                        answer = EXPIRED
                    else:
                        for sku, qty in basket:
                            available[sku] -= qty
                        holds[rid] = items
                        states[rid] = "held"
                        answer = HELD
                        if ttl is not None:
                            heappush(deadlines, (operation.get("now", 0) + ttl, rid))
            if key is not None:
                memo[key] = (op, rid, items, ttl, answer)
        else:
            state = state_of(rid)
            if state == "held":
                basket = holds.pop(rid)
                if op == "confirm":
                    states[rid] = "confirmed"
                    answer = CONFIRMED
                else:  # cancel
                    states[rid] = "cancelled"
                    for sku, qty in basket.items():
                        available[sku] += qty
                    answer = CANCELLED
            else:
                answer = FRAGMENT.get(state, MISSING)
            if key is not None:
                memo[key] = (op, rid, None, None, answer)
        emit(answer)

    return b'{"results":[%s],"available":%s,"reservations":%s}' % (
        b",".join(parts),
        _json_bytes(available),
        _json_bytes(states),
    )


def main():
    readline = sys.stdin.buffer.readline
    out = sys.stdout.buffer
    write = out.write
    flush = out.flush

    while True:
        line = readline()
        if not line:
            break
        if line[0] != 0x7B:  # not '{': blank line or leading whitespace
            line = line.strip()
            if not line:
                continue
        request = _decode(line.decode())[0]
        write(
            b'{"id":%s,"output":%s}\n'
            % (
                _json_bytes(request["id"]),
                run_trace(request["input"]),
            )
        )
        flush()
        del request


if __name__ == "__main__":
    main()
