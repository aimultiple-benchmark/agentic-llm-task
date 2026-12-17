"""Inventory reservation engine.

Reads one JSON object per stdin line: {"id": str, "input": {...}} and writes
one flushed JSON response line per request before reading the next one.

State machine per reservation ID:
    (none)  --reserve ok------> held --confirm--> confirmed
            --reserve no stock-> rejected
                        held ---cancel---> cancelled (stock released once)
Re-attempting an existing ID yields "conflict"; confirm/cancel on an unknown
ID yields "missing"; confirm/cancel on any non-held state is a no-op that
returns the current state. Baskets (1..8 SKUs) are atomic: all items are
held or none are.

Mutations may carry a request_id: the first command seen for a key and its
response are remembered for the whole trace. Replaying an identical command
(operation + reservation ID + reserve items) returns the saved response
without re-applying effects; a different command under the same key yields
"idempotency_conflict" and changes nothing.
"""

import json
import sys

# Sentinel for "no request_id present" (a present key may be any string,
# including the empty string).
_ABSENT = object()


def main() -> None:
    data_in = sys.stdin.buffer
    out = sys.stdout.buffer
    write = out.write
    flush = out.flush
    loads = json.loads
    dumps = json.dumps

    # State strings.
    s_held = "held"
    s_confirmed = "confirmed"
    s_cancelled = "cancelled"
    s_rejected = "rejected"

    # Shared immutable result objects; json.dumps serializes repeated
    # references independently, so reuse is safe and avoids allocations.
    r_held = {"status": s_held}
    r_conflict = {"status": "conflict"}
    r_rejected = {"status": s_rejected}
    r_missing = {"status": "missing"}
    r_idem = {"status": "idempotency_conflict"}
    state_result = {
        s_held: r_held,
        s_confirmed: {"status": s_confirmed},
        s_cancelled: {"status": s_cancelled},
        s_rejected: r_rejected,
    }

    for line in data_in:
        if line == b"\n" or line == b"":
            continue
        req = loads(line)
        inp = req["input"]
        # Safe to mutate in place: the parsed request is discarded after
        # this trace, and its keys are exactly the initial SKUs.
        stock = inp["initial"]
        states = {}          # reservation_id -> state string (final ledger)
        holds = {}           # reservation_id -> items dict while held
        seen = {}            # request_id -> (command tuple, result object)
        results = []
        add = results.append

        for op in inp["operations"]:
            kind = op["op"]
            if kind == "available":
                # Queries never carry request keys.
                add({"available": stock[op["sku"]]})
                continue
            rid = op["reservation_id"]
            key = op.get("request_id", _ABSENT)
            if key is _ABSENT:
                cmd = None
            else:
                # Command identity: operation + reservation ID + reserve
                # items. Dict equality ignores object-key ordering.
                cmd = (kind, rid, op["items"] if kind == "reserve" else None)
                saved = seen.get(key)
                if saved is not None:
                    # Replay: original response, no repeated effects; a
                    # different command under this key conflicts and leaves
                    # the saved command/response untouched.
                    add(saved[1] if saved[0] == cmd else r_idem)
                    continue
            if kind == "reserve":
                if rid in states:
                    res = r_conflict
                else:
                    items = op["items"]
                    if len(items) == 1:
                        # Fast path for single-SKU requests.
                        sku, qty = next(iter(items.items()))
                        if stock[sku] >= qty:
                            stock[sku] -= qty
                            states[rid] = s_held
                            holds[rid] = items
                            res = r_held
                        else:
                            states[rid] = s_rejected
                            res = r_rejected
                    else:
                        # Atomic basket (2..8 SKUs): check everything first,
                        # then deduct; a single unavailable item rejects the
                        # whole basket without consuming any stock.
                        ok = True
                        for sku, qty in items.items():
                            if stock[sku] < qty:
                                ok = False
                                break
                        if ok:
                            for sku, qty in items.items():
                                stock[sku] -= qty
                            states[rid] = s_held
                            holds[rid] = items
                            res = r_held
                        else:
                            states[rid] = s_rejected
                            res = r_rejected
            elif kind == "confirm":
                st = states.get(rid)
                if st is None:
                    res = r_missing
                elif st == s_held:
                    states[rid] = s_confirmed
                    del holds[rid]
                    res = state_result[s_confirmed]
                else:
                    res = state_result[st]
            else:  # "cancel"
                st = states.get(rid)
                if st is None:
                    res = r_missing
                elif st == s_held:
                    for sku, qty in holds.pop(rid).items():
                        stock[sku] += qty
                    states[rid] = s_cancelled
                    res = state_result[s_cancelled]
                else:
                    res = state_result[st]
            if cmd is not None:
                seen[key] = (cmd, res)
            add(res)

        resp = dumps(
            {
                "id": req["id"],
                "output": {
                    "results": results,
                    "available": stock,
                    "reservations": states,
                },
            },
            separators=(",", ":"),
            ensure_ascii=False,
        )
        write(resp.encode("utf-8"))
        write(b"\n")
        flush()


if __name__ == "__main__":
    main()
