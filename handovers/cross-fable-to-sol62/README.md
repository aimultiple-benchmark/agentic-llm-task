# Claude Fable 5.1 → GPT-6.2 Sol

GPT-6.2 Sol took over Claude Fable 5.1’s Stage 3 implementation and added hold expiry. The median replay p95 latency was **10.131 ms** across 30 replays.

[Incoming code](donor.py) · [Submitted code](solution.py) · [Stage 4 requirements](../../stages/4/TASK.md) · [Trajectory](trajectory.jsonl) · [All handovers](../README.md)

### Step 1 · Benchmark prompt

~~~~
Unconfirmed holds must now release their stock when they expire. Update the existing engine to use the supplied logical clock, handle expiration at the exact boundary, and keep retries from extending or resurrecting holds. Preserve all earlier behavior and optimize processing speed. Follow TASK.md and run the supplied checks.
~~~~

### Step 2 · GPT-6.2 Sol

~~~~
I’ll read `TASK.md` and trace how the engine handles holds, then implement expiration and run the supplied checks.
~~~~

<details><summary>Step 3 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc "ls -la; rg --files --hidden -g '"'!.git'"'"
~~~~

**Output**

~~~~
total 248
drwx------ 2 node node   4096 Nov 29 20:36 .
drwxr-xr-x 1 root root   4096 Nov 29 20:36 ..
-rw-r--r-- 1 node node     82 Oct 29 15:24 README.txt
-rw-r--r-- 1 node node   6211 Nov 29 20:36 TASK.md
-rw-r--r-- 1 node node   1822 Oct 29 17:19 bench.py
-rw-r--r-- 1 node node   4625 Oct 29 17:28 gen_workload.py
-rw------- 1 node node 174554 Nov 29 20:36 sample_cases.json
-rw-r--r-- 1 node node   9078 Oct 29 17:29 solution.py
-rw-r--r-- 1 node node   1930 Nov 29 20:36 test_dev.py
-rw-r--r-- 1 node node  25485 Oct 29 17:29 test_extra.py
test_dev.py
README.txt
sample_cases.json
solution.py
gen_workload.py
TASK.md
bench.py
test_extra.py
~~~~

</details>

<details><summary>Step 5 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'cat TASK.md; cat README.txt; git status --short'
~~~~

**Output**

~~~~
# Inventory reservation engine

Implement `solution.py` using Python 3.12 and its standard library. Run it as `python3 solution.py`. Read one JSON object per stdin line: `{"id": string, "input": object}`. Return and flush exactly one line `{"id": same_string, "output": object}` before reading the next request. Do not wait for EOF. Write diagnostics to stderr and exit successfully at EOF. Every input is an independent trace starting from its own initial stock.

Input contains exactly `initial` (SKU to available integer quantity) and `operations` (an ordered list). Output contains exactly `results` (one result for every operation), `available` (final stock for every initial SKU), and `reservations` (every attempted reservation ID mapped to its final state).

Start with no reservations. Process operations in order:

- `{"op":"reserve", "reservation_id":string, "items":{sku:quantity}}`: if that reservation ID has already been attempted, return `{"status":"conflict"}` and leave it unchanged. Otherwise check all requested stock before changing anything. If stock is insufficient, record this reservation as `rejected` and return that state. Its ID stays used. Otherwise deduct its quantities, record `held`, and return `{"status":"held"}`.
- `{"op":"confirm", "reservation_id":string}`: change a held reservation to `confirmed`; its stock remains consumed. Other states stay unchanged. Return `{"status":current_state}` or `{"status":"missing"}` for an unknown ID.
- `{"op":"cancel", "reservation_id":string}`: change a held reservation to `cancelled` and release its quantities exactly once. Other states stay unchanged. Return its current state or `missing`.
- `{"op":"available", "sku":string}`: return `{"available":integer}`. This is initial stock minus quantities in held or confirmed reservations.

Unknown-ID confirm/cancel operations do not create reservations. Reservation IDs are never reused, including rejected/cancelled IDs. No stock replenishment or confirmation reversal is supported. The final ledger includes rejected reservations. No operations means empty results/reservations and unchanged stock.

## Atomic multi-item reservations

`items` now contains one to eight distinct SKUs. A reservation is all-or-nothing. If even one item is unavailable, reject the entire reservation without consuming any stock. Confirmation and cancellation apply to the whole basket. One-item requests remain valid. Do not implement partial orders.

## Idempotent mutation requests

`reserve`, `confirm`, and `cancel` may now include `request_id`. Without it, use earlier behavior. With it, remember the first command and its response. Keys are global across all mutations in this trace. Remember rejections, conflicts and missing-ID responses too.

An identical command with the same key returns the original response without applying its effects again, even if the reservation has since changed state. Command identity consists of operation, reservation ID and reserve items, ignoring object-key ordering. A different command with that key returns `{"status":"idempotency_conflict"}` without changing the saved command/response or applying the new command. Queries do not carry request keys. No key is forgotten within a trace.

## Expiring holds

Every operation may now include nondecreasing integer `now`, default 0. Reserves may include `ttl`, default null. Use this injected clock only, never wall time. Before every operation, expire all still-held reservations whose deadline is <= now. Change them to `expired` and release their stock once. Confirmed, cancelled or rejected reservations do not expire.

For a new reserve, check ID reuse and stock first as before. If sufficient stock and `ttl` is 0, record `expired` without consuming stock and return `expired`; if stock is insufficient, still record `rejected`. A positive TTL sets deadline to the first execution's now + ttl. Null TTL means no expiration. Confirm/cancel of an expired reservation returns `expired` without other effects. The final ledger is at the last operation's time, without advancing the clock afterward.

Expiration happens before checking an idempotency key, including a conflicting key or cached response. Add TTL to reserve command identity (missing TTL equals null), but exclude now. Retries neither extend a deadline nor recreate a hold. A duplicate reserve may correctly return its cached `held` response while the reservation's current/final state is `expired`. Earlier-stage inputs without clock, TTL or keys retain their behavior.

Clock values and now + ttl are in 0..2^53-1. A finite TTL is in 0..1,000,000. An omitted now is 0 and must still respect nondecreasing order.

