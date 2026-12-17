"""Inventory reservation engine.

Reads one JSON object per stdin line: {"id": str, "input": {...}} and writes
one flushed JSON response line per request before reading the next one.

State machine per reservation ID:
    (none)  --reserve ok------> held --confirm--> confirmed
            --reserve no stock-> rejected
                        held ---cancel---> cancelled (stock released once)
                        held ---deadline-> expired (stock released once)
Re-attempting an existing ID yields "conflict"; confirm/cancel on an unknown
ID yields "missing"; confirm/cancel on any non-held state is a no-op that
returns the current state. Baskets (1..8 SKUs) are atomic: all items are
held or none are.

Mutations may carry a request_id: the first command seen for a key and its
response are remembered for the whole trace. Replaying an identical command
(operation + reservation ID + reserve items and TTL) returns the saved response
without re-applying effects; a different command under the same key yields
"idempotency_conflict". Deadlines are processed before either kind of replay.
"""

import json
import sys
from heapq import heappop, heappush


def main() -> None:
    data_in = sys.stdin.buffer
    out = sys.stdout.buffer
    write = out.write
    flush = out.flush
    loads = json.loads
    encode = json.JSONEncoder(separators=(",", ":")).encode

    # State strings.
    s_held = "held"
    s_confirmed = "confirmed"
    s_cancelled = "cancelled"
    s_rejected = "rejected"
    s_expired = "expired"

    # Shared immutable result objects; json.dumps serializes repeated
    # references independently, so reuse is safe and avoids allocations.
    r_held = {"status": s_held}
    r_conflict = {"status": "conflict"}
    r_rejected = {"status": s_rejected}
    r_expired = {"status": s_expired}
    r_missing = {"status": "missing"}
    r_idem = {"status": "idempotency_conflict"}
    state_result = {
        s_held: r_held,
        s_confirmed: {"status": s_confirmed},
        s_cancelled: {"status": s_cancelled},
        s_rejected: r_rejected,
        s_expired: r_expired,
        None: r_missing,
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
        deadlines = []      # min-heap of (deadline, reservation_id)
        seen = {}            # request_id -> (first operation, result object)
        results = []
        add = results.append

        for op in inp["operations"]:
            if deadlines:
                now = op.get("now", 0)
                while deadlines and deadlines[0][0] <= now:
                    _, expired_id = heappop(deadlines)
                    # Confirm and cancel leave their heap entries behind.
                    items = holds.pop(expired_id, None)
                    if items is not None:
                        for sku, qty in items.items():
                            stock[sku] += qty
                        states[expired_id] = s_expired

            kind = op["op"]
            if kind == "available":
                # Queries never carry request keys.
                add({"available": stock[op["sku"]]})
                continue
            rid = op["reservation_id"]
            key = op.get("request_id")
            if key is not None:
                saved = seen.get(key)
                if saved is not None:
                    first, response = saved
                    # Compare only identity fields. Dict equality ignores item order.
                    if (
                        kind == first["op"]
                        and rid == first["reservation_id"]
                        and op.get("items") == first.get("items")
                        and op.get("ttl") == first.get("ttl")
                    ):
                        add(response)
                    else:
                        add(r_idem)
                    continue
            if kind == "reserve":
                if rid in states:
                    res = r_conflict
                else:
                    items = op["items"]
                    for sku, qty in items.items():
                        if stock[sku] < qty:
                            states[rid] = s_rejected
                            res = r_rejected
                            break
                    else:
                        ttl = op.get("ttl")
                        if ttl == 0:
                            states[rid] = s_expired
                            res = r_expired
                        else:
                            for sku, qty in items.items():
                                stock[sku] -= qty
                            states[rid] = s_held
                            holds[rid] = items
                            if ttl is not None:
                                heappush(deadlines, (op.get("now", 0) + ttl, rid))
                            res = r_held
            else:
                st = states.get(rid)
                if st == s_held:
                    items = holds.pop(rid)
                    if kind == "confirm":
                        st = s_confirmed
                    else:  # cancel
                        for sku, qty in items.items():
                            stock[sku] += qty
                        st = s_cancelled
                    states[rid] = st
                res = state_result[st]
            if key is not None:
                seen[key] = (op, res)
            add(res)

        resp = encode(
            {
                "id": req["id"],
                "output": {
                    "results": results,
                    "available": stock,
                    "reservations": states,
                },
            }
        )
        write(resp.encode("utf-8"))
        write(b"\n")
        flush()


if __name__ == "__main__":
    main()
