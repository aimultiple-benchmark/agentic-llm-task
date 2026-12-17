"""Inventory reservation engine over JSON lines on stdin/stdout.

One request per line: {"id": str, "input": {"initial": {...}, "operations": [...]}}.
One response per line, flushed immediately: {"id": str, "output": {...}}.
"""

import gc
import sys
from heapq import heappop, heappush
from json import JSONDecoder, dumps

# Traces are tree-shaped: nothing we build references itself, so every object
# dies by refcount as soon as a request is answered. The cyclic collector would
# only add latency spikes while rescanning the thousands of dicts that a live
# trace holds, so it stays off.
gc.disable()

# Result fragments come from a tiny fixed set, so per-operation answers are
# emitted as pre-rendered JSON bytes instead of dicts handed to the encoder.
# Only "available" needs a number spliced in.
EXPIRED = b'{"status":"expired"}'
HELD = b'{"status":"held"}'
REJECTED = b'{"status":"rejected"}'
CONFIRMED = b'{"status":"confirmed"}'
CANCELLED = b'{"status":"cancelled"}'
CONFLICT = b'{"status":"conflict"}'
MISSING = b'{"status":"missing"}'
IDEMPOTENCY_CONFLICT = b'{"status":"idempotency_conflict"}'

# Ledger state -> fragment returned when an operation leaves the state alone.
FRAGMENT = {
    "held": HELD,
    "expired": EXPIRED,
    "rejected": REJECTED,
    "confirmed": CONFIRMED,
    "cancelled": CANCELLED,
}

# raw_decode skips the whitespace stripping and trailing-garbage scan of loads().
_decode = JSONDecoder().raw_decode


def _ledger(mapping):
    return dumps(mapping, ensure_ascii=False, separators=(",", ":")).encode("utf-8", "backslashreplace")


def run_trace(payload):
    """Process one trace and return its output object as serialized JSON bytes."""
    # The parsed initial map belongs to this request alone, so mutate it in
    # place and reuse it as the final "available" map.
    available = payload["initial"]
    states = {}
    # Only active holds have a basket. Settling a hold removes it, so its
    # queued deadline can safely be discarded when reached.
    holds = {}
    deadlines = []
    # A keyed mutation keeps both its original identity and its response.
    memo = {}
    parts = []
    emit = parts.append
    state_of = states.get
    memo_of = memo.get

    for operation in payload["operations"]:
        if deadlines:
            now = operation.get("now", 0)
            while deadlines and deadlines[0][0] <= now:
                _, due_id = heappop(deadlines)
                basket = holds.pop(due_id, None)
                if basket is not None:
                    for sku, qty in basket.items():
                        available[sku] += qty
                    states[due_id] = "expired"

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
                # Dictionary equality ignores item order. The clock is
                # deliberately absent from the saved command.
                if (
                    was_rid == rid
                    and was_op == op
                    and was_ttl == operation.get("ttl")
                    and was_items == operation.get("items")
                ):
                    emit(answer)  # replay: original response, effects not redone
                else:
                    # The saved command, its response and the stock all stand.
                    emit(IDEMPOTENCY_CONFLICT)
                continue

        if op == "reserve":
            items = operation["items"]
            ttl = operation.get("ttl")
            if rid in states:
                answer = CONFLICT
            else:
                for sku, qty in items.items():
                    if available[sku] < qty:
                        states[rid] = "rejected"
                        answer = REJECTED
                        break
                else:
                    if ttl == 0:
                        states[rid] = "expired"
                        answer = EXPIRED
                    else:
                        for sku, qty in items.items():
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
            if op == "confirm":
                if state == "held":
                    del holds[rid]
                    states[rid] = "confirmed"
                    answer = CONFIRMED
                elif state is None:
                    answer = MISSING
                else:
                    answer = FRAGMENT[state]
            elif op == "cancel":
                if state == "held":
                    states[rid] = "cancelled"
                    for sku, qty in holds.pop(rid).items():
                        available[sku] += qty
                    answer = CANCELLED
                elif state is None:
                    answer = MISSING
                else:
                    answer = FRAGMENT[state]
            else:
                raise ValueError(f"unknown operation: {op!r}")
            if key is not None:
                memo[key] = (op, rid, None, None, answer)
        emit(answer)

    return b'{"results":[%s],"available":%s,"reservations":%s}' % (
        b",".join(parts),
        _ledger(available),
        _ledger(states),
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
                dumps(request["id"], ensure_ascii=False).encode("utf-8", "backslashreplace"),
                run_trace(request["input"]),
            )
        )
        flush()
        del request


if __name__ == "__main__":
    main()