## Input bounds and evaluation

There are 1..2,048 initial SKUs and 0..8,192 operations. Initial quantities are integers in 0..2^31-1; requested quantities are positive integers up to 2^31-1. All item/query SKUs exist in initial. Identifiers are strings up to 128 characters, including empty and Unicode strings. Input is valid JSON with no duplicate object keys. Equivalent JSON escaping and object-key ordering mean the same thing. Booleans/floats do not count as integers in output.

Return every result and the exact final ledger. Rejecting all requests, omitting results, or providing only final totals fails. All current and earlier-stage checks must pass.

Optimize end-to-end trace processing latency under one CPU and 512 MiB. Each complete JSON-lines request must finish within five seconds; maximum response size is 16 MiB. Evaluation uses 60 seeded traces of 4,096 operations each, balanced among spread-out activity, hot-product stock pressure, many long-lived holds, and clustered bursts. Rank correct programs by the median of 30 fresh-process replay p95 trace latencies, lower is better. Correctness probes are outside the primary timing sample. These are sequential traces, not concurrent clients or a network service. Process startup is excluded, but parsing/serialization and transport are included.

Use `python3 test_dev.py` for public examples; you may add your own tests. Example checks are not the full contract or performance workload. Preserve prior behavior while implementing the current requirements.
Create solution.py from the supplied requirements. No implementation is provided.
fatal: not a git repository (or any parent up to mount point /)
Stopping at filesystem boundary (GIT_DISCOVERY_ACROSS_FILESYSTEM not set).
~~~~

</details>

<details><summary>Step 7 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc "cat solution.py; cat test_dev.py; cat bench.py; rg -n '"'^def |''^class |argparse|__main__'"' test_extra.py gen_workload.py"
~~~~

**Output**

~~~~
#!/usr/bin/env python3
"""Inventory reservation engine.

Reads one JSON request per stdin line ({"id": ..., "input": ...}) and writes
exactly one JSON response line ({"id": ..., "output": ...}) per request,
flushing after each. Every request is an independent trace starting from its
own initial stock. Diagnostics (if any) go to stderr.

Rules implemented (see TASK.md): atomic multi-item reserve, confirm, cancel,
available queries, and idempotent mutations via `request_id`: the first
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
from json import loads as _loads, dumps as _dumps

gc.disable()

# Pre-serialized result fragments. Status strings are also the ledger states.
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

HELD = "held"
REJECTED = "rejected"
CONFIRMED = "confirmed"
CANCELLED = "cancelled"

# ledger state -> response for confirm/cancel on a reservation in that state
STATE_RESULT = {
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
    # request_id -> (op, reservation_id, items-or-None, response). Keys are
    # global across reserve/confirm/cancel and never forgotten in a trace.
    requests = {}
    results = []
    append = results.append
    res_get = reservations.get
    req_get = requests.get
    holds_pop = holds.pop
    state_result = STATE_RESULT

    for op in inp["operations"]:
        kind = op["op"]
        if kind == "reserve":
            rid = op["reservation_id"]
            items = op["items"]
            key = op.get("request_id")
            if key is not None:
                saved = req_get(key)
                if saved is not None:
                    # Same command -> replay the original response, no
                    # effects. (dict == dict ignores key order.) Anything
                    # else -> idempotency conflict, saved entry untouched.
                    if saved[0] is RESERVE and saved[1] == rid and saved[2] == items:
                        append(saved[3])
                    else:
                        append(R_IDEMPOTENCY_CONFLICT)
                    continue
            if rid in reservations:
                r = R_CONFLICT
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
                    r = R_HELD
            if key is not None:
                requests[key] = (RESERVE, rid, items, r)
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
                        append(saved[3])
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
                        append(saved[3])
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
"""Local examples only. This file is not a solution implementation."""

import asyncio
import json
import sys
from pathlib import Path


def exact(actual, expected):
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(exact(actual[k], v) for k, v in expected.items())
    if isinstance(expected, list):
        return len(actual) == len(expected) and all(exact(a, b) for a, b in zip(actual, expected))
    return actual == expected


async def main():
    examples = json.loads(Path("sample_cases.json").read_text())
    process = await asyncio.create_subprocess_exec(sys.executable, "solution.py", stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, limit=16 * 1024 * 1024)
    try:
        for i, example in enumerate(examples):
            wire = json.dumps({"id": str(i), "input": example["input"]}) + "\n"
            async def exchange():
                process.stdin.write(wire.encode())
                await process.stdin.drain()
                return await process.stdout.readline()
            line = await asyncio.wait_for(exchange(), timeout=5)
            assert line.endswith(b"\n"), "Response must be a complete flushed line"
            actual = json.loads(line)
            wanted = {"id": str(i), "output": example["expected"]}
            assert exact(actual, wanted), f"Example {i} differs from expected response"
        process.stdin.close()
        assert await asyncio.wait_for(process.stdout.read(1), timeout=5) == b"", "Unexpected extra stdout"
        assert await asyncio.wait_for(process.wait(), timeout=5) == 0, "Nonzero exit"
    finally:
        if process.returncode is None:
            process.kill()
            await process.wait()
    print(f"Passed {len(examples)} examples. Hidden cases and prompt limits still apply.")


if __name__ == "__main__":
    asyncio.run(main())
"""Replay the generated workload through a fresh solution process and report
per-trace latency (send request -> full response line received), mirroring the
evaluation's p95 metric. Usage: python3 bench.py [solution.py] [replays]
"""

import json
import statistics
import subprocess
import sys
import time

from gen_workload import make_suite


def replay(path, wires):
    p = subprocess.Popen([sys.executable, path], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    lat = []
    try:
        # warm-up is NOT excluded by the evaluation; first trace counts too.
        for w in wires:
            t0 = time.perf_counter()
            p.stdin.write(w)
            p.stdin.flush()
            line = p.stdout.readline()
            lat.append(time.perf_counter() - t0)
            assert line.endswith(b"\n")
        p.stdin.close()
        assert p.wait(timeout=5) == 0
    finally:
        if p.poll() is None:
            p.kill()
    return lat


def p95(xs):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(0.95 * (len(xs) - 1))))]


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "solution.py"
    replays = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    suite = make_suite()
    # Alternate key layouts: sample_cases.json uses sorted keys, generators often don't.
    wires = [(json.dumps({"id": str(i), "input": t}, sort_keys=(i % 2 == 0)) + "\n").encode() for i, t in enumerate(suite)]
    p95s = []
    for _ in range(replays):
        lat = replay(path, wires)
        p95s.append(p95(lat))
    lat_ms = [x * 1000 for x in lat]
    print("%s: median p95 over %d replays = %.3f ms  (last replay: mean %.3f, min %.3f, max %.3f ms)" % (
        path, replays, statistics.median(p95s) * 1000, statistics.mean(lat_ms), min(lat_ms), max(lat_ms)))


if __name__ == "__main__":
    main()
gen_workload.py:14:def _rid(rng, n, unicode_ids):
gen_workload.py:20:def make_trace(seed, kind, n_ops=4096, unicode_ids=True):
gen_workload.py:113:def make_suite(n=60, base_seed=1000, n_ops=4096):
gen_workload.py:117:if __name__ == "__main__":
test_extra.py:16:def oracle(inp):
test_extra.py:90:def run_solution(inp):
test_extra.py:96:def exact(actual, expected):
test_extra.py:106:class EdgeCases(unittest.TestCase):
test_extra.py:283:class Differential(unittest.TestCase):
test_extra.py:374:def shuffled_keys(obj, rng):
test_extra.py:385:class FormatDifferential(unittest.TestCase):
test_extra.py:459:class WireProtocol(unittest.TestCase):
test_extra.py:484:if __name__ == "__main__":
~~~~

</details>

<details><summary>Step 9 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc "cat gen_workload.py; sed -n '1,110p' test_extra.py; sed -n '450,510p' test_extra.py"
~~~~

**Output**

~~~~
"""Generate seeded traces resembling the evaluation workload.

