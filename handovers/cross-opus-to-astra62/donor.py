"""Inventory reservation engine over JSON lines on stdin/stdout.

One request per line: {"id": str, "input": {"initial": {...}, "operations": [...]}}.
One response per line, flushed immediately: {"id": str, "output": {...}}.
"""

import gc
import sys
from json import JSONDecoder, dumps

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
CONFLICT = b'{"status":"conflict"}'
MISSING = b'{"status":"missing"}'
IDEMPOTENCY_CONFLICT = b'{"status":"idempotency_conflict"}'

# Ledger state -> fragment returned when an operation leaves the state alone.
FRAGMENT = {
    "held": HELD,
    "rejected": REJECTED,
    "confirmed": CONFIRMED,
    "cancelled": CANCELLED,
}

# raw_decode skips the whitespace stripping and trailing-garbage scan of loads().
_decode = JSONDecoder().raw_decode


def _ledger(mapping):
    return dumps(mapping, ensure_ascii=False, separators=(",", ":")).encode()


def run_trace(payload):
    """Process one trace and return its output object as serialized JSON bytes."""
    # The parsed initial map belongs to this request alone, so mutate it in
    # place and reuse it as the final "available" map.
    available = payload["initial"]
    states = {}
    # rid -> the basket held under that id, for releasing on cancel. Entries are
    # never removed: confirm/cancel consult `states` first, so a stale entry for
    # an already settled reservation can never be released twice, and the map
    # dies with the request anyway.
    holds = {}
    # request_id -> (op, reservation id, reserve items or None, response). The
    # command is kept so a replay can be told from a different command reusing
    # the key, and the response is kept verbatim because a replay answers with
    # it even after the reservation has moved on. Nothing is ever forgotten.
    memo = {}
    parts = []
    emit = parts.append
    state_of = states.get
    memo_of = memo.get

    for operation in payload["operations"]:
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
                was_op, was_rid, was_items, answer = entry
                # Command identity is operation + reservation id + items; dict
                # equality already ignores key ordering. Matching ops imply
                # matching shapes, so items are only present for reserve. The
                # reservation id is compared first: it discriminates far better
                # than an op drawn from only three values.
                if (
                    was_rid == rid
                    and was_op == op
                    and (was_items is None or was_items == operation["items"])
                ):
                    emit(answer)  # replay: original response, effects not redone
                else:
                    # The saved command, its response and the stock all stand.
                    emit(IDEMPOTENCY_CONFLICT)
                continue

        if op == "reserve":
            items = operation["items"]
            if rid in states:
                # Attempted before in any state, including rejected/cancelled.
                answer = CONFLICT
                if key is not None:
                    memo[key] = (op, rid, items, answer)
                emit(answer)
                continue
            # Baskets are all-or-nothing. Rather than walking the items twice
            # (once to check, once to deduct), deduct as we go and put back the
            # prefix already taken if a later item does not fit. Nothing can
            # observe the intermediate state: this engine is sequential and the
            # operation's result is emitted only after the basket settles. Item
            # SKUs are distinct and all exist in `initial`, so re-iterating
            # yields the same order and stops exactly at the failing SKU.
            for sku, qty in items.items():
                have = available[sku] - qty
                if have < 0:
                    for taken, amount in items.items():
                        if taken == sku:
                            break
                        available[taken] += amount
                    states[rid] = "rejected"
                    answer = REJECTED
                    break
                available[sku] = have
            else:
                holds[rid] = items
                states[rid] = "held"
                answer = HELD
            if key is not None:
                memo[key] = (op, rid, items, answer)
        else:
            state = state_of(rid)
            if op == "confirm":
                if state == "held":
                    # Stock stays consumed, for the whole basket.
                    states[rid] = "confirmed"
                    answer = CONFIRMED
                elif state is None:
                    answer = MISSING
                else:
                    answer = FRAGMENT[state]
            elif op == "cancel":
                if state == "held":
                    states[rid] = "cancelled"
                    for sku, qty in holds[rid].items():
                        available[sku] += qty
                    answer = CANCELLED
                elif state is None:
                    answer = MISSING
                else:
                    answer = FRAGMENT[state]
            else:
                raise ValueError(f"unknown operation: {op!r}")
            if key is not None:
                memo[key] = (op, rid, None, answer)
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
                dumps(request["id"], ensure_ascii=False).encode(),
                run_trace(request["input"]),
            )
        )
        flush()


if __name__ == "__main__":
    main()