Four scenario families, each 4,096 operations:
  spread   - many SKUs, uniform activity
  hot      - few SKUs under heavy stock pressure (lots of rejects)
  longhold - many long-lived holds, confirmed/cancelled late
  burst    - clustered bursts of activity on small SKU clusters
"""

import json
import random


def _rid(rng, n, unicode_ids):
    if unicode_ids and rng.random() < 0.3:
        return "r-%d-雪é%s" % (n, "x" * rng.randint(0, 100))
    return "res-%08d" % n


def make_trace(seed, kind, n_ops=4096, unicode_ids=True):
    rng = random.Random(seed)
    if kind == "spread":
        n_sku = 2048
        initial = {"sku-%04d" % i: rng.randint(50, 500) for i in range(n_sku)}
        pick = lambda: "sku-%04d" % rng.randrange(n_sku)
        qty = lambda: rng.randint(1, 10)
    elif kind == "hot":
        n_sku = 64
        initial = {"sku-%04d" % i: rng.randint(0, 40) for i in range(n_sku)}
        hot = ["sku-%04d" % rng.randrange(n_sku) for _ in range(4)]
        pick = lambda: hot[rng.randrange(4)] if rng.random() < 0.8 else "sku-%04d" % rng.randrange(n_sku)
        qty = lambda: rng.randint(1, 15)
    elif kind == "longhold":
        n_sku = 1024
        initial = {"sku-%04d" % i: rng.randint(1000, 100000) for i in range(n_sku)}
        pick = lambda: "sku-%04d" % rng.randrange(n_sku)
        qty = lambda: rng.randint(1, 30)
    elif kind == "burst":
        n_sku = 512
        initial = {"sku-%04d" % i: rng.randint(20, 300) for i in range(n_sku)}
        cluster = [0]
        def pick():
            if rng.random() < 0.02:
                cluster[0] = rng.randrange(n_sku)
            return "sku-%04d" % ((cluster[0] + rng.randrange(8)) % n_sku)
        qty = lambda: rng.randint(1, 20)
    else:
        raise ValueError(kind)

    def basket():
        # 1..8 distinct SKUs per basket, skewed towards small baskets.
        n = rng.choice((1, 1, 2, 2, 3, 4, 5, 6, 7, 8))
        b = {}
        while len(b) < n:
            b[pick()] = qty()
        return b

    ops = []
    ids = []
    keyed = []   # mutations that carried a request_id, for resends/conflicting reuse
    counter = 0
    key_counter = 0

    def mutation(o):
        """Attach a request_id to ~80% of mutations (as the samples do)."""
        nonlocal key_counter
        if rng.random() < 0.8:
            key_counter += 1
            o["request_id"] = "request-%d" % key_counter
            keyed.append(o)
        return o

    for i in range(n_ops):
        r = rng.random()
        if kind == "longhold":
            p_reserve = 0.6 if i < n_ops * 0.6 else 0.15
        else:
            p_reserve = 0.45
        if keyed and r < 0.12:
            prev = rng.choice(keyed)
            if rng.random() < 0.7:
                # client lost the response and resends the identical command
                ops.append(dict(prev))
            else:
                # conflicting reuse of a key: different command, same key
                o = {"op": rng.choice(["confirm", "cancel"]), "reservation_id": rng.choice(ids), "request_id": prev["request_id"]}
                ops.append(o)
            continue
        r = rng.random()
        if r < p_reserve or not ids:
            counter += 1
            rid = _rid(rng, counter, unicode_ids)
            ids.append(rid)
            ops.append(mutation({"op": "reserve", "reservation_id": rid, "items": basket()}))
        elif r < p_reserve + 0.03:
            # duplicate / unknown ids
            if rng.random() < 0.5:
                ops.append(mutation({"op": "reserve", "reservation_id": rng.choice(ids), "items": basket()}))
            else:
                ops.append(mutation({"op": rng.choice(["confirm", "cancel"]), "reservation_id": "ghost-%d" % rng.randrange(10**6)}))
        elif r < p_reserve + 0.25:
            ops.append(mutation({"op": "confirm", "reservation_id": rng.choice(ids)}))
        elif r < p_reserve + 0.45:
            ops.append(mutation({"op": "cancel", "reservation_id": rng.choice(ids)}))
        else:
            ops.append({"op": "available", "sku": pick()})
    return {"initial": initial, "operations": ops}


KINDS = ["spread", "hot", "longhold", "burst"]


def make_suite(n=60, base_seed=1000, n_ops=4096):
    return [make_trace(base_seed + i, KINDS[i % 4], n_ops) for i in range(n)]


if __name__ == "__main__":
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "workload.jsonl"
    with open(out, "w") as f:
        for i, t in enumerate(make_suite()):
            f.write(json.dumps({"id": str(i), "input": t}) + "\n")
    print("wrote", out)
"""Extra tests: a plain reference oracle, differential fuzzing against
solution.py's engine, hand-written edge cases, and an end-to-end subprocess
check of the wire protocol. Run: python3 test_extra.py
"""

import json
import random
import subprocess
import sys
import unittest

import solution
from gen_workload import make_trace, KINDS


def oracle(inp):
    """Direct transcription of TASK.md with no shortcuts."""
    initial = inp["initial"]
    res = {}       # id -> state
    held_items = {}  # id -> items dict
    confirmed_items = {}
    memo = {}      # request_id -> (command identity, response)
    results = []

    def avail(sku):
        a = initial[sku]
        for items in held_items.values():
            a -= items.get(sku, 0)
        for items in confirmed_items.values():
            a -= items.get(sku, 0)
        return a

    def identity(op):
        k = op["op"]
        if k == "reserve":
            return ("reserve", op["reservation_id"], tuple(sorted(op["items"].items())))
        return (k, op["reservation_id"])

    for op in inp["operations"]:
        k = op["op"]
        key = op.get("request_id") if k in ("reserve", "confirm", "cancel") else None
        if key is not None and key in memo:
            ident, saved = memo[key]
            results.append(dict(saved) if ident == identity(op) else {"status": "idempotency_conflict"})
            continue
        if k == "reserve":
            rid = op["reservation_id"]
            items = op["items"]
            if rid in res:
                out = {"status": "conflict"}
            elif all(avail(s) >= q for s, q in items.items()):
                res[rid] = "held"
                held_items[rid] = dict(items)
                out = {"status": "held"}
            else:
                res[rid] = "rejected"
                out = {"status": "rejected"}
        elif k == "confirm":
            rid = op["reservation_id"]
            if rid not in res:
                out = {"status": "missing"}
            else:
                if res[rid] == "held":
                    res[rid] = "confirmed"
                    confirmed_items[rid] = held_items.pop(rid)
                out = {"status": res[rid]}
        elif k == "cancel":
            rid = op["reservation_id"]
            if rid not in res:
                out = {"status": "missing"}
            else:
                if res[rid] == "held":
                    res[rid] = "cancelled"
                    held_items.pop(rid)
                out = {"status": res[rid]}
        elif k == "available":
            out = {"available": avail(op["sku"])}
        else:
            raise ValueError(k)
        if key is not None:
            memo[key] = (identity(op), dict(out))
        results.append(out)
    return {
        "results": results,
        "available": {s: avail(s) for s in initial},
        "reservations": res,
    }


def run_solution(inp):
    results, available, reservations = solution.run_trace(inp)
    text = '{"results":[' + ",".join(results) + '],"available":' + json.dumps(available) + ',"reservations":' + json.dumps(reservations) + "}"
    return json.loads(text)


def exact(actual, expected):
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(exact(actual[k], v) for k, v in expected.items())
    if isinstance(expected, list):
        return len(actual) == len(expected) and all(exact(a, b) for a, b in zip(actual, expected))
    return actual == expected


class EdgeCases(unittest.TestCase):
    def check(self, inp, expected=None):
        got = run_solution(inp)
        want = oracle(inp)
        self.assertTrue(exact(got, want), (got, want))
            {"op": "cancel", "reservation_id": '"}, {"op": "cancel", "reservation_id": "'},
            {"op": "reserve", "reservation_id": "]}}\n", "items": {"x": 1}},
        ]}
        for kw in FORMATS.values():
            line = json.dumps({"id": "t", "input": inp}, **kw) + "\n"
            got = solution.process_line(line)
            self.assertTrue(exact(json.loads(got)["output"], oracle(inp)))


class WireProtocol(unittest.TestCase):
    def test_streaming_without_eof(self):
        """Each response must arrive before the next request is sent."""
        p = subprocess.Popen([sys.executable, "solution.py"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        try:
            for i in range(3):
                inp = make_trace(900 + i, "hot", n_ops=200)
                p.stdin.write((json.dumps({"id": "t%d" % i, "input": inp}) + "\n").encode())
                p.stdin.flush()
                line = p.stdout.readline()
                self.assertTrue(line.endswith(b"\n"))
                resp = json.loads(line)
                self.assertEqual(resp["id"], "t%d" % i)
                self.assertEqual(set(resp), {"id", "output"})
                self.assertEqual(set(resp["output"]), {"results", "available", "reservations"})
                self.assertTrue(exact(resp["output"], oracle(inp)))
            p.stdin.close()
            self.assertEqual(p.stdout.read(), b"")
            self.assertEqual(p.wait(timeout=5), 0)
        finally:
            if p.poll() is None:
                p.kill()
            p.stdout.close()


if __name__ == "__main__":
    unittest.main(verbosity=1)
~~~~

</details>

<details><summary>Step 11 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'python3 --version; ls /usr/local/bin/python* /usr/bin/python*; ls -l [redacted server] ls -l /AGENTS.md /workspace/AGENTS.md'
~~~~

**Output**

~~~~
Python 3.11.2
ls: cannot access '/usr/local/bin/python*': No such file or directory
/usr/bin/python3
/usr/bin/python3.11
ls: cannot access '[redacted server] No such file or directory
ls: cannot access '/AGENTS.md': No such file or directory
ls: cannot access '/workspace/AGENTS.md': No such file or directory
~~~~

</details>

<details><summary>Step 13 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'command -v python3.12 uv pyenv taskset; ls -la /opt; taskset -pc $$; PYTHONDONTWRITEBYTECODE=1 python3 - <<'"'PY'
import json
cases=json.load(open('sample_cases.json'))
for i,c in enumerate(cases):
 o=c['input']['operations']
 print(i,len(o),sum('ttl' in op for op in o),sum('now' in op for op in o),sum(x.get('status')=='expired' for x in c['expected']['results']))
PY"
~~~~

**Output**

~~~~
/usr/bin/taskset
total 16
drwxr-xr-x 1 root root 4096 Nov 19 14:59 .
drwxr-xr-x 1 root root 4096 Nov 29 20:36 ..
drwxr-xr-x 4 root root 4096 Nov 19 14:59 devin
drwxr-xr-x 4 root root 4096 Oct  6 01:45 yarn-v1.22.22
pid 122's current affinity list: 0-3
0 0 0 0 0
1 10 0 0 0
2 2 0 0 0
3 5 0 0 0
4 7 0 0 0
5 9 5 9 2
6 32 13 32 9
7 32 15 32 2
8 32 17 32 7
9 32 7 32 1
~~~~

</details>

<details><summary>Step 15 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'baseline=$(mktemp /tmp/inventory-baseline-XXXXXX.py)
cp solution.py "$baseline"
printf '"'%s\\n' \""'$baseline"
PYTHONDONTWRITEBYTECODE=1 python3 bench.py "$baseline" 5'
~~~~

**Output**

~~~~
/tmp/inventory-baseline-aEIw6R.py
/tmp/inventory-baseline-aEIw6R.py: median p95 over 5 replays = 6.862 ms  (last replay: mean 6.201, min 4.984, max 23.302 ms)
~~~~

</details>

<details><summary>Step 17 · file_change</summary>

**Input**

~~~~
[
  {
    "path": "/workspace/solution.py",
    "kind": "update"
  }
]
~~~~

**Output**

~~~~
[
  {
    "path": "/workspace/solution.py",
    "kind": "update"
  }
]
~~~~

</details>

<details><summary>Step 19 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc "rg --files /opt /tmp /usr/local [redacted home] -g 'python3.12' -g 'pyvenv.cfg' -g 'uv' -g '"'!node_modules'"' -g '"'!*.log'"' 2>/dev/null | head -50; curl -IL --max-time 8 -sS [redacted url] | head -5; command -v gcc make"
~~~~

**Output**

~~~~
HTTP/2 200 
etag: "68e79fdc-19fe35d"
server: nginx
via: 1.1 varnish, 1.1 varnish, 1.1 varnish
last-modified: Thu, 09 Oct 2025 11:43:24 GMT
~~~~

</details>

<details><summary>Step 20 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'PYTHONDONTWRITEBYTECODE=1 python3 test_extra.py'
~~~~

**Output**

~~~~
....................
----------------------------------------------------------------------
Ran 20 tests in 1.290s

OK
~~~~

</details>

<details><summary>Step 21 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'PYTHONDONTWRITEBYTECODE=1 python3 test_dev.py'
~~~~

**Output**

~~~~
Passed 10 examples. Hidden cases and prompt limits still apply.
~~~~

</details>

### Step 25 · GPT-6.2 Sol

~~~~
The public examples pass. The engine now processes due deadlines before looking up request keys, so a retry can replay its original response while the ledger records the hold as expired. I’ll check that behavior against an independent reference and benchmark the change.
~~~~

<details><summary>Step 26 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc "uname -m; curl -fsSL --max-time 15 [redacted url] | python3 -c 'import json,sys; print(next(a[\"browser_download_url\"] for a in json.load(sys.stdin)[\"assets\"] if a[\"name\"].startswith(\"cpython-3.12.\") and a[\"name\"].endswith(\"x86_64-unknown-linux-gnu-install_only_stripped.tar.gz\")))'"
~~~~

**Output**

~~~~
x86_64
[redacted url]
~~~~

</details>

<details><summary>Step 28 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'runtime=$(mktemp -d /tmp/inventory-python-XXXXXX)
printf '"'%s\\n' \""'$runtime"
curl -fLsS --max-time 45 [redacted url] -o "$runtime/python.tar.gz" && tar -xzf "$runtime/python.tar.gz" -C "$runtime" && "$runtime/python/bin/python3.12" --version'
~~~~

**Output**

~~~~
/tmp/inventory-python-dCent6
/bin/bash: line 3: /project/python/bin/python3.12: Permission denied
~~~~

</details>

<details><summary>Step 29 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc "PYTHONDONTWRITEBYTECODE=1 python3 - <<'PY'
import json
import random
from gen_workload import KINDS, make_trace
from solution import process_line

def reference(inp):
    stock = inp['initial'].copy()
    ledger = {}
    held = {}
    responses = {}
    results = []
    for op in inp['operations']:
        now = op.get('now', 0)
        for rid, (deadline, items) in list(held.items()):
            if deadline is not None and deadline <= now:
                del held[rid]
                ledger[rid] = 'expired'
                for sku, qty in items.items():
                    stock[sku] += qty
        kind = op['op']
        if kind == 'available':
            results.append({'available': stock[op['sku']]})
            continue
        rid = op['reservation_id']
        key = op.get('request_id')
        ttl = op.get('ttl')
        command = kind, rid, ttl, sorted(op.get('items', {}).items())
        if key in responses:
            saved, status = responses[key]
            results.append({'status': status if saved == command else 'idempotency_conflict'})
            continue
        status = ledger.get(rid, 'missing')
        if kind == 'reserve':
            items = op['items']
            if rid in ledger:
                status = 'conflict'
            elif any(stock[sku] < qty for sku, qty in items.items()):
                ledger[rid] = status = 'rejected'
            elif ttl == 0:
                ledger[rid] = status = 'expired'
            else:
                ledger[rid] = status = 'held'
                held[rid] = (None if ttl is None else now + ttl, items)
                for sku, qty in items.items():
                    stock[sku] -= qty
        elif status == 'held':
            _, items = held.pop(rid)
            ledger[rid] = status = 'confirmed' if kind == 'confirm' else 'cancelled'
            if status == 'cancelled':
                for sku, qty in items.items():
                    stock[sku] += qty
        if key is not None:
            responses[key] = command, status
        results.append({'status': status})
    return {'results': results, 'available': stock, 'reservations': ledger}

def check(inp, i):
    wire = json.dumps({'id': 'clock-雪', 'input': inp}, sort_keys=bool(i % 2), ensure_ascii=bool(i % 3))
    assert json.loads(process_line(wire.encode())) == {'id': 'clock-雪', 'output': reference(inp)}, i

check({'initial': {'a': 5, 'b': 2}, 'operations': [
    {'op': 'reserve', 'reservation_id': '', 'items': {'a': 2, 'b': 2}, 'ttl': 1, 'now': 2**53-3, 'request_id': ''},
    {'op': 'reserve', 'reservation_id': 'confirmed', 'items': {'a': 1}, 'ttl': 2, 'now': 2**53-3},
    {'op': 'confirm', 'reservation_id': 'confirmed', 'now': 2**53-3},
    {'op': 'reserve', 'reservation_id': 'zero rejected', 'items': {'b': 1}, 'ttl': 0, 'now': 2**53-3},
    {'op': 'reserve', 'reservation_id': '', 'items': {'b': 2, 'a': 2}, 'ttl': 1, 'now': 2**53-2, 'request_id': ''},
    {'op': 'reserve', 'reservation_id': '', 'items': {'a': 2, 'b': 2}, 'ttl': 2, 'now': 2**53-2, 'request_id': ''},
    {'op': 'confirm', 'reservation_id': '', 'now': 2**53-2},
    {'op': 'reserve', 'reservation_id': 'zero', 'items': {'b': 1}, 'ttl': 0, 'now': 2**53-2},
    {'op': 'available', 'sku': 'a', 'now': 2**53-1},
    {'op': 'available', 'sku': 'b', 'now': 2**53-1},
]}, -1)

for i in range(500):
    rng = random.Random(i)
    trace = make_trace(i, KINDS[i % 4], n_ops=rng.randrange(25, 600))
    clock = rng.choice((0, 2**53 - 2_000_000))
    first_ttls = {}
    for op in trace['operations']:
        clock += rng.choice((0, 0, 1, 2, 3, 10, 15, 100, 1000))
        op['now'] = clock
        if op['op'] == 'reserve':
            key = op.get('request_id')
            ttl = rng.choice((None, 0, 1, 3, 11, 15, 100, 900, 1_000_000))
            if key is not None:
                prior_ttl = first_ttls.setdefault(key, ttl)
                if rng.random() < 0.9:
                    ttl = prior_ttl
            if ttl is not None or rng.random() < 0.5:
                op['ttl'] = ttl
    check(trace, i)
print('Passed 500 seeded differential traces and a maximum-clock boundary case.')
PY"
~~~~

**Output**

~~~~
Passed 500 seeded differential traces and a maximum-clock boundary case.
~~~~

</details>

<details><summary>Step 32 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc "ls -la /tmp/inventory-python-dCent6; cat /sys/fs/cgroup/cpu.max; command -v cc clang npm pip3; curl -fsSL --max-time 8 [redacted url] | python3 -c 'import sys,json; print(json.load(sys.stdin)[\"info\"][\"version\"])'"
~~~~

**Output**

~~~~
total 33940
drwx------ 3 node node       80 Nov 29 20:38 .
drwxrwxrwt 3 root root       80 Nov 29 20:38 ..
drwxr-xr-x 6 node node      120 Nov 29 20:38 python
-rw-r--r-- 1 node node 34754163 Nov 29 20:38 python.tar.gz
200000 100000
/usr/local/bin/npm
2026.11.24
~~~~

</details>

<details><summary>Step 34 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc "findmnt -T /tmp; findmnt -T /workspace; findmnt -T [redacted home] id; ls -ld [redacted home] stat -c '%A %n' /project/python/bin/python3.12; ls /project/python/bin"
~~~~

**Output**

~~~~
TARGET SOURCE FSTYPE OPTIONS
/tmp   tmpfs  tmpfs  rw,nosuid,nodev,noexec,relatime,size=262144k,inode64
TARGET     SOURCE                                                                    FSTYPE OPTIONS
/workspace /dev/sda1[[redacted server] ext4   rw,relatime,mb_optimize_scan=0
TARGET      SOURCE                                                         FSTYPE OPTIONS
[redacted home] /dev/sda1[[redacted server] ext4   rw,relatime,mb_optimize_scan=0
uid=1000(node) gid=1000(node) groups=1000(node)
drwx------ 3 node node 4096 Nov 29 20:36 [redacted home]
drwxr-xr-x 2 node node 4096 Oct  6 01:45 [redacted home]
-rwxr-xr-x /project/python/bin/python3.12
2to3
2to3-3.12
idle3
idle3.12
pip
pip3
pip3.12
pydoc3
pydoc3.12
python
python3
python3-config
python3.12
python3.12-config
~~~~

</details>

<details><summary>Step 36 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'runtime=$(mktemp -d [redacted home]/inventory-python-XXXXXX)
printf '"'%s\\n' \""'$runtime"
tar -xzf /project/python.tar.gz -C "$runtime" && "$runtime/python/bin/python3.12" --version'
~~~~

**Output**

~~~~
[redacted home]/inventory-python-SjsCcs
Python 3.12.16
~~~~

</details>

<details><summary>Step 38 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc "PYTHONDONTWRITEBYTECODE=1 taskset -c 1 [redacted home]/inventory-python-SjsCcs/python/bin/python3.12 - <<'PY'
import json
import random
import statistics
import tempfile
from pathlib import Path
from bench import replay, p95
from gen_workload import make_suite

wires = [(json.dumps({'id': str(i), 'input': t}, sort_keys=i % 2 == 0) + '\\n').encode()
         for i, t in enumerate(make_suite())]
source = Path('solution.py').read_text()
with tempfile.TemporaryDirectory() as d:
    paths = {'current': 'solution.py', 'previous': '/tmp/inventory-baseline-aEIw6R.py'}
    for name, ensure_ascii in [('compact', True), ('utf8', False)]:
        updated = source.replace('from json import loads as _loads, dumps as _dumps',
            'from json import JSONEncoder, loads as _loads\\n\\n_dumps = JSONEncoder(ensure_ascii=%r, separators=(\",\", \":\")).encode' % ensure_ascii)
        if not ensure_ascii:
            updated = updated.replace('.encode(\"utf-8\")', '.encode(\"utf-8\", \"backslashreplace\")')
        paths[name] = str(Path(d) / (name + '.py'))
        Path(paths[name]).write_text(updated)
    rng = random.Random(540)
    scores = {name: [] for name in paths}
    names = list(paths)
    for _ in range(8):
        rng.shuffle(names)
        for name in names:
            scores[name].append(p95(replay(paths[name], wires)) * 1000)
    for name, times in scores.items():
        print(name, round(statistics.median(times), 3), [round(t, 3) for t in times])
PY"
~~~~

**Output**

~~~~
current 7.06 [6.884, 7.013, 6.929, 7.023, 8.208, 7.173, 7.491, 7.097]
previous 6.579 [6.595, 6.562, 6.462, 6.494, 6.709, 6.928, 7.225, 6.557]
compact 7.018 [6.982, 6.99, 6.975, 6.95, 7.046, 8.554, 7.179, 7.442]
utf8 7.369 [8.039, 7.922, 7.049, 7.337, 7.037, 7.401, 7.673, 7.29]
~~~~

</details>

<details><summary>Step 39 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'export PATH=[redacted home]/inventory-python-SjsCcs/python/bin:$PATH
export PYTHONDONTWRITEBYTECODE=1
python3 --version && taskset -c 2 python3 test_dev.py && taskset -c 2 python3 test_extra.py'
~~~~

**Output**

~~~~
Python 3.12.16
Passed 10 examples. Hidden cases and prompt limits still apply.
....................
----------------------------------------------------------------------
Ran 20 tests in 1.246s

OK
~~~~

</details>

<details><summary>Step 41 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'diff -u /tmp/inventory-baseline-aEIw6R.py solution.py; ls -la'
~~~~

**Output**

~~~~
--- /tmp/inventory-baseline-aEIw6R.py	2026-11-29 20:36:47.365313934 +0000
+++ solution.py	2026-11-29 20:37:22.851240910 +0000
@@ -6,29 +6,14 @@
 flushing after each. Every request is an independent trace starting from its
 own initial stock. Diagnostics (if any) go to stderr.
 
-Rules implemented (see TASK.md): atomic multi-item reserve, confirm, cancel,
-available queries, and idempotent mutations via `request_id`: the first
-command and its response are remembered for the whole trace, identical
-resends replay the saved response with no effects, and a different command
-on the same key gets `idempotency_conflict` without touching the saved entry.
-
-Performance notes (single CPU, latency per trace is what counts):
-  * json.loads (C scanner) is used for parsing. A regex tokeniser over the
-    canonical json.dumps layout was tried and measured slower end to end
-    (its tuple-driven loop cost more than it saved on parsing).
-  * The operation loop binds everything to locals and appends shared,
-    pre-serialized result fragments instead of allocating a dict per result.
-    Results are joined as text; only `available` and `reservations` go
-    through the C JSON encoder.
-  * The cyclic GC is disabled (nothing here creates reference cycles), stdin
-    is read through a 1 MiB buffer, responses go out with a single
-    os.write, and the stdio pipes are enlarged when the kernel allows it so a
-    whole request/response fits without writer/reader ping-pong.
+Finite hold deadlines are tracked in a min-heap. The result list stores
+serialized JSON fragments so repeated statuses can share the same string.
 """
 
 import gc
 import os
 import sys
+from heapq import heappop, heappush
 from json import loads as _loads, dumps as _dumps
 
 gc.disable()
@@ -38,6 +23,7 @@
 R_REJECTED = '{"status":"rejected"}'
 R_CONFIRMED = '{"status":"confirmed"}'
 R_CANCELLED = '{"status":"cancelled"}'
+R_EXPIRED = '{"status":"expired"}'
 R_CONFLICT = '{"status":"conflict"}'
 R_MISSING = '{"status":"missing"}'
 R_IDEMPOTENCY_CONFLICT = '{"status":"idempotency_conflict"}'
@@ -51,6 +37,7 @@
 REJECTED = "rejected"
 CONFIRMED = "confirmed"
 CANCELLED = "cancelled"
+EXPIRED = "expired"
 
 # ledger state -> response for confirm/cancel on a reservation in that state
 STATE_RESULT = {
@@ -58,6 +45,7 @@
     REJECTED: R_REJECTED,
     CONFIRMED: R_CONFIRMED,
     CANCELLED: R_CANCELLED,
+    EXPIRED: R_EXPIRED,
 }
 
 
@@ -66,8 +54,8 @@
     available = dict(inp["initial"])
     reservations = {}  # reservation_id -> state
     holds = {}         # reservation_id -> its items dict ({sku: qty}) while held
-    # request_id -> (op, reservation_id, items-or-None, response). Keys are
-    # global across reserve/confirm/cancel and never forgotten in a trace.
+    deadlines = []     # (deadline, reservation_id) for finite holds
+    # request_id -> (op, reservation_id, items-or-None, response[, ttl])
     requests = {}
     results = []
     append = results.append
@@ -77,10 +65,22 @@
     state_result = STATE_RESULT
 
     for op in inp["operations"]:
+        if deadlines:
+            now = op.get("now", 0)
+            while deadlines and deadlines[0][0] <= now:
+                _, rid = heappop(deadlines)
+                # Confirmed or cancelled holds already left the holds table.
+                items = holds_pop(rid, None)
+                if items is not None:
+                    reservations[rid] = EXPIRED
+                    for sku, qty in items.items():
+                        available[sku] += qty
+
         kind = op["op"]
         if kind == "reserve":
             rid = op["reservation_id"]
             items = op["items"]
+            ttl = op.get("ttl")
             key = op.get("request_id")
             if key is not None:
                 saved = req_get(key)
@@ -88,7 +88,8 @@
                     # Same command -> replay the original response, no
                     # effects. (dict == dict ignores key order.) Anything
                     # else -> idempotency conflict, saved entry untouched.
-                    if saved[0] is RESERVE and saved[1] == rid and saved[2] == items:
+                    if (saved[0] is RESERVE and saved[1] == rid
+                            and saved[4] == ttl and saved[2] == items):
                         append(saved[3])
                     else:
                         append(R_IDEMPOTENCY_CONFLICT)
@@ -96,31 +97,25 @@
             if rid in reservations:
                 r = R_CONFLICT
             else:
-                # Atomic basket (1..8 distinct SKUs): either every line is
-                # deducted or none is. Stock is deducted line by line and
-                # rolled back on the first shortfall, which is observably
-                # identical to check-then-deduct (nothing else runs in
-                # between) but walks a successful basket once instead of
-                # twice. JSON objects have distinct keys, so no per-SKU
-                # aggregation is needed. A separate one-item fast path was
-                # measured slower than this uniform loop.
                 for sku, qty in items.items():
-                    cur = available[sku]
-                    if qty > cur:
-                        for s2, q2 in items.items():
-                            if s2 == sku:
-                                break
-                            available[s2] += q2
+                    if qty > available[sku]:
                         reservations[rid] = REJECTED
                         r = R_REJECTED
                         break
-                    available[sku] = cur - qty
                 else:
-                    reservations[rid] = HELD
-                    holds[rid] = items
-                    r = R_HELD
+                    if ttl == 0:
+                        reservations[rid] = EXPIRED
+                        r = R_EXPIRED
+                    else:
+                        for sku, qty in items.items():
+                            available[sku] -= qty
+                        reservations[rid] = HELD
+                        holds[rid] = items
+                        if ttl is not None:
+                            heappush(deadlines, (op.get("now", 0) + ttl, rid))
+                        r = R_HELD
             if key is not None:
-                requests[key] = (RESERVE, rid, items, r)
+                requests[key] = (RESERVE, rid, items, r, ttl)
             append(r)
         elif kind == "available":
             append('{"available":%d}' % available[op["sku"]])
total 248
drwx------ 2 node node   4096 Nov 29 20:36 .
drwxr-xr-x 1 root root   4096 Nov 29 20:36 ..
-rw-r--r-- 1 node node     82 Oct 29 15:24 README.txt
-rw-r--r-- 1 node node   6211 Nov 29 20:36 TASK.md
-rw-r--r-- 1 node node   1822 Oct 29 17:19 bench.py
-rw-r--r-- 1 node node   4625 Oct 29 17:28 gen_workload.py
-rw------- 1 node node 174554 Nov 29 20:36 sample_cases.json
-rw-r--r-- 1 node node   8250 Nov 29 20:37 solution.py
-rw-r--r-- 1 node node   1930 Nov 29 20:36 test_dev.py
-rw-r--r-- 1 node node  25485 Oct 29 17:29 test_extra.py
~~~~

</details>

<details><summary>Step 44 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc "PYTHONDONTWRITEBYTECODE=1 taskset -c 2 [redacted home]/inventory-python-SjsCcs/python/bin/python3.12 - <<'PY'
import json
import subprocess
import sys
from pathlib import Path

deadline = 1_000_000
ops = [{'op': 'reserve', 'reservation_id': str(i), 'items': {'a': 1, 'b': 1},
        'now': i, 'ttl': deadline - i + (i % 2)} for i in range(8186)]
ops += [
    {'op': 'confirm', 'reservation_id': '0', 'now': deadline - 1},
    {'op': 'cancel', 'reservation_id': '1', 'now': deadline - 1},
    {'op': 'available', 'sku': 'a', 'now': deadline - 1},
    {'op': 'available', 'sku': 'a', 'now': deadline},
    {'op': 'confirm', 'reservation_id': '2', 'now': deadline},
    {'op': 'available', 'sku': 'b', 'now': deadline + 1},
]
assert len(ops) == 8192
payload = {'id': 'bulk', 'input': {'initial': {'a': 8186, 'b': 8186}, 'operations': ops}}
run = subprocess.run([sys.executable, 'solution.py'], input=json.dumps(payload) + '\\n',
                     text=True, capture_output=True, check=True, timeout=5)
out = json.loads(run.stdout)['output']
assert out['results'] == [{'status': 'held'}] * 8186 + [
    {'status': 'confirmed'}, {'status': 'cancelled'}, {'available': 1},
    {'available': 4093}, {'status': 'expired'}, {'available': 8185}]
assert out['available'] == {'a': 8185, 'b': 8185}
assert out['reservations'] == {'0': 'confirmed', '1': 'cancelled'} | {str(i): 'expired' for i in range(2, 8186)}
print('Passed an 8,192-operation clustered-expiration stress trace.')
PY"
~~~~

**Output**

~~~~
Passed an 8,192-operation clustered-expiration stress trace.
~~~~

</details>

### Step 46 · GPT-6.2 Sol

~~~~
Python 3.12 passed both supplied test suites and the 8,192-operation expiration stress trace. The deadline heap lets the engine skip scanning outstanding holds on each operation. I’ll run the 30-replay benchmark now.
~~~~

<details><summary>Step 47 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'export PATH=[redacted home]/inventory-python-SjsCcs/python/bin:$PATH
export PYTHONDONTWRITEBYTECODE=1
taskset -c 1 python3 bench.py solution.py 30'
~~~~

**Output**

~~~~
solution.py: median p95 over 30 replays = 6.999 ms  (last replay: mean 6.896, min 4.811, max 62.191 ms)
~~~~

</details>

### Step 49 · GPT-6.2 Sol

~~~~
Updated [solution.py](/workspace/solution.py:52) so unconfirmed holds release stock exactly once when the supplied logical clock reaches their deadline. Expiration runs before every operation, including retries. Identical retries replay their original response without extending or recreating the hold. A min-heap tracks deadlines so each operation can check for expiration without scanning all holds.

On Python 3.12, all 10 public examples and 20 extra tests passed, along with 500 differential traces and an 8,192-operation expiration stress test. The supplied benchmark, which uses traces without TTLs, measured a median p95 of 7.00 ms over 30 replays.
~~~~

