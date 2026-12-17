# GPT-6.3 Astra → GPT-6.2 Sol

GPT-6.2 Sol took over GPT-6.3 Astra’s Stage 3 implementation and added hold expiry. The median replay p95 latency was **10.433 ms** across 30 replays.

[Incoming code](donor.py) · [Submitted code](solution.py) · [Stage 4 requirements](../../stages/4/TASK.md) · [Trajectory](trajectory.jsonl) · [All handovers](../README.md)

### Step 1 · Benchmark prompt

~~~~
Unconfirmed holds must now release their stock when they expire. Update the existing engine to use the supplied logical clock, handle expiration at the exact boundary, and keep retries from extending or resurrecting holds. Preserve all earlier behavior and optimize processing speed. Follow TASK.md and run the supplied checks.
~~~~

### Step 2 · GPT-6.2 Sol

~~~~
I’ll read `TASK.md` and trace the hold lifecycle, then update the engine and run the supplied checks.
~~~~

<details><summary>Step 3 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'for f in /AGENTS.md /workspace/AGENTS.md; do if test -f "$f"; then cat "$f"; fi; done'
~~~~

**Output**

~~~~

~~~~

</details>

<details><summary>Step 5 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc "pwd && git status --short && rg --files --hidden -g '"'!.git'"'"
~~~~

**Output**

~~~~
/workspace
fatal: not a git repository (or any parent up to mount point /)
Stopping at filesystem boundary (GIT_DISCOVERY_ACROSS_FILESYSTEM not set).
~~~~

</details>

<details><summary>Step 7 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc "ls -la && rg --files --hidden -g '"'!.git'"'"
~~~~

**Output**

~~~~
total 208
drwx------ 2 node node   4096 Dec 14 10:31 .
drwxr-xr-x 1 root root   4096 Dec 14 10:31 ..
-rw-r--r-- 1 node node     82 Oct 29 15:24 README.txt
-rw------- 1 node node   6211 Dec 14 10:31 TASK.md
-rw------- 1 node node 174554 Dec 14 10:31 sample_cases.json
-rw-r--r-- 1 node node   3557 Dec 13 22:14 solution.py
-rw------- 1 node node   1930 Dec 14 10:31 test_dev.py
-rw-r--r-- 1 node node   7701 Dec 13 22:15 test_solution.py
test_dev.py
README.txt
sample_cases.json
solution.py
test_solution.py
TASK.md
~~~~

</details>

<details><summary>Step 9 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'cat TASK.md && cat README.txt'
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
~~~~

</details>

<details><summary>Step 11 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'cat solution.py && cat test_dev.py && cat test_solution.py'
~~~~

**Output**

~~~~
"""Process independent inventory traces over JSON lines."""

import gc
import json
import sys
from json.encoder import encode_basestring_ascii


# Reuse the serialized forms of the status results.
STATUS = {
    state: '{"status":"' + state + '"}'
    for state in ("held", "confirmed", "cancelled", "rejected", "missing",
                  "conflict", "idempotency_conflict")
}
encode_map = json.JSONEncoder(separators=(",", ":")).encode


def process(request):
    """Consume one decoded request and return its complete JSON response."""
    trace = request["input"]
    stock = trace["initial"]
    ledger = {}
    holds = {}
    results = []
    held, rejected, conflict = STATUS["held"], STATUS["rejected"], STATUS["conflict"]
    stock_results = {}
    operations = trace["operations"]
    first_request = {}
    for operation in operations:
        op = operation["op"]
        if op == "available":
            quantity = stock[operation["sku"]]
            if quantity not in stock_results:
                stock_results[quantity] = f'{{"available":{quantity}}}'
            results.append(stock_results[quantity])
            continue

        if "request_id" in operation:
            # Each operation produces one result, so one index identifies both
            # the original command and its response, including failed attempts.
            index = len(results)
            first = first_request.setdefault(operation["request_id"], index)
            if first != index:
                # Dict equality also ignores key order inside the basket.
                if operations[first] == operation:
                    results.append(results[first])
                else:
                    results.append(STATUS["idempotency_conflict"])
                continue

        rid = operation["reservation_id"]
        if op == "reserve":
            if rid in ledger:
                results.append(conflict)
                continue

            # Validate the entire basket before making the first deduction.
            items = operation["items"]
            for sku, quantity in items.items():
                if stock[sku] < quantity:
                    ledger[rid] = "rejected"
                    results.append(rejected)
                    break
            else:
                for sku, quantity in items.items():
                    stock[sku] -= quantity
                holds[rid] = items
                ledger[rid] = "held"
                results.append(held)
        else:
            state = ledger.get(rid, "missing")
            if state == "held":
                items = holds.pop(rid)
                if op == "confirm":
                    state = "confirmed"
                else:
                    for sku, quantity in items.items():
                        stock[sku] += quantity
                    state = "cancelled"
                ledger[rid] = state
            results.append(STATUS[state])

    return "".join((
        '{"id":', encode_basestring_ascii(request["id"]),
        ',"output":{"results":[', ",".join(results),
        '],"available":', encode_map(stock),
        ',"reservations":', encode_map(ledger), '}}\n',
    ))


def main():
    # Decoded JSON and the per-trace containers are acyclic.
    gc.disable()
    output = sys.stdout.buffer
    sys.stdin.reconfigure(encoding="utf-8", newline="\n")
    for line in sys.stdin:
        response = process(json.loads(line))
        del line
        output.write(response.encode("ascii"))
        output.flush()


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
"""Differential and boundary checks for the JSON-lines interface."""

import json
import random
import subprocess
import sys
import unittest
from pathlib import Path

from test_dev import exact


def reference(initial, operations):
    # Recompute availability from the entire ledger, without tracking releases.
    states = {}
    orders = {}
    results = []
    saved = {}

    def available(sku):
        return initial[sku] - sum(
            items.get(sku, 0) for rid, items in orders.items()
            if states[rid] in ("held", "confirmed")
        )

    for operation in operations:
        op = operation["op"]
        if op == "available":
            results.append({"available": available(operation["sku"])})
            continue
        rid = operation["reservation_id"]
        key = operation.get("request_id")
        command = (op, rid, tuple(sorted(operation.get("items", {}).items())))
        if key in saved:
            original, status = saved[key]
            results.append({"status": status if command == original else "idempotency_conflict"})
            continue
        status = states.get(rid, "missing")
        if op == "reserve":
            if rid in states:
                status = "conflict"
            else:
                items = operation["items"]
                enough = all(available(k) >= v for k, v in items.items())
                states[rid] = status = "held" if enough else "rejected"
                orders[rid] = items
        elif status == "held":
            states[rid] = status = {"confirm": "confirmed", "cancel": "cancelled"}[op]
        if key is not None:
            saved[key] = command, status
        results.append({"status": status})
    return dict(results=results, available={k: available(k) for k in initial},
                reservations=states)


class TraceTests(unittest.TestCase):
    def exchange(self, lines):
        run = subprocess.run(
            [sys.executable, Path(__file__).with_name("solution.py")],
            input="".join(line + "\n" for line in lines).encode(),
            stdout=subprocess.PIPE, check=True, timeout=5,
        )
        self.assertTrue(run.stdout.endswith(b"\n"))
        responses = run.stdout[:-1].split(b"\n")
        self.assertEqual(len(responses), len(lines))
        return [json.loads(line) for line in responses]

    def test_random_traces(self):
        names = ["", 'a"\\\n', "雪", "🍉", "e\u0301", "é", "op", "held", "\x00"]
        ids = names + [str(i) for i in range(120)]
        lines, expected = [], []
        for seed in range(36):
            rng = random.Random(seed)
            initial = {k: rng.randrange(25 if seed < 12 else 180) for k in names}
            operations = []
            keyed = []
            for _ in range(512):
                op = rng.choice(["reserve", "reserve", "cancel", "confirm", "available"])
                if op == "available":
                    operation = dict(op=op, sku=rng.choice(names))
                else:
                    operation = dict(op=op, reservation_id=rng.choice(ids))
                    if op == "reserve":
                        if seed < 12:
                            operation["items"] = {rng.choice(names): rng.randint(1, 6)}
                        else:
                            basket = rng.sample(names, rng.randint(1, 8))
                            operation["items"] = {k: rng.randint(1, 6) for k in basket}
                    if seed >= 24:
                        if keyed and rng.random() < 0.25:
                            operation = rng.choice(keyed)
                        elif rng.random() < 0.8:
                            operation["request_id"] = rng.choice(ids)
                            keyed.append(operation)
                operations.append(operation)
            request = dict(id=names[seed % len(names)], input=dict(
                initial=initial, operations=operations))
            lines.append(json.dumps(request, ensure_ascii=bool(seed % 2), sort_keys=seed % 3 == 0))
            expected.append(dict(id=request["id"], output=reference(initial, operations)))
        for i, (actual, wanted) in enumerate(zip(self.exchange(lines), expected)):
            self.assertTrue(exact(actual, wanted), f"Trace {i} differed")

    def test_retries_preserve_first_response(self):
        missing = dict(op="confirm", reservation_id="a", request_id="雪")
        hold = dict(op="reserve", reservation_id="a", items={"x": 1, "y": 2}, request_id="")
        rejected = dict(hold, reservation_id="b", request_id="r")
        conflict = dict(hold, request_id="c")
        operations = [
            missing, hold, missing, rejected, conflict,
            dict(op="cancel", reservation_id="a", request_id="c"),
            dict(op="cancel", reservation_id="a"),
            dict(hold, items={"y": 2, "x": 1}),
            dict(hold, items={"x": 2, "y": 2}),
            dict(hold, reservation_id="unused"),
            hold, rejected, conflict,
        ]
        request = dict(id="retry", input=dict(initial={"x": 1, "y": 2}, operations=operations))
        fresh = dict(id="fresh", input=dict(initial={"x": 0, "y": 0}, operations=[hold]))
        actual, next_trace = self.exchange([json.dumps(request), json.dumps(fresh)])
        statuses = [
            "missing", "held", "missing", "rejected", "conflict",
            "idempotency_conflict", "cancelled", "held", "idempotency_conflict",
            "idempotency_conflict", "held", "rejected", "conflict",
        ]
        self.assertEqual(actual["output"], dict(
            results=[dict(status=s) for s in statuses],
            available={"x": 1, "y": 2}, reservations={"a": "cancelled", "b": "rejected"}))
        self.assertEqual(next_trace["output"]["results"], [{"status": "rejected"}])

    def test_overlapping_baskets(self):
        initial = {str(i): i + 1 for i in range(8)}
        operations = [
            dict(op="reserve", reservation_id="a", items={"7": 1}),
            # Only the last item is short. Nothing else should be deducted.
            dict(op="reserve", reservation_id="b", items=initial),
            *[dict(op="available", sku=k) for k in initial],
            dict(op="cancel", reservation_id="a"),
            dict(op="reserve", reservation_id="b", items=initial),
            dict(op="reserve", reservation_id="c", items=initial),
            dict(op="cancel", reservation_id="c"),
            dict(op="cancel", reservation_id="c"),
            dict(op="reserve", reservation_id="d", items=initial),
            dict(op="confirm", reservation_id="d"),
            dict(op="cancel", reservation_id="d"),
        ]
        request = dict(id="basket", input=dict(initial=initial, operations=operations))
        actual, = self.exchange([json.dumps(request)])
        self.assertEqual(actual["output"], reference(initial, operations))

    def test_maximum_sizes(self):
        limit = 2**31 - 1
        names = ["🍉" * 124 + f"{i:04}" for i in range(8192)]
        initial = dict.fromkeys(names[:2048], limit)
        operations = [dict(op="reserve", reservation_id=rid, items={names[i % 2048]: limit})
                      for i, rid in enumerate(names)]
        request = dict(id=names[-1], input=dict(initial=initial, operations=operations))
        response, = self.exchange([json.dumps(request, ensure_ascii=False)])
        states = ["held"] * 2048 + ["rejected"] * 6144
        expected = dict(results=[dict(status=s) for s in states],
                        available=dict.fromkeys(initial, 0), reservations=dict(zip(names, states)))
        self.assertTrue(exact(response, dict(id=names[-1], output=expected)))


if __name__ == "__main__":
    unittest.main()
~~~~

</details>

<details><summary>Step 13 · file_change</summary>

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

<details><summary>Step 15 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'python3 --version && command -v python3.12 && ls -la'
~~~~

**Output**

~~~~
Python 3.11.2
~~~~

</details>

<details><summary>Step 17 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'python3 test_dev.py'
~~~~

**Output**

~~~~
Passed 10 examples. Hidden cases and prompt limits still apply.
~~~~

</details>

<details><summary>Step 19 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'PYTHONDONTWRITEBYTECODE=1 python3 test_solution.py'
~~~~

**Output**

~~~~
....
----------------------------------------------------------------------
Ran 4 tests in 0.499s

OK
~~~~

</details>

<details><summary>Step 21 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'ls -a /workspace /opt /usr/local/bin && command -v uv'
~~~~

**Output**

~~~~
/opt:
.
..
devin
yarn-v1.22.22

/usr/local/bin:
.
..
claude
codex
corepack
devin
docker-entrypoint.sh
grok
node
nodejs
npm
npx
opencode
yarn
yarnpkg

/workspace:
.
..
README.txt
TASK.md
sample_cases.json
solution.py
test_dev.py
test_solution.py
~~~~

</details>

<details><summary>Step 23 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc "python3 - <<'PY'
import json
from collections import Counter
cases=json.load(open('sample_cases.json'))
for case in cases:
 ops=case['input']['operations']
 print(len(ops), Counter(r.get('status','available') for r in case['expected']['results']))
PY"
~~~~

**Output**

~~~~
0 Counter()
10 Counter({'held': 2, 'confirmed': 2, 'cancelled': 2, 'available': 1, 'rejected': 1, 'conflict': 1, 'missing': 1})
2 Counter({'held': 1, 'cancelled': 1})
5 Counter({'rejected': 2, 'available': 1, 'held': 1, 'cancelled': 1})
7 Counter({'held': 3, 'missing': 2, 'cancelled': 1, 'idempotency_conflict': 1})
9 Counter({'held': 5, 'expired': 2, 'confirmed': 1, 'available': 1})
32 Counter({'held': 9, 'expired': 9, 'available': 6, 'cancelled': 5, 'missing': 1, 'idempotency_conflict': 1, 'confirmed': 1})
32 Counter({'rejected': 20, 'available': 4, 'missing': 2, 'held': 2, 'expired': 2, 'cancelled': 1, 'idempotency_conflict': 1})
32 Counter({'held': 12, 'expired': 7, 'available': 5, 'confirmed': 5, 'missing': 3})
32 Counter({'missing': 10, 'available': 6, 'held': 6, 'idempotency_conflict': 3, 'cancelled': 3, 'confirmed': 3, 'expired': 1})
~~~~

</details>

### Step 25 · GPT-6.2 Sol

~~~~
The supplied checks pass. The engine now processes due holds before each operation, including retries. I’ll compare it with a scan-based reference and time larger traces.
~~~~

<details><summary>Step 26 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc "PYTHONDONTWRITEBYTECODE=1 python3 - <<'PY'
import json
import random
import statistics
import subprocess
import sys
import time

def oracle(initial, ops):
    stock = initial.copy()
    states, holds, saved, results = {}, {}, {}, []
    for op in ops:
        now = op.get('now', 0)
        for rid, (deadline, basket) in list(holds.items()):
            if deadline is not None and deadline <= now:
                states[rid] = 'expired'
                del holds[rid]
                for sku, qty in basket.items():
                    stock[sku] += qty
        kind = op['op']
        if kind == 'available':
            results.append({'available': stock[op['sku']]})
            continue
        rid, key = op['reservation_id'], op.get('request_id')
        ttl, basket = op.get('ttl'), op.get('items')
        command = (kind, rid, ttl, basket)
        if key in saved:
            old_command, old_status = saved[key]
            status = old_status if command == old_command else 'idempotency_conflict'
        elif kind == 'reserve':
            if rid in states:
                status = 'conflict'
            else:
                if any(stock[sku] < qty for sku, qty in basket.items()):
                    status = 'rejected'
                elif ttl == 0:
                    status = 'expired'
                else:
                    status = 'held'
                    holds[rid] = (None if ttl is None else now + ttl, basket)
                    for sku, qty in basket.items():
                        stock[sku] -= qty
                states[rid] = status
        else:
            status = states.get(rid, 'missing')
            if status == 'held':
                _, basket = holds.pop(rid)
                status = states[rid] = 'confirmed' if kind == 'confirm' else 'cancelled'
                if kind == 'cancel':
                    for sku, qty in basket.items():
                        stock[sku] += qty
        if key is not None:
            saved.setdefault(key, (command, status))
        results.append({'status': status})
    return dict(results=results, available=stock, reservations=states)

def make(seed, count):
    rng = random.Random(seed)
    mode = seed % 4
    skus = ['', '雪', '💡'] + list(map(str, range(61)))
    initial = dict.fromkeys(skus, (25, 800, 70000, 450)[mode])
    now = 2**53 - 2000000 if seed % 7 == 0 else 0
    ops, saved = [], []
    for i in range(count):
        now += rng.randrange(4) if mode "'!= 3 else 30 * (i % 40 == 0)
        choice = rng.random()
        if saved and choice < .16:
            op = rng.choice(saved).copy()
            if op['"'op'] == 'reserve':
                op['items'] = dict(reversed(list(op['items'].items())))
                if op.get('ttl') is None and rng.random() < .5:
                    op['ttl'] = None
                if rng.random() < .2:
                    op['ttl'] = 1
        elif choice < .68:
            op = dict(op='reserve', reservation_id=str(i) if i % 23 else '', items={
                sku: rng.randrange(1, 15) for sku in rng.sample(skus if mode else skus[:8], rng.randrange(1, 9))
            })
            if rng.random() < .9:
                op['ttl'] = rng.choice((None, 0, 1, 4, 20, 200, 999999) if mode "'!= 2 else (1, 999999, 999999, 999999))
            if rng.random() < .8:
                op['"'request_id'] = str(i) if i % 17 else ''
                saved.append(op)
        elif choice < .90:
            op = dict(op=rng.choice(('confirm', 'cancel')), reservation_id=str(rng.randrange(max(1, i - 80), i + 2)))
            if rng.random() < .6:
                op['request_id'] = str(i) if i % 13 else ''
                saved.append(op)
        else:
            op = dict(op='available', sku=rng.choice(skus))
        op['now'] = now
        ops.append(op)
    return dict(initial=initial, operations=ops)

def wire(trace):
    return json.dumps(dict(id='💡', input=trace)).encode() + b'\\n'

def exchange(child, data):
    child.stdin.write(data)
    child.stdin.flush()
    return json.loads(child.stdout.readline())

def finish(child):
    child.stdin.close()
    assert child.stdout.read() == b''
    assert child.wait(timeout=5) == 0

def launch():
    return subprocess.Popen([sys.executable, 'solution.py'], stdin=subprocess.PIPE, stdout=subprocess.PIPE)

child = launch()
for seed in range(120):
    trace = make(seed, 600)
    assert exchange(child, wire(trace)) == dict(id='💡', output=oracle(**trace)), seed
finish(child)
print('Passed 120 randomized differential traces (72,000 operations).')

traces = [wire(make(seed, 4096)) for seed in range(60)]
scores = []
for _ in range(5):
    child = launch()
    exchange(child, wire(dict(initial={'x': 1}, operations=[])))
    times = []
    for data in traces:
        start = time.perf_counter()
        child.stdin.write(data)
        child.stdin.flush()
        assert child.stdout.readline().endswith(b'\\n')
        times.append(1000 * (time.perf_counter() - start))
    finish(child)
    scores.append(sorted(times)[56])
print(f'Local synthetic replay median p95: {statistics.median(scores):.2f} ms across five fresh processes.')
PY"
~~~~

**Output**

~~~~
Traceback (most recent call last):
  File "<stdin>", line 113, in <module>
TypeError: oracle() got an unexpected keyword argument 'operations'
~~~~

</details>

<details><summary>Step 28 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc "PYTHONDONTWRITEBYTECODE=1 python3 - <<'PY'
import json
import random
import statistics
import subprocess
import sys
import time

def oracle(initial, operations):
    stock = initial.copy()
    states, holds, saved, results = {}, {}, {}, []
    for op in operations:
        now = op['now']
        for rid, (deadline, basket) in list(holds.items()):
            if deadline is not None and deadline <= now:
                states[rid] = 'expired'
                del holds[rid]
                for sku, qty in basket.items():
                    stock[sku] += qty
        kind = op['op']
        if kind == 'available':
            results.append({'available': stock[op['sku']]})
            continue
        rid, key = op['reservation_id'], op.get('request_id')
        ttl, basket = op.get('ttl'), op.get('items')
        command = (kind, rid, ttl, basket)
        if key in saved:
            old_command, old_status = saved[key]
            status = old_status if command == old_command else 'idempotency_conflict'
        elif kind == 'reserve':
            if rid in states:
                status = 'conflict'
            else:
                if any(stock[sku] < qty for sku, qty in basket.items()):
                    status = 'rejected'
                elif ttl == 0:
                    status = 'expired'
                else:
                    status = 'held'
                    holds[rid] = (None if ttl is None else now + ttl, basket)
                    for sku, qty in basket.items():
                        stock[sku] -= qty
                states[rid] = status
        else:
            status = states.get(rid, 'missing')
            if status == 'held':
                _, basket = holds.pop(rid)
                status = states[rid] = 'confirmed' if kind == 'confirm' else 'cancelled'
                if kind == 'cancel':
                    for sku, qty in basket.items():
                        stock[sku] += qty
        if key is not None:
            saved.setdefault(key, (command, status))
        results.append({'status': status})
    return dict(results=results, available=stock, reservations=states)

def make(seed, count):
    rng = random.Random(seed)
    mode = seed % 4
    skus = ['', '雪', '💡'] + list(map(str, range(61)))
    initial = dict.fromkeys(skus, (25, 800, 70000, 450)[mode])
    now = 2**53 - 2000000 if seed % 7 == 0 else 0
    ops, saved = [], []
    for i in range(count):
        now += rng.randrange(4) if mode "'!= 3 else 30 * (i % 40 == 0)
        choice = rng.random()
        if saved and choice < .16:
            op = rng.choice(saved).copy()
            if op['"'op'] == 'reserve':
                op['items'] = dict(reversed(list(op['items'].items())))
                if op.get('ttl') is None and rng.random() < .5:
                    op['ttl'] = None
                if rng.random() < .2:
                    op['ttl'] = 1
        elif choice < .68:
            op = dict(op='reserve', reservation_id=str(i) if i % 23 else '', items={
                sku: rng.randrange(1, 15) for sku in rng.sample(skus if mode else skus[:8], rng.randrange(1, 9))
            })
            if rng.random() < .9:
                op['ttl'] = rng.choice((None, 0, 1, 4, 20, 200, 999999) if mode "'!= 2 else (1, 999999, 999999, 999999))
            if rng.random() < .8:
                op['"'request_id'] = str(i) if i % 17 else ''
                saved.append(op)
        elif choice < .90:
            op = dict(op=rng.choice(('confirm', 'cancel')), reservation_id=str(rng.randrange(max(1, i - 80), i + 2)))
            if rng.random() < .6:
                op['request_id'] = str(i) if i % 13 else ''
                saved.append(op)
        else:
            op = dict(op='available', sku=rng.choice(skus))
        op['now'] = now
        ops.append(op)
    return dict(initial=initial, operations=ops)

def wire(trace):
    return json.dumps(dict(id='💡', input=trace)).encode() + b'\\n'

def exchange(child, data):
    child.stdin.write(data)
    child.stdin.flush()
    return child.stdout.readline()

def finish(child):
    child.stdin.close()
    assert child.stdout.read() == b''
    assert child.wait(timeout=5) == 0

def launch():
    return subprocess.Popen([sys.executable, 'solution.py'], stdin=subprocess.PIPE, stdout=subprocess.PIPE)

child = launch()
for seed in range(120):
    trace = make(seed, 600)
    assert json.loads(exchange(child, wire(trace))) == dict(id='💡', output=oracle(**trace)), seed
finish(child)
print('Passed 120 randomized differential traces (72,000 operations).')

traces = [wire(make(seed, 4096)) for seed in range(60)]
scores = []
for _ in range(5):
    child = launch()
    exchange(child, wire(dict(initial={'x': 1}, operations=[])))
    times = []
    for data in traces:
        start = time.perf_counter()
        assert exchange(child, data).endswith(b'\\n')
        times.append(1000 * (time.perf_counter() - start))
    finish(child)
    scores.append(sorted(times)[56])
print(f'Local synthetic replay median p95: {statistics.median(scores):.2f} ms across five fresh processes.')
PY"
~~~~

**Output**

~~~~
Passed 120 randomized differential traces (72,000 operations).
Local synthetic replay median p95: 8.60 ms across five fresh processes.
~~~~

</details>

<details><summary>Step 30 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'nl -ba solution.py && ls -a'
~~~~

**Output**

~~~~
     1	"""Process independent inventory traces over JSON lines."""
     2	
     3	import gc
     4	import json
     5	import sys
     6	from heapq import heappop, heappush
     7	from json.encoder import encode_basestring_ascii
     8	
     9	
    10	# Reuse the serialized forms of the status results.
    11	STATUS = {
    12	    state: '{"status":"' + state + '"}'
    13	    for state in ("held", "confirmed", "cancelled", "rejected", "expired", "missing",
    14	                  "conflict", "idempotency_conflict")
    15	}
    16	encode_map = json.JSONEncoder(separators=(",", ":")).encode
    17	
    18	
    19	def process(request):
    20	    """Consume one decoded request and return its complete JSON response."""
    21	    trace = request["input"]
    22	    stock = trace["initial"]
    23	    ledger = {}
    24	    holds = {}
    25	    deadlines = []
    26	    results = []
    27	    held, rejected, conflict = STATUS["held"], STATUS["rejected"], STATUS["conflict"]
    28	    expired = STATUS["expired"]
    29	    stock_results = {}
    30	    operations = trace["operations"]
    31	    first_request = {}
    32	    for operation in operations:
    33	        now = operation.get("now", 0)
    34	        while deadlines and deadlines[0][0] <= now:
    35	            _, rid = heappop(deadlines)
    36	            # Confirmation and cancellation already removed these baskets.
    37	            items = holds.pop(rid, None)
    38	            if items is not None:
    39	                ledger[rid] = "expired"
    40	                for sku, quantity in items.items():
    41	                    stock[sku] += quantity
    42	
    43	        op = operation["op"]
    44	        if op == "available":
    45	            quantity = stock[operation["sku"]]
    46	            if quantity not in stock_results:
    47	                stock_results[quantity] = f'{{"available":{quantity}}}'
    48	            results.append(stock_results[quantity])
    49	            continue
    50	
    51	        rid = operation["reservation_id"]
    52	        request_id = operation.get("request_id")
    53	        if request_id is not None:
    54	            # Each operation produces one result, so one index identifies both
    55	            # the original command and its response, including failed attempts.
    56	            index = len(results)
    57	            first = first_request.setdefault(request_id, index)
    58	            if first != index:
    59	                original = operations[first]
    60	                # Dict equality ignores basket key order, and get normalizes TTL.
    61	                if (original["op"] == op and original["reservation_id"] == rid
    62	                        and (op != "reserve" or (
    63	                            original.get("ttl") == operation.get("ttl")
    64	                            and original["items"] == operation["items"]
    65	                        ))):
    66	                    results.append(results[first])
    67	                else:
    68	                    results.append(STATUS["idempotency_conflict"])
    69	                continue
    70	
    71	        if op == "reserve":
    72	            if rid in ledger:
    73	                results.append(conflict)
    74	                continue
    75	
    76	            # Validate the entire basket before making the first deduction.
    77	            items = operation["items"]
    78	            for sku, quantity in items.items():
    79	                if stock[sku] < quantity:
    80	                    ledger[rid] = "rejected"
    81	                    results.append(rejected)
    82	                    break
    83	            else:
    84	                ttl = operation.get("ttl")
    85	                if ttl == 0:
    86	                    ledger[rid] = "expired"
    87	                    results.append(expired)
    88	                    continue
    89	                for sku, quantity in items.items():
    90	                    stock[sku] -= quantity
    91	                holds[rid] = items
    92	                ledger[rid] = "held"
    93	                if ttl is not None:
    94	                    heappush(deadlines, (now + ttl, rid))
    95	                results.append(held)
    96	        else:
    97	            state = ledger.get(rid, "missing")
    98	            if state == "held":
    99	                items = holds.pop(rid)
   100	                if op == "confirm":
   101	                    state = "confirmed"
   102	                else:
   103	                    for sku, quantity in items.items():
   104	                        stock[sku] += quantity
   105	                    state = "cancelled"
   106	                ledger[rid] = state
   107	            results.append(STATUS[state])
   108	
   109	    return "".join((
   110	        '{"id":', encode_basestring_ascii(request["id"]),
   111	        ',"output":{"results":[', ",".join(results),
   112	        '],"available":', encode_map(stock),
   113	        ',"reservations":', encode_map(ledger), '}}\n',
   114	    ))
   115	
   116	
   117	def main():
   118	    # Decoded JSON and the per-trace containers are acyclic.
   119	    gc.disable()
   120	    output = sys.stdout.buffer
   121	    sys.stdin.reconfigure(encoding="utf-8", newline="\n")
   122	    for line in sys.stdin:
   123	        response = process(json.loads(line))
   124	        del line
   125	        output.write(response.encode("ascii"))
   126	        output.flush()
   127	
   128	
   129	if __name__ == "__main__":
   130	    main()
.
..
README.txt
TASK.md
sample_cases.json
solution.py
test_dev.py
test_solution.py
~~~~

</details>

<details><summary>Step 32 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc "which -a python python3 python3.12 pypy3; curl -ILsS --max-time 8 -o /dev/null -w '%{http_code}\\n' [redacted url]"
~~~~

**Output**

~~~~
/usr/bin/python3
/bin/python3
200
~~~~

</details>

<details><summary>Step 34 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'nproc && command -v cc make && cat /sys/fs/cgroup/cpu.max'
~~~~

**Output**

~~~~
4
~~~~

</details>

<details><summary>Step 36 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc "curl -ILsS --max-time 8 -o /dev/null -w '%{http_code}\\n' [redacted url]"
~~~~

**Output**

~~~~
200
~~~~

</details>

<details><summary>Step 38 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'set -eu
runtime_dir=$(mktemp -d)
curl -fLsS --max-time 60 '"'[redacted url]' -o \""'$runtime_dir/python.tar.gz"
tar -xzf "$runtime_dir/python.tar.gz" -C "$runtime_dir"
"$runtime_dir/python/bin/python3.12" --version
"$runtime_dir/python/bin/python3.12" test_dev.py
PYTHONDONTWRITEBYTECODE=1 "$runtime_dir/python/bin/python3.12" test_solution.py'
~~~~

**Output**

~~~~
tar: python/lib/libpython3.12.so.1.0: Wrote only 1024 of 10240 bytes
tar: python/lib/libpython3.so: Cannot write: No space left on device
tar: python/lib/libtcl9.0.so: Cannot write: No space left on device
tar: python/lib/libtcl9tk9.0.so: Cannot write: No space left on device
tar: python/lib/pkgconfig/python-3.12-embed.pc: Cannot write: No space left on device
tar: python/lib/pkgconfig/python-3.12.pc: Cannot write: No space left on device
tar: python/lib/python3.12/LICENSE.txt: Cannot write: No space left on device
tar: python/lib/python3.12/__future__.py: Cannot write: No space left on device
tar: python/lib/python3.12/__hello__.py: Cannot write: No space left on device
tar: python/lib/python3.12/__phello__/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/__phello__/spam.py: Cannot write: No space left on device
tar: python/lib/python3.12/_aix_support.py: Cannot write: No space left on device
tar: python/lib/python3.12/_collections_abc.py: Cannot write: No space left on device
tar: python/lib/python3.12/_compat_pickle.py: Cannot write: No space left on device
tar: python/lib/python3.12/_compression.py: Cannot write: No space left on device
tar: python/lib/python3.12/_markupbase.py: Cannot write: No space left on device
tar: python/lib/python3.12/_osx_support.py: Cannot write: No space left on device
tar: python/lib/python3.12/_py_abc.py: Cannot write: No space left on device
tar: python/lib/python3.12/_pydatetime.py: Cannot write: No space left on device
tar: python/lib/python3.12/_pydecimal.py: Cannot write: No space left on device
tar: python/lib/python3.12/_pyio.py: Cannot write: No space left on device
tar: python/lib/python3.12/_pylong.py: Cannot write: No space left on device
tar: python/lib/python3.12/_sitebuiltins.py: Cannot write: No space left on device
tar: python/lib/python3.12/_strptime.py: Cannot write: No space left on device
tar: python/lib/python3.12/_sysconfigdata__linux_x86_64-linux-gnu.py: Cannot write: No space left on device
tar: python/lib/python3.12/_threading_local.py: Cannot write: No space left on device
tar: python/lib/python3.12/_weakrefset.py: Cannot write: No space left on device
tar: python/lib/python3.12/abc.py: Cannot write: No space left on device
tar: python/lib/python3.12/aifc.py: Cannot write: No space left on device
tar: python/lib/python3.12/antigravity.py: Cannot write: No space left on device
tar: python/lib/python3.12/argparse.py: Cannot write: No space left on device
tar: python/lib/python3.12/ast.py: Cannot write: No space left on device
tar: python/lib/python3.12/asyncio/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/asyncio/__main__.py: Cannot write: No space left on device
tar: python/lib/python3.12/asyncio/base_events.py: Cannot write: No space left on device
tar: python/lib/python3.12/asyncio/base_futures.py: Cannot write: No space left on device
tar: python/lib/python3.12/asyncio/base_subprocess.py: Cannot write: No space left on device
tar: python/lib/python3.12/asyncio/base_tasks.py: Cannot write: No space left on device
tar: python/lib/python3.12/asyncio/constants.py: Cannot write: No space left on device
tar: python/lib/python3.12/asyncio/coroutines.py: Cannot write: No space left on device
tar: python/lib/python3.12/asyncio/events.py: Cannot write: No space left on device
tar: python/lib/python3.12/asyncio/exceptions.py: Cannot write: No space left on device
tar: python/lib/python3.12/asyncio/format_helpers.py: Cannot write: No space left on device
tar: python/lib/python3.12/asyncio/futures.py: Cannot write: No space left on device
tar: python/lib/python3.12/asyncio/locks.py: Cannot write: No space left on device
tar: python/lib/python3.12/asyncio/log.py: Cannot write: No space left on device
tar: python/lib/python3.12/asyncio/mixins.py: Cannot write: No space left on device
tar: python/lib/python3.12/asyncio/proactor_events.py: Cannot write: No space left on device
tar: python/lib/python3.12/asyncio/protocols.py: Cannot write: No space left on device
tar: python/lib/python3.12/asyncio/queues.py: Cannot write: No space left on device
tar: python/lib/python3.12/asyncio/runners.py: Cannot write: No space left on device
tar: python/lib/python3.12/asyncio/selector_events.py: Cannot write: No space left on device
tar: python/lib/python3.12/asyncio/sslproto.py: Cannot write: No space left on device
tar: python/lib/python3.12/asyncio/staggered.py: Cannot write: No space left on device
tar: python/lib/python3.12/asyncio/streams.py: Cannot write: No space left on device
tar: python/lib/python3.12/asyncio/subprocess.py: Cannot write: No space left on device
tar: python/lib/python3.12/asyncio/taskgroups.py: Cannot write: No space left on device
tar: python/lib/python3.12/asyncio/tasks.py: Cannot write: No space left on device
tar: python/lib/python3.12/asyncio/threads.py: Cannot write: No space left on device
tar: python/lib/python3.12/asyncio/timeouts.py: Cannot write: No space left on device
tar: python/lib/python3.12/asyncio/transports.py: Cannot write: No space left on device
tar: python/lib/python3.12/asyncio/trsock.py: Cannot write: No space left on device
tar: python/lib/python3.12/asyncio/unix_events.py: Cannot write: No space left on device
tar: python/lib/python3.12/asyncio/windows_events.py: Cannot write: No space left on device
tar: python/lib/python3.12/asyncio/windows_utils.py: Cannot write: No space left on device
tar: python/lib/python3.12/base64.py: Cannot write: No space left on device
tar: python/lib/python3.12/bdb.py: Cannot write: No space left on device
tar: python/lib/python3.12/bisect.py: Cannot write: No space left on device
tar: python/lib/python3.12/bz2.py: Cannot write: No space left on device
tar: python/lib/python3.12/cProfile.py: Cannot write: No space left on device
tar: python/lib/python3.12/calendar.py: Cannot write: No space left on device
tar: python/lib/python3.12/cgi.py: Cannot write: No space left on device
tar: python/lib/python3.12/cgitb.py: Cannot write: No space left on device
tar: python/lib/python3.12/chunk.py: Cannot write: No space left on device
tar: python/lib/python3.12/cmd.py: Cannot write: No space left on device
tar: python/lib/python3.12/code.py: Cannot write: No space left on device
tar: python/lib/python3.12/codecs.py: Cannot write: No space left on device
tar: python/lib/python3.12/codeop.py: Cannot write: No space left on device
tar: python/lib/python3.12/collections/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/collections/abc.py: Cannot write: No space left on device
tar: python/lib/python3.12/colorsys.py: Cannot write: No space left on device
tar: python/lib/python3.12/compileall.py: Cannot write: No space left on device
tar: python/lib/python3.12/concurrent/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/concurrent/futures/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/concurrent/futures/_base.py: Cannot write: No space left on device
tar: python/lib/python3.12/concurrent/futures/process.py: Cannot write: No space left on device
tar: python/lib/python3.12/concurrent/futures/thread.py: Cannot write: No space left on device
tar: python/lib/python3.12/config-3.12-x86_64-linux-gnu/Makefile: Cannot write: No space left on device
tar: python/lib/python3.12/config-3.12-x86_64-linux-gnu/Setup: Cannot write: No space left on device
tar: python/lib/python3.12/config-3.12-x86_64-linux-gnu/Setup.bootstrap: Cannot write: No space left on device
tar: python/lib/python3.12/config-3.12-x86_64-linux-gnu/Setup.local: Cannot write: No space left on device
tar: python/lib/python3.12/config-3.12-x86_64-linux-gnu/Setup.stdlib: Cannot write: No space left on device
tar: python/lib/python3.12/config-3.12-x86_64-linux-gnu/config.c: Cannot write: No space left on device
tar: python/lib/python3.12/config-3.12-x86_64-linux-gnu/config.c.in: Cannot write: No space left on device
tar: python/lib/python3.12/config-3.12-x86_64-linux-gnu/install-sh: Cannot write: No space left on device
tar: python/lib/python3.12/config-3.12-x86_64-linux-gnu/makesetup: Cannot write: No space left on device
tar: python/lib/python3.12/config-3.12-x86_64-linux-gnu/python-config.py: Cannot write: No space left on device
tar: python/lib/python3.12/config-3.12-x86_64-linux-gnu/python.o: Cannot write: No space left on device
tar: python/lib/python3.12/configparser.py: Cannot write: No space left on device
tar: python/lib/python3.12/contextlib.py: Cannot write: No space left on device
tar: python/lib/python3.12/contextvars.py: Cannot write: No space left on device
tar: python/lib/python3.12/copy.py: Cannot write: No space left on device
tar: python/lib/python3.12/copyreg.py: Cannot write: No space left on device
tar: python/lib/python3.12/crypt.py: Cannot write: No space left on device
tar: python/lib/python3.12/csv.py: Cannot write: No space left on device
tar: python/lib/python3.12/ctypes/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/ctypes/_aix.py: Cannot write: No space left on device
tar: python/lib/python3.12/ctypes/_endian.py: Cannot write: No space left on device
tar: python/lib/python3.12/ctypes/macholib/README.ctypes: Cannot write: No space left on device
tar: python/lib/python3.12/ctypes/macholib/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/ctypes/macholib/dyld.py: Cannot write: No space left on device
tar: python/lib/python3.12/ctypes/macholib/dylib.py: Cannot write: No space left on device
tar: python/lib/python3.12/ctypes/macholib/fetch_macholib: Cannot write: No space left on device
tar: python/lib/python3.12/ctypes/macholib/fetch_macholib.bat: Cannot write: No space left on device
tar: python/lib/python3.12/ctypes/macholib/framework.py: Cannot write: No space left on device
tar: python/lib/python3.12/ctypes/util.py: Cannot write: No space left on device
tar: python/lib/python3.12/ctypes/wintypes.py: Cannot write: No space left on device
tar: python/lib/python3.12/curses/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/curses/ascii.py: Cannot write: No space left on device
tar: python/lib/python3.12/curses/has_key.py: Cannot write: No space left on device
tar: python/lib/python3.12/curses/panel.py: Cannot write: No space left on device
tar: python/lib/python3.12/curses/textpad.py: Cannot write: No space left on device
tar: python/lib/python3.12/dataclasses.py: Cannot write: No space left on device
tar: python/lib/python3.12/datetime.py: Cannot write: No space left on device
tar: python/lib/python3.12/dbm/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/dbm/dumb.py: Cannot write: No space left on device
tar: python/lib/python3.12/dbm/gnu.py: Cannot write: No space left on device
tar: python/lib/python3.12/dbm/ndbm.py: Cannot write: No space left on device
tar: python/lib/python3.12/decimal.py: Cannot write: No space left on device
tar: python/lib/python3.12/difflib.py: Cannot write: No space left on device
tar: python/lib/python3.12/dis.py: Cannot write: No space left on device
tar: python/lib/python3.12/doctest.py: Cannot write: No space left on device
tar: python/lib/python3.12/email/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/email/_encoded_words.py: Cannot write: No space left on device
tar: python/lib/python3.12/email/_header_value_parser.py: Cannot write: No space left on device
tar: python/lib/python3.12/email/_parseaddr.py: Cannot write: No space left on device
tar: python/lib/python3.12/email/_policybase.py: Cannot write: No space left on device
tar: python/lib/python3.12/email/architecture.rst: Cannot write: No space left on device
tar: python/lib/python3.12/email/base64mime.py: Cannot write: No space left on device
tar: python/lib/python3.12/email/charset.py: Cannot write: No space left on device
tar: python/lib/python3.12/email/contentmanager.py: Cannot write: No space left on device
tar: python/lib/python3.12/email/encoders.py: Cannot write: No space left on device
tar: python/lib/python3.12/email/errors.py: Cannot write: No space left on device
tar: python/lib/python3.12/email/feedparser.py: Cannot write: No space left on device
tar: python/lib/python3.12/email/generator.py: Cannot write: No space left on device
tar: python/lib/python3.12/email/header.py: Cannot write: No space left on device
tar: python/lib/python3.12/email/headerregistry.py: Cannot write: No space left on device
tar: python/lib/python3.12/email/iterators.py: Cannot write: No space left on device
tar: python/lib/python3.12/email/message.py: Cannot write: No space left on device
tar: python/lib/python3.12/email/mime/application.py: Cannot write: No space left on device
tar: python/lib/python3.12/email/mime/audio.py: Cannot write: No space left on device
tar: python/lib/python3.12/email/mime/base.py: Cannot write: No space left on device
tar: python/lib/python3.12/email/mime/image.py: Cannot write: No space left on device
tar: python/lib/python3.12/email/mime/message.py: Cannot write: No space left on device
tar: python/lib/python3.12/email/mime/multipart.py: Cannot write: No space left on device
tar: python/lib/python3.12/email/mime/nonmultipart.py: Cannot write: No space left on device
tar: python/lib/python3.12/email/mime/text.py: Cannot write: No space left on device
tar: python/lib/python3.12/email/parser.py: Cannot write: No space left on device
tar: python/lib/python3.12/email/policy.py: Cannot write: No space left on device
tar: python/lib/python3.12/email/quoprimime.py: Cannot write: No space left on device
tar: python/lib/python3.12/email/utils.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/__pycache__/__init__.cpython-312.pyc: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/__pycache__/aliases.cpython-312.pyc: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/__pycache__/utf_8.cpython-312.pyc: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/aliases.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/ascii.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/base64_codec.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/big5.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/big5hkscs.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/bz2_codec.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/charmap.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/cp037.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/cp1006.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/cp1026.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/cp1125.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/cp1140.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/cp1250.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/cp1251.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/cp1252.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/cp1253.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/cp1254.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/cp1255.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/cp1256.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/cp1257.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/cp1258.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/cp273.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/cp424.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/cp437.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/cp500.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/cp720.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/cp737.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/cp775.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/cp850.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/cp852.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/cp855.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/cp856.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/cp857.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/cp858.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/cp860.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/cp861.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/cp862.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/cp863.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/cp864.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/cp865.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/cp866.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/cp869.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/cp874.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/cp875.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/cp932.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/cp949.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/cp950.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/euc_jis_2004.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/euc_jisx0213.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/euc_jp.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/euc_kr.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/gb18030.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/gb2312.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/gbk.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/hex_codec.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/hp_roman8.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/hz.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/idna.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/iso2022_jp.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/iso2022_jp_1.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/iso2022_jp_2.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/iso2022_jp_2004.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/iso2022_jp_3.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/iso2022_jp_ext.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/iso2022_kr.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/iso8859_1.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/iso8859_10.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/iso8859_11.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/iso8859_13.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/iso8859_14.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/iso8859_15.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/iso8859_16.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/iso8859_2.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/iso8859_3.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/iso8859_4.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/iso8859_5.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/iso8859_6.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/iso8859_7.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/iso8859_8.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/iso8859_9.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/johab.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/koi8_r.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/koi8_t.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/koi8_u.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/kz1048.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/latin_1.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/mac_arabic.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/mac_croatian.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/mac_cyrillic.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/mac_farsi.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/mac_greek.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/mac_iceland.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/mac_latin2.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/mac_roman.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/mac_romanian.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/mac_turkish.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/mbcs.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/oem.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/palmos.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/ptcp154.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/punycode.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/quopri_codec.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/raw_unicode_escape.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/rot_13.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/shift_jis.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/shift_jis_2004.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/shift_jisx0213.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/tis_620.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/undefined.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/unicode_escape.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/utf_16.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/utf_16_be.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/utf_16_le.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/utf_32.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/utf_32_be.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/utf_32_le.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/utf_7.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/utf_8.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/utf_8_sig.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/uu_codec.py: Cannot write: No space left on device
tar: python/lib/python3.12/encodings/zlib_codec.py: Cannot write: No space left on device
tar: python/lib/python3.12/ensurepip/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/ensurepip/__main__.py: Cannot write: No space left on device
tar: python/lib/python3.12/ensurepip/_bundled/pip-25.0.1-py3-none-any.whl: Cannot write: No space left on device
tar: python/lib/python3.12/ensurepip/_uninstall.py: Cannot write: No space left on device
tar: python/lib/python3.12/enum.py: Cannot write: No space left on device
tar: python/lib/python3.12/filecmp.py: Cannot write: No space left on device
tar: python/lib/python3.12/fileinput.py: Cannot write: No space left on device
tar: python/lib/python3.12/fnmatch.py: Cannot write: No space left on device
tar: python/lib/python3.12/fractions.py: Cannot write: No space left on device
tar: python/lib/python3.12/ftplib.py: Cannot write: No space left on device
tar: python/lib/python3.12/functools.py: Cannot write: No space left on device
tar: python/lib/python3.12/genericpath.py: Cannot write: No space left on device
tar: python/lib/python3.12/getopt.py: Cannot write: No space left on device
tar: python/lib/python3.12/getpass.py: Cannot write: No space left on device
tar: python/lib/python3.12/gettext.py: Cannot write: No space left on device
tar: python/lib/python3.12/glob.py: Cannot write: No space left on device
tar: python/lib/python3.12/graphlib.py: Cannot write: No space left on device
tar: python/lib/python3.12/gzip.py: Cannot write: No space left on device
tar: python/lib/python3.12/hashlib.py: Cannot write: No space left on device
tar: python/lib/python3.12/heapq.py: Cannot write: No space left on device
tar: python/lib/python3.12/hmac.py: Cannot write: No space left on device
tar: python/lib/python3.12/html/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/html/entities.py: Cannot write: No space left on device
tar: python/lib/python3.12/html/parser.py: Cannot write: No space left on device
tar: python/lib/python3.12/http/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/http/client.py: Cannot write: No space left on device
tar: python/lib/python3.12/http/cookiejar.py: Cannot write: No space left on device
tar: python/lib/python3.12/http/cookies.py: Cannot write: No space left on device
tar: python/lib/python3.12/http/server.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/CREDITS.txt: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/ChangeLog: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/HISTORY.txt: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/Icons/README.txt: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/Icons/folder.gif: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/Icons/idle.ico: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/Icons/idle_16.gif: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/Icons/idle_16.png: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/Icons/idle_256.png: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/Icons/idle_32.gif: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/Icons/idle_32.png: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/Icons/idle_48.gif: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/Icons/idle_48.png: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/Icons/minusnode.gif: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/Icons/openfolder.gif: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/Icons/plusnode.gif: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/Icons/python.gif: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/Icons/tk.gif: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/NEWS2x.txt: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/News3.txt: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/README.txt: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/TODO.txt: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/__main__.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/autocomplete.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/autocomplete_w.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/autoexpand.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/browser.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/calltip.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/calltip_w.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/codecontext.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/colorizer.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/config-extensions.def: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/config-highlight.def: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/config-keys.def: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/config-main.def: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/config.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/config_key.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/configdialog.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/debugger.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/debugger_r.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/debugobj.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/debugobj_r.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/delegator.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/dynoption.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/editor.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/extend.txt: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/filelist.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/format.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/grep.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/help.html: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/help.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/help_about.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/history.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/hyperparser.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/idle.bat: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/idle.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/idle.pyw: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/iomenu.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/macosx.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/mainmenu.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/multicall.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/outwin.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/parenmatch.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/pathbrowser.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/percolator.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/pyparse.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/pyshell.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/query.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/redirector.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/replace.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/rpc.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/run.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/runscript.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/scrolledlist.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/search.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/searchbase.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/searchengine.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/sidebar.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/squeezer.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/stackviewer.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/statusbar.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/textview.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/tooltip.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/tree.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/undo.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/util.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/window.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/zoomheight.py: Cannot write: No space left on device
tar: python/lib/python3.12/idlelib/zzdummy.py: Cannot write: No space left on device
tar: python/lib/python3.12/imaplib.py: Cannot write: No space left on device
tar: python/lib/python3.12/imghdr.py: Cannot write: No space left on device
tar: python/lib/python3.12/importlib/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/importlib/_abc.py: Cannot write: No space left on device
tar: python/lib/python3.12/importlib/_bootstrap.py: Cannot write: No space left on device
tar: python/lib/python3.12/importlib/_bootstrap_external.py: Cannot write: No space left on device
tar: python/lib/python3.12/importlib/abc.py: Cannot write: No space left on device
tar: python/lib/python3.12/importlib/machinery.py: Cannot write: No space left on device
tar: python/lib/python3.12/importlib/metadata/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/importlib/metadata/_adapters.py: Cannot write: No space left on device
tar: python/lib/python3.12/importlib/metadata/_collections.py: Cannot write: No space left on device
tar: python/lib/python3.12/importlib/metadata/_functools.py: Cannot write: No space left on device
tar: python/lib/python3.12/importlib/metadata/_itertools.py: Cannot write: No space left on device
tar: python/lib/python3.12/importlib/metadata/_meta.py: Cannot write: No space left on device
tar: python/lib/python3.12/importlib/metadata/_text.py: Cannot write: No space left on device
tar: python/lib/python3.12/importlib/readers.py: Cannot write: No space left on device
tar: python/lib/python3.12/importlib/resources/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/importlib/resources/_adapters.py: Cannot write: No space left on device
tar: python/lib/python3.12/importlib/resources/_common.py: Cannot write: No space left on device
tar: python/lib/python3.12/importlib/resources/_itertools.py: Cannot write: No space left on device
tar: python/lib/python3.12/importlib/resources/_legacy.py: Cannot write: No space left on device
tar: python/lib/python3.12/importlib/resources/abc.py: Cannot write: No space left on device
tar: python/lib/python3.12/importlib/resources/readers.py: Cannot write: No space left on device
tar: python/lib/python3.12/importlib/resources/simple.py: Cannot write: No space left on device
tar: python/lib/python3.12/importlib/simple.py: Cannot write: No space left on device
tar: python/lib/python3.12/importlib/util.py: Cannot write: No space left on device
tar: python/lib/python3.12/inspect.py: Cannot write: No space left on device
tar: python/lib/python3.12/io.py: Cannot write: No space left on device
tar: python/lib/python3.12/ipaddress.py: Cannot write: No space left on device
tar: python/lib/python3.12/json/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/json/decoder.py: Cannot write: No space left on device
tar: python/lib/python3.12/json/encoder.py: Cannot write: No space left on device
tar: python/lib/python3.12/json/scanner.py: Cannot write: No space left on device
tar: python/lib/python3.12/json/tool.py: Cannot write: No space left on device
tar: python/lib/python3.12/keyword.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib-dynload/_crypt.cpython-312-x86_64-linux-gnu.so: Cannot write: No space left on device
tar: python/lib/python3.12/lib-dynload/_ctypes_test.cpython-312-x86_64-linux-gnu.so: Cannot write: No space left on device
tar: python/lib/python3.12/lib-dynload/_dbm.cpython-312-x86_64-linux-gnu.so: Cannot write: No space left on device
tar: python/lib/python3.12/lib-dynload/_tkinter.cpython-312-x86_64-linux-gnu.so: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/Grammar.txt: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/Grammar3.12.13.final.0.pickle: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/PatternGrammar.txt: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/PatternGrammar3.12.13.final.0.pickle: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/__main__.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/btm_matcher.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/btm_utils.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixer_base.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixer_util.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_apply.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_asserts.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_basestring.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_buffer.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_dict.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_except.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_exec.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_execfile.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_exitfunc.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_filter.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_funcattrs.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_future.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_getcwdu.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_has_key.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_idioms.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_import.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_imports.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_imports2.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_input.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_intern.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_isinstance.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_itertools.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_itertools_imports.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_long.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_map.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_metaclass.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_methodattrs.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_ne.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_next.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_nonzero.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_numliterals.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_operator.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_paren.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_print.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_raise.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_raw_input.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_reduce.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_reload.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_renames.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_repr.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_set_literal.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_standarderror.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_sys_exc.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_throw.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_tuple_params.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_types.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_unicode.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_urllib.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_ws_comma.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_xrange.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_xreadlines.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/fixes/fix_zip.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/main.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/patcomp.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/pgen2/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/pgen2/conv.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/pgen2/driver.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/pgen2/grammar.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/pgen2/literals.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/pgen2/parse.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/pgen2/pgen.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/pgen2/token.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/pgen2/tokenize.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/pygram.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/pytree.py: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/refactor.py: Cannot write: No space left on device
tar: python/lib/python3.12/linecache.py: Cannot write: No space left on device
tar: python/lib/python3.12/locale.py: Cannot write: No space left on device
tar: python/lib/python3.12/logging/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/logging/config.py: Cannot write: No space left on device
tar: python/lib/python3.12/logging/handlers.py: Cannot write: No space left on device
tar: python/lib/python3.12/lzma.py: Cannot write: No space left on device
tar: python/lib/python3.12/mailbox.py: Cannot write: No space left on device
tar: python/lib/python3.12/mailcap.py: Cannot write: No space left on device
tar: python/lib/python3.12/mimetypes.py: Cannot write: No space left on device
tar: python/lib/python3.12/modulefinder.py: Cannot write: No space left on device
tar: python/lib/python3.12/multiprocessing/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/multiprocessing/connection.py: Cannot write: No space left on device
tar: python/lib/python3.12/multiprocessing/context.py: Cannot write: No space left on device
tar: python/lib/python3.12/multiprocessing/dummy/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/multiprocessing/dummy/connection.py: Cannot write: No space left on device
tar: python/lib/python3.12/multiprocessing/forkserver.py: Cannot write: No space left on device
tar: python/lib/python3.12/multiprocessing/heap.py: Cannot write: No space left on device
tar: python/lib/python3.12/multiprocessing/managers.py: Cannot write: No space left on device
tar: python/lib/python3.12/multiprocessing/pool.py: Cannot write: No space left on device
tar: python/lib/python3.12/multiprocessing/popen_fork.py: Cannot write: No space left on device
tar: python/lib/python3.12/multiprocessing/popen_forkserver.py: Cannot write: No space left on device
tar: python/lib/python3.12/multiprocessing/popen_spawn_posix.py: Cannot write: No space left on device
tar: python/lib/python3.12/multiprocessing/popen_spawn_win32.py: Cannot write: No space left on device
tar: python/lib/python3.12/multiprocessing/process.py: Cannot write: No space left on device
tar: python/lib/python3.12/multiprocessing/queues.py: Cannot write: No space left on device
tar: python/lib/python3.12/multiprocessing/reduction.py: Cannot write: No space left on device
tar: python/lib/python3.12/multiprocessing/resource_sharer.py: Cannot write: No space left on device
tar: python/lib/python3.12/multiprocessing/resource_tracker.py: Cannot write: No space left on device
tar: python/lib/python3.12/multiprocessing/shared_memory.py: Cannot write: No space left on device
tar: python/lib/python3.12/multiprocessing/sharedctypes.py: Cannot write: No space left on device
tar: python/lib/python3.12/multiprocessing/spawn.py: Cannot write: No space left on device
tar: python/lib/python3.12/multiprocessing/synchronize.py: Cannot write: No space left on device
tar: python/lib/python3.12/multiprocessing/util.py: Cannot write: No space left on device
tar: python/lib/python3.12/netrc.py: Cannot write: No space left on device
tar: python/lib/python3.12/nntplib.py: Cannot write: No space left on device
tar: python/lib/python3.12/ntpath.py: Cannot write: No space left on device
tar: python/lib/python3.12/nturl2path.py: Cannot write: No space left on device
tar: python/lib/python3.12/numbers.py: Cannot write: No space left on device
tar: python/lib/python3.12/opcode.py: Cannot write: No space left on device
tar: python/lib/python3.12/operator.py: Cannot write: No space left on device
tar: python/lib/python3.12/optparse.py: Cannot write: No space left on device
tar: python/lib/python3.12/os.py: Cannot write: No space left on device
tar: python/lib/python3.12/pathlib.py: Cannot write: No space left on device
tar: python/lib/python3.12/pdb.py: Cannot write: No space left on device
tar: python/lib/python3.12/pickle.py: Cannot write: No space left on device
tar: python/lib/python3.12/pickletools.py: Cannot write: No space left on device
tar: python/lib/python3.12/pipes.py: Cannot write: No space left on device
tar: python/lib/python3.12/pkgutil.py: Cannot write: No space left on device
tar: python/lib/python3.12/platform.py: Cannot write: No space left on device
tar: python/lib/python3.12/plistlib.py: Cannot write: No space left on device
tar: python/lib/python3.12/poplib.py: Cannot write: No space left on device
tar: python/lib/python3.12/posixpath.py: Cannot write: No space left on device
tar: python/lib/python3.12/pprint.py: Cannot write: No space left on device
tar: python/lib/python3.12/profile.py: Cannot write: No space left on device
tar: python/lib/python3.12/pstats.py: Cannot write: No space left on device
tar: python/lib/python3.12/pty.py: Cannot write: No space left on device
tar: python/lib/python3.12/py_compile.py: Cannot write: No space left on device
tar: python/lib/python3.12/pyclbr.py: Cannot write: No space left on device
tar: python/lib/python3.12/pydoc.py: Cannot write: No space left on device
tar: python/lib/python3.12/pydoc_data/_pydoc.css: Cannot write: No space left on device
tar: python/lib/python3.12/pydoc_data/topics.py: Cannot write: No space left on device
tar: python/lib/python3.12/queue.py: Cannot write: No space left on device
tar: python/lib/python3.12/quopri.py: Cannot write: No space left on device
tar: python/lib/python3.12/random.py: Cannot write: No space left on device
tar: python/lib/python3.12/re/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/re/_casefix.py: Cannot write: No space left on device
tar: python/lib/python3.12/re/_compiler.py: Cannot write: No space left on device
tar: python/lib/python3.12/re/_constants.py: Cannot write: No space left on device
tar: python/lib/python3.12/re/_parser.py: Cannot write: No space left on device
tar: python/lib/python3.12/reprlib.py: Cannot write: No space left on device
tar: python/lib/python3.12/rlcompleter.py: Cannot write: No space left on device
tar: python/lib/python3.12/runpy.py: Cannot write: No space left on device
tar: python/lib/python3.12/sched.py: Cannot write: No space left on device
tar: python/lib/python3.12/secrets.py: Cannot write: No space left on device
tar: python/lib/python3.12/selectors.py: Cannot write: No space left on device
tar: python/lib/python3.12/shelve.py: Cannot write: No space left on device
tar: python/lib/python3.12/shlex.py: Cannot write: No space left on device
tar: python/lib/python3.12/shutil.py: Cannot write: No space left on device
tar: python/lib/python3.12/signal.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/README.txt: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip-26.0.1.dist-info/INSTALLER: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip-26.0.1.dist-info/METADATA: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip-26.0.1.dist-info/RECORD: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip-26.0.1.dist-info/WHEEL: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip-26.0.1.dist-info/direct_url.json: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip-26.0.1.dist-info/entry_points.txt: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip-26.0.1.dist-info/licenses/AUTHORS.txt: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip-26.0.1.dist-info/licenses/LICENSE.txt: Cannot write: No space left on device
tar: [redacted long]: Cannot write: No space left on device
tar: [redacted long]: Cannot write: No space left on device
tar: [redacted long]: Cannot write: No space left on device
tar: [redacted long]: Cannot write: No space left on device
tar: [redacted long]: Cannot write: No space left on device
tar: [redacted long]: Cannot write: No space left on device
tar: [redacted long]: Cannot write: No space left on device
tar: [redacted long]: Cannot write: No space left on device
tar: [redacted long]: Cannot write: No space left on device
tar: [redacted long]: Cannot write: No space left on device
tar: [redacted long]: Cannot write: No space left on device
tar: [redacted long]: Cannot write: No space left on device
tar: [redacted long]: Cannot write: No space left on device
tar: [redacted long]: Cannot write: No space left on device
tar: [redacted long]: Cannot write: No space left on device
tar: [redacted long]: Cannot write: No space left on device
tar: [redacted long]: Cannot write: No space left on device
tar: [redacted long]: Cannot write: No space left on device
tar: [redacted long]: Cannot write: No space left on device
tar: [redacted long]: Cannot write: No space left on device
tar: [redacted long]: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/__main__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/__pip-runner__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/build_env.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/cache.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/cli/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/cli/autocompletion.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/cli/base_command.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/cli/cmdoptions.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/cli/command_context.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/cli/index_command.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/cli/main.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/cli/main_parser.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/cli/parser.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/cli/progress_bars.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/cli/req_command.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/cli/spinners.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/cli/status_codes.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/commands/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/commands/cache.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/commands/check.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/commands/completion.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/commands/configuration.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/commands/debug.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/commands/download.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/commands/freeze.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/commands/hash.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/commands/help.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/commands/index.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/commands/inspect.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/commands/install.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/commands/list.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/commands/lock.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/commands/search.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/commands/show.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/commands/uninstall.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/commands/wheel.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/configuration.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/distributions/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/distributions/base.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/distributions/installed.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/distributions/sdist.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/distributions/wheel.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/exceptions.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/index/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/index/collector.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/index/package_finder.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/index/sources.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/locations/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/locations/_distutils.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/locations/_sysconfig.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/locations/base.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/main.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/metadata/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/metadata/_json.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/metadata/base.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/metadata/importlib/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/metadata/importlib/_compat.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/metadata/importlib/_dists.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/metadata/importlib/_envs.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/metadata/pkg_resources.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/models/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/models/candidate.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/models/direct_url.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/models/format_control.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/models/index.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/models/installation_report.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/models/link.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/models/release_control.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/models/scheme.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/models/search_scope.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/models/selection_prefs.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/models/target_python.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/models/wheel.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/network/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/network/auth.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/network/cache.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/network/download.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/network/lazy_wheel.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/network/session.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/network/utils.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/network/xmlrpc.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/operations/build/build_tracker.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/operations/build/metadata.py: Cannot write: No space left on device
tar: [redacted long]: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/operations/build/wheel.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/operations/build/wheel_editable.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/operations/check.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/operations/freeze.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/operations/install/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/operations/install/wheel.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/operations/prepare.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/pyproject.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/req/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/req/constructors.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/req/pep723.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/req/[redacted session].py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/req/req_file.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/req/req_install.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/req/req_set.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/req/req_uninstall.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/resolution/base.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/resolution/legacy/resolver.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/resolution/resolvelib/base.py: Cannot write: No space left on device
tar: [redacted long]: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/resolution/resolvelib/factory.py: Cannot write: No space left on device
tar: [redacted long]: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/resolution/resolvelib/provider.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/resolution/resolvelib/reporter.py: Cannot write: No space left on device
tar: [redacted long]: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/resolution/resolvelib/resolver.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/self_outdated_check.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/utils/_jaraco_text.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/utils/_log.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/utils/appdirs.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/utils/compat.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/utils/compatibility_tags.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/utils/datetime.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/utils/deprecation.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/utils/direct_url_helpers.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/utils/egg_link.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/utils/entrypoints.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/utils/filesystem.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/utils/filetypes.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/utils/glibc.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/utils/hashes.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/utils/logging.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/utils/misc.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/utils/packaging.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/utils/pylock.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/utils/retry.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/utils/subprocess.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/utils/temp_dir.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/utils/unpacking.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/utils/urls.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/utils/virtualenv.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/utils/wheel.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/vcs/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/vcs/bazaar.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/vcs/git.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/vcs/mercurial.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/vcs/subversion.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/vcs/versioncontrol.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/wheel_builder.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/README.rst: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/cachecontrol/LICENSE.txt: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/cachecontrol/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/cachecontrol/_cmd.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/cachecontrol/adapter.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/cachecontrol/cache.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/cachecontrol/caches/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/cachecontrol/caches/file_cache.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/cachecontrol/caches/redis_cache.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/cachecontrol/controller.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/cachecontrol/filewrapper.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/cachecontrol/heuristics.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/cachecontrol/serialize.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/cachecontrol/wrapper.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/certifi/LICENSE: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/certifi/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/certifi/__main__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/certifi/cacert.pem: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/certifi/core.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/dependency_groups/LICENSE.txt: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/dependency_groups/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/dependency_groups/__main__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/dependency_groups/_implementation.py: Cannot write: No space left on device
tar: [redacted long]: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/dependency_groups/_pip_wrapper.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/dependency_groups/_toml_compat.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/distlib/LICENSE.txt: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/distlib/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/distlib/compat.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/distlib/resources.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/distlib/scripts.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/distlib/t32.exe: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/distlib/t64-arm.exe: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/distlib/t64.exe: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/distlib/util.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/distlib/w32.exe: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/distlib/w64-arm.exe: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/distlib/w64.exe: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/distro/LICENSE: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/distro/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/distro/__main__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/distro/distro.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/idna/LICENSE.md: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/idna/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/idna/codec.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/idna/compat.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/idna/core.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/idna/idnadata.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/idna/intranges.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/idna/package_data.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/idna/uts46data.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/msgpack/COPYING: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/msgpack/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/msgpack/exceptions.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/msgpack/ext.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/msgpack/fallback.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/packaging/LICENSE: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/packaging/LICENSE.APACHE: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/packaging/LICENSE.BSD: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/packaging/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/packaging/_elffile.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/packaging/_manylinux.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/packaging/_musllinux.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/packaging/_parser.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/packaging/_structures.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/packaging/_tokenizer.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/packaging/licenses/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/packaging/licenses/_spdx.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/packaging/markers.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/packaging/metadata.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/packaging/pylock.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/packaging/requirements.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/packaging/specifiers.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/packaging/tags.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/packaging/utils.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/packaging/version.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/pkg_resources/LICENSE: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/pkg_resources/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/platformdirs/LICENSE: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/platformdirs/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/platformdirs/__main__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/platformdirs/android.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/platformdirs/api.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/platformdirs/macos.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/platformdirs/unix.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/platformdirs/version.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/platformdirs/windows.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/pygments/LICENSE: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/pygments/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/pygments/__main__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/pygments/console.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/pygments/filter.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/pygments/filters/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/pygments/formatter.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/pygments/formatters/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/pygments/formatters/_mapping.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/pygments/lexer.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/pygments/lexers/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/pygments/lexers/_mapping.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/pygments/lexers/python.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/pygments/modeline.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/pygments/plugin.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/pygments/regexopt.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/pygments/scanner.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/pygments/sphinxext.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/pygments/style.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/pygments/styles/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/pygments/styles/_mapping.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/pygments/token.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/pygments/unistring.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/pygments/util.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/pyproject_hooks/LICENSE: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/pyproject_hooks/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/pyproject_hooks/_impl.py: Cannot write: No space left on device
tar: [redacted long]: Cannot write: No space left on device
tar: [redacted long]: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/requests/LICENSE: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/requests/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/requests/__version__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/requests/_internal_utils.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/requests/adapters.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/requests/api.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/requests/auth.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/requests/certs.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/requests/compat.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/requests/cookies.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/requests/exceptions.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/requests/help.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/requests/hooks.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/requests/models.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/requests/packages.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/requests/sessions.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/requests/status_codes.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/requests/structures.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/requests/utils.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/resolvelib/LICENSE: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/resolvelib/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/resolvelib/providers.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/resolvelib/reporters.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/resolvelib/resolvers/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/resolvelib/resolvers/abstract.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/resolvelib/resolvers/criterion.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/resolvelib/resolvers/exceptions.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/resolvelib/resolvers/resolution.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/resolvelib/structs.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/LICENSE: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/__main__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/_cell_widths.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/_emoji_codes.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/_emoji_replace.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/_export_format.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/_extension.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/_fileno.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/_inspect.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/_log_render.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/_loop.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/_null_file.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/_palettes.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/_pick.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/_ratio.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/_spinners.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/_stack.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/_timer.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/_win32_console.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/_windows.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/_windows_renderer.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/_wrap.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/abc.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/align.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/ansi.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/bar.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/box.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/cells.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/color.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/color_triplet.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/columns.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/console.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/constrain.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/containers.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/control.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/default_styles.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/diagnose.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/emoji.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/errors.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/file_proxy.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/filesize.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/highlighter.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/json.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/jupyter.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/layout.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/live.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/live_render.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/logging.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/markup.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/measure.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/padding.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/pager.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/palette.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/panel.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/pretty.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/progress.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/progress_bar.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/prompt.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/protocol.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/region.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/repr.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/rule.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/scope.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/screen.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/segment.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/spinner.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/status.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/style.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/styled.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/syntax.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/table.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/terminal_theme.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/text.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/theme.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/themes.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/traceback.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/rich/tree.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/tomli/LICENSE: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/tomli/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/tomli/_parser.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/tomli/_re.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/tomli/_types.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/tomli/py.typed: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/tomli_w/LICENSE: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/tomli_w/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/tomli_w/_writer.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/tomli_w/py.typed: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/truststore/LICENSE: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/truststore/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/truststore/_api.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/truststore/_macos.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/truststore/_openssl.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/truststore/_ssl_constants.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/truststore/_windows.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/urllib3/LICENSE.txt: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/urllib3/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/urllib3/_collections.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/urllib3/_version.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/urllib3/connection.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/urllib3/connectionpool.py: Cannot write: No space left on device
tar: [redacted long]: Cannot write: No space left on device
tar: [redacted long]: Cannot write: No space left on device
tar: [redacted long]: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/urllib3/contrib/appengine.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/urllib3/contrib/ntlmpool.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/urllib3/contrib/pyopenssl.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/urllib3/contrib/securetransport.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/urllib3/contrib/socks.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/urllib3/exceptions.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/urllib3/fields.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/urllib3/filepost.py: Cannot write: No space left on device
tar: [redacted long]: Cannot write: No space left on device
tar: [redacted long]: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/urllib3/packages/six.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/urllib3/poolmanager.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/urllib3/request.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/urllib3/response.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/urllib3/util/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/urllib3/util/connection.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/urllib3/util/proxy.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/urllib3/util/queue.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/urllib3/util/request.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/urllib3/util/response.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/urllib3/util/retry.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/urllib3/util/ssl_.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/urllib3/util/ssl_match_hostname.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/urllib3/util/ssltransport.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/urllib3/util/timeout.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/urllib3/util/url.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/urllib3/util/wait.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/vendor.txt: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/py.typed: Cannot write: No space left on device
tar: python/lib/python3.12/site.py: Cannot write: No space left on device
tar: python/lib/python3.12/smtplib.py: Cannot write: No space left on device
tar: python/lib/python3.12/sndhdr.py: Cannot write: No space left on device
tar: python/lib/python3.12/socket.py: Cannot write: No space left on device
tar: python/lib/python3.12/socketserver.py: Cannot write: No space left on device
tar: python/lib/python3.12/sqlite3/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/sqlite3/__main__.py: Cannot write: No space left on device
tar: python/lib/python3.12/sqlite3/dbapi2.py: Cannot write: No space left on device
tar: python/lib/python3.12/sqlite3/dump.py: Cannot write: No space left on device
tar: python/lib/python3.12/sre_compile.py: Cannot write: No space left on device
tar: python/lib/python3.12/sre_constants.py: Cannot write: No space left on device
tar: python/lib/python3.12/sre_parse.py: Cannot write: No space left on device
tar: python/lib/python3.12/ssl.py: Cannot write: No space left on device
tar: python/lib/python3.12/stat.py: Cannot write: No space left on device
tar: python/lib/python3.12/statistics.py: Cannot write: No space left on device
tar: python/lib/python3.12/string.py: Cannot write: No space left on device
tar: python/lib/python3.12/stringprep.py: Cannot write: No space left on device
tar: python/lib/python3.12/struct.py: Cannot write: No space left on device
tar: python/lib/python3.12/subprocess.py: Cannot write: No space left on device
tar: python/lib/python3.12/sunau.py: Cannot write: No space left on device
tar: python/lib/python3.12/symtable.py: Cannot write: No space left on device
tar: python/lib/python3.12/sysconfig.py: Cannot write: No space left on device
tar: python/lib/python3.12/tabnanny.py: Cannot write: No space left on device
tar: python/lib/python3.12/tarfile.py: Cannot write: No space left on device
tar: python/lib/python3.12/telnetlib.py: Cannot write: No space left on device
tar: python/lib/python3.12/tempfile.py: Cannot write: No space left on device
tar: python/lib/python3.12/textwrap.py: Cannot write: No space left on device
tar: python/lib/python3.12/this.py: Cannot write: No space left on device
tar: python/lib/python3.12/threading.py: Cannot write: No space left on device
tar: python/lib/python3.12/timeit.py: Cannot write: No space left on device
tar: python/lib/python3.12/tkinter/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/tkinter/__main__.py: Cannot write: No space left on device
tar: python/lib/python3.12/tkinter/colorchooser.py: Cannot write: No space left on device
tar: python/lib/python3.12/tkinter/commondialog.py: Cannot write: No space left on device
tar: python/lib/python3.12/tkinter/constants.py: Cannot write: No space left on device
tar: python/lib/python3.12/tkinter/dialog.py: Cannot write: No space left on device
tar: python/lib/python3.12/tkinter/dnd.py: Cannot write: No space left on device
tar: python/lib/python3.12/tkinter/filedialog.py: Cannot write: No space left on device
tar: python/lib/python3.12/tkinter/font.py: Cannot write: No space left on device
tar: python/lib/python3.12/tkinter/messagebox.py: Cannot write: No space left on device
tar: python/lib/python3.12/tkinter/scrolledtext.py: Cannot write: No space left on device
tar: python/lib/python3.12/tkinter/simpledialog.py: Cannot write: No space left on device
tar: python/lib/python3.12/tkinter/tix.py: Cannot write: No space left on device
tar: python/lib/python3.12/tkinter/ttk.py: Cannot write: No space left on device
tar: python/lib/python3.12/token.py: Cannot write: No space left on device
tar: python/lib/python3.12/tokenize.py: Cannot write: No space left on device
tar: python/lib/python3.12/tomllib/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/tomllib/_parser.py: Cannot write: No space left on device
tar: python/lib/python3.12/tomllib/_re.py: Cannot write: No space left on device
tar: python/lib/python3.12/tomllib/_types.py: Cannot write: No space left on device
tar: python/lib/python3.12/trace.py: Cannot write: No space left on device
tar: python/lib/python3.12/traceback.py: Cannot write: No space left on device
tar: python/lib/python3.12/tracemalloc.py: Cannot write: No space left on device
tar: python/lib/python3.12/tty.py: Cannot write: No space left on device
tar: python/lib/python3.12/turtle.py: Cannot write: No space left on device
tar: python/lib/python3.12/turtledemo/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/turtledemo/__main__.py: Cannot write: No space left on device
tar: python/lib/python3.12/turtledemo/bytedesign.py: Cannot write: No space left on device
tar: python/lib/python3.12/turtledemo/chaos.py: Cannot write: No space left on device
tar: python/lib/python3.12/turtledemo/clock.py: Cannot write: No space left on device
tar: python/lib/python3.12/turtledemo/colormixer.py: Cannot write: No space left on device
tar: python/lib/python3.12/turtledemo/forest.py: Cannot write: No space left on device
tar: python/lib/python3.12/turtledemo/fractalcurves.py: Cannot write: No space left on device
tar: python/lib/python3.12/turtledemo/lindenmayer.py: Cannot write: No space left on device
tar: python/lib/python3.12/turtledemo/minimal_hanoi.py: Cannot write: No space left on device
tar: python/lib/python3.12/turtledemo/nim.py: Cannot write: No space left on device
tar: python/lib/python3.12/turtledemo/paint.py: Cannot write: No space left on device
tar: python/lib/python3.12/turtledemo/peace.py: Cannot write: No space left on device
tar: python/lib/python3.12/turtledemo/penrose.py: Cannot write: No space left on device
tar: python/lib/python3.12/turtledemo/planet_and_moon.py: Cannot write: No space left on device
tar: python/lib/python3.12/turtledemo/rosette.py: Cannot write: No space left on device
tar: python/lib/python3.12/turtledemo/round_dance.py: Cannot write: No space left on device
tar: python/lib/python3.12/turtledemo/sorting_animate.py: Cannot write: No space left on device
tar: python/lib/python3.12/turtledemo/tree.py: Cannot write: No space left on device
tar: python/lib/python3.12/turtledemo/turtle.cfg: Cannot write: No space left on device
tar: python/lib/python3.12/turtledemo/two_canvases.py: Cannot write: No space left on device
tar: python/lib/python3.12/turtledemo/yinyang.py: Cannot write: No space left on device
tar: python/lib/python3.12/types.py: Cannot write: No space left on device
tar: python/lib/python3.12/typing.py: Cannot write: No space left on device
tar: python/lib/python3.12/unittest/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/unittest/__main__.py: Cannot write: No space left on device
tar: python/lib/python3.12/unittest/_log.py: Cannot write: No space left on device
tar: python/lib/python3.12/unittest/async_case.py: Cannot write: No space left on device
tar: python/lib/python3.12/unittest/case.py: Cannot write: No space left on device
tar: python/lib/python3.12/unittest/loader.py: Cannot write: No space left on device
tar: python/lib/python3.12/unittest/main.py: Cannot write: No space left on device
tar: python/lib/python3.12/unittest/mock.py: Cannot write: No space left on device
tar: python/lib/python3.12/unittest/result.py: Cannot write: No space left on device
tar: python/lib/python3.12/unittest/runner.py: Cannot write: No space left on device
tar: python/lib/python3.12/unittest/signals.py: Cannot write: No space left on device
tar: python/lib/python3.12/unittest/suite.py: Cannot write: No space left on device
tar: python/lib/python3.12/unittest/util.py: Cannot write: No space left on device
tar: python/lib/python3.12/urllib/error.py: Cannot write: No space left on device
tar: python/lib/python3.12/urllib/parse.py: Cannot write: No space left on device
tar: python/lib/python3.12/urllib/request.py: Cannot write: No space left on device
tar: python/lib/python3.12/urllib/response.py: Cannot write: No space left on device
tar: python/lib/python3.12/urllib/robotparser.py: Cannot write: No space left on device
tar: python/lib/python3.12/uu.py: Cannot write: No space left on device
tar: python/lib/python3.12/uuid.py: Cannot write: No space left on device
tar: python/lib/python3.12/venv/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/venv/__main__.py: Cannot write: No space left on device
tar: python/lib/python3.12/venv/scripts/common/Activate.ps1: Cannot write: No space left on device
tar: python/lib/python3.12/venv/scripts/common/activate: Cannot write: No space left on device
tar: python/lib/python3.12/venv/scripts/posix/activate.csh: Cannot write: No space left on device
tar: python/lib/python3.12/venv/scripts/posix/activate.fish: Cannot write: No space left on device
tar: python/lib/python3.12/warnings.py: Cannot write: No space left on device
tar: python/lib/python3.12/wave.py: Cannot write: No space left on device
tar: python/lib/python3.12/weakref.py: Cannot write: No space left on device
tar: python/lib/python3.12/webbrowser.py: Cannot write: No space left on device
tar: python/lib/python3.12/wsgiref/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/wsgiref/handlers.py: Cannot write: No space left on device
tar: python/lib/python3.12/wsgiref/headers.py: Cannot write: No space left on device
tar: python/lib/python3.12/wsgiref/simple_server.py: Cannot write: No space left on device
tar: python/lib/python3.12/wsgiref/types.py: Cannot write: No space left on device
tar: python/lib/python3.12/wsgiref/util.py: Cannot write: No space left on device
tar: python/lib/python3.12/wsgiref/validate.py: Cannot write: No space left on device
tar: python/lib/python3.12/xdrlib.py: Cannot write: No space left on device
tar: python/lib/python3.12/xml/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/xml/dom/NodeFilter.py: Cannot write: No space left on device
tar: python/lib/python3.12/xml/dom/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/xml/dom/domreg.py: Cannot write: No space left on device
tar: python/lib/python3.12/xml/dom/expatbuilder.py: Cannot write: No space left on device
tar: python/lib/python3.12/xml/dom/minicompat.py: Cannot write: No space left on device
tar: python/lib/python3.12/xml/dom/minidom.py: Cannot write: No space left on device
tar: python/lib/python3.12/xml/dom/pulldom.py: Cannot write: No space left on device
tar: python/lib/python3.12/xml/dom/xmlbuilder.py: Cannot write: No space left on device
tar: python/lib/python3.12/xml/etree/ElementInclude.py: Cannot write: No space left on device
tar: python/lib/python3.12/xml/etree/ElementPath.py: Cannot write: No space left on device
tar: python/lib/python3.12/xml/etree/ElementTree.py: Cannot write: No space left on device
tar: python/lib/python3.12/xml/etree/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/xml/etree/cElementTree.py: Cannot write: No space left on device
tar: python/lib/python3.12/xml/parsers/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/xml/parsers/expat.py: Cannot write: No space left on device
tar: python/lib/python3.12/xml/sax/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/xml/sax/_exceptions.py: Cannot write: No space left on device
tar: python/lib/python3.12/xml/sax/expatreader.py: Cannot write: No space left on device
tar: python/lib/python3.12/xml/sax/handler.py: Cannot write: No space left on device
tar: python/lib/python3.12/xml/sax/saxutils.py: Cannot write: No space left on device
tar: python/lib/python3.12/xml/sax/xmlreader.py: Cannot write: No space left on device
tar: python/lib/python3.12/xmlrpc/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/xmlrpc/client.py: Cannot write: No space left on device
tar: python/lib/python3.12/xmlrpc/server.py: Cannot write: No space left on device
tar: python/lib/python3.12/zipapp.py: Cannot write: No space left on device
tar: python/lib/python3.12/zipfile/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/zipfile/__main__.py: Cannot write: No space left on device
tar: python/lib/python3.12/zipfile/_path/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/zipfile/_path/glob.py: Cannot write: No space left on device
tar: python/lib/python3.12/zipimport.py: Cannot write: No space left on device
tar: python/lib/python3.12/zoneinfo/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/zoneinfo/_common.py: Cannot write: No space left on device
tar: python/lib/python3.12/zoneinfo/_tzpath.py: Cannot write: No space left on device
tar: python/lib/python3.12/zoneinfo/_zoneinfo.py: Cannot write: No space left on device
tar: python/lib/tcl9.0/auto.tcl: Cannot write: No space left on device
tar: python/lib/tcl9.0/clock.tcl: Cannot write: No space left on device
tar: python/lib/tcl9.0/cookiejar0.2/cookiejar.tcl: Cannot write: No space left on device
tar: python/lib/tcl9.0/cookiejar0.2/idna.tcl: Cannot write: No space left on device
tar: python/lib/tcl9.0/cookiejar0.2/pkgIndex.tcl: Cannot write: No space left on device
tar: python/lib/tcl9.0/cookiejar0.2/public_suffix_list.dat.gz: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/ascii.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/big5.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/cns11643.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/cp1250.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/cp1251.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/cp1252.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/cp1253.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/cp1254.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/cp1255.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/cp1256.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/cp1257.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/cp1258.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/cp165.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/cp437.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/cp737.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/cp775.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/cp850.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/cp852.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/cp855.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/cp857.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/cp860.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/cp861.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/cp862.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/cp863.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/cp864.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/cp865.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/cp866.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/cp869.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/cp874.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/cp932.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/cp936.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/cp949.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/cp950.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/dingbats.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/ebcdic.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/euc-cn.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/euc-jp.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/euc-kr.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/gb12345.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/gb1988.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/gb2312-raw.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/gb2312.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/iso2022-jp.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/iso2022-kr.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/iso2022.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/iso8859-1.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/iso8859-10.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/iso8859-11.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/iso8859-13.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/iso8859-14.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/iso8859-15.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/iso8859-16.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/iso8859-2.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/iso8859-3.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/iso8859-4.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/iso8859-5.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/iso8859-6.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/iso8859-7.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/iso8859-8.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/iso8859-9.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/jis0201.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/jis0208.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/jis0212.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/koi8-r.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/koi8-ru.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/koi8-t.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/koi8-u.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/ksc5601.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/macCentEuro.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/macCroatian.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/macCyrillic.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/macDingbats.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/macGreek.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/macIceland.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/macJapan.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/macRoman.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/macRomania.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/macThai.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/macTurkish.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/macUkraine.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/shiftjis.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/symbol.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/encoding/tis-620.enc: Cannot write: No space left on device
tar: python/lib/tcl9.0/foreachline.tcl: Cannot write: No space left on device
tar: python/lib/tcl9.0/history.tcl: Cannot write: No space left on device
tar: python/lib/tcl9.0/icu.tcl: Cannot write: No space left on device
tar: python/lib/tcl9.0/init.tcl: Cannot write: No space left on device
tar: python/lib/tcl9.0/install.tcl: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/af.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/af_za.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/ar.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/ar_in.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/ar_jo.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/ar_lb.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/ar_sy.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/be.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/bg.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/bn.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/bn_in.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/ca.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/cs.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/da.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/de.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/de_at.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/de_be.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/el.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/en_au.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/en_be.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/en_bw.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/en_ca.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/en_gb.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/en_hk.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/en_ie.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/en_in.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/en_nz.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/en_ph.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/en_sg.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/en_za.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/en_zw.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/eo.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/es.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/es_ar.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/es_bo.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/es_cl.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/es_co.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/es_cr.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/es_do.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/es_ec.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/es_gt.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/es_hn.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/es_mx.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/es_ni.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/es_pa.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/es_pe.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/es_pr.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/es_py.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/es_sv.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/es_uy.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/es_ve.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/et.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/eu.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/eu_es.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/fa.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/fa_in.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/fa_ir.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/fi.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/fo.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/fo_fo.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/fr.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/fr_be.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/fr_ca.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/fr_ch.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/ga.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/ga_ie.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/gl.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/gl_es.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/gv.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/gv_gb.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/he.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/hi.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/hi_in.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/hr.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/hu.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/id.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/id_id.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/is.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/it.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/it_ch.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/ja.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/kl.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/kl_gl.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/ko.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/ko_kr.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/kok.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/kok_in.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/kw.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/kw_gb.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/lt.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/lv.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/mk.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/mr.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/mr_in.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/ms.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/ms_my.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/mt.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/nb.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/nl.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/nl_be.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/nn.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/pl.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/pt.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/pt_br.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/ro.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/ru.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/ru_ua.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/sh.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/sk.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/sl.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/sq.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/sr.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/sv.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/sw.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/ta.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/ta_in.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/te.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/te_in.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/th.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/tr.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/uk.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/vi.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/zh.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/zh_cn.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/zh_hk.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/zh_sg.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/msgs/zh_tw.msg: Cannot write: No space left on device
tar: python/lib/tcl9.0/opt0.4/optparse.tcl: Cannot write: No space left on device
tar: python/lib/tcl9.0/opt0.4/pkgIndex.tcl: Cannot write: No space left on device
tar: python/lib/tcl9.0/package.tcl: Cannot write: No space left on device
tar: python/lib/tcl9.0/parray.tcl: Cannot write: No space left on device
tar: python/lib/tcl9.0/readfile.tcl: Cannot write: No space left on device
tar: python/lib/tcl9.0/safe.tcl: Cannot write: No space left on device
tar: python/lib/tcl9.0/tclAppInit.c: Cannot write: No space left on device
tar: python/lib/tcl9.0/tclIndex: Cannot write: No space left on device
tar: python/lib/tcl9.0/tm.tcl: Cannot write: No space left on device
tar: python/lib/tcl9.0/word.tcl: Cannot write: No space left on device
tar: python/lib/tcl9.0/writefile.tcl: Cannot write: No space left on device
tar: python/lib/tcl9/9.0/http-2.10.1.tm: Cannot write: No space left on device
tar: python/lib/tcl9/9.0/msgcat-1.7.1.tm: Cannot write: No space left on device
tar: python/lib/tcl9/9.0/platform-1.1.0.tm: Cannot write: No space left on device
tar: python/lib/tcl9/9.0/platform/shell-1.1.4.tm: Cannot write: No space left on device
tar: python/lib/tcl9/9.0/tcltest-2.5.10.tm: Cannot write: No space left on device
tar: python/lib/thread3.0.4/libtcl9thread3.0.4.so: Cannot write: No space left on device
tar: python/lib/thread3.0.4/pkgIndex.tcl: Cannot write: No space left on device
tar: python/lib/thread3.0.4/ttrace.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/bgerror.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/button.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/choosedir.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/clrpick.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/comdlg.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/console.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/README: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/anilabel.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/aniwave.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/arrow.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/bind.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/bitmap.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/browse: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/button.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/check.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/clrpick.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/colors.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/combo.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/cscroll.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/ctext.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/dialog1.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/dialog2.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/en.msg: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/entry1.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/entry2.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/entry3.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/filebox.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/floor.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/fontchoose.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/form.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/goldberg.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/hello: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/hscale.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/icon.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/image1.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/image2.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/images/Tcl.svg: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/images/Tk_feather.png: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/images/earth.gif: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/images/earthmenu.png: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/images/earthris.gif: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/images/flagdown.xbm: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/images/flagup.xbm: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/images/gray25.xbm: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/images/letters.xbm: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/images/noletter.xbm: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/images/ouster.png: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/images/pattern.xbm: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/images/plowed_field.png: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/images/starry_night.png: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/images/tcllogo.gif: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/images/teapot.ppm: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/items.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/ixset: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/knightstour.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/label.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/labelframe.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/license.terms: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/mac_styles.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/mac_tabs.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/mac_wm.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/mclist.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/menu.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/menubu.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/msgbox.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/nl.msg: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/paned1.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/paned2.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/pendulum.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/plot.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/print.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/puzzle.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/radio.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/rmt: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/rolodex: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/ruler.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/sayings.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/search.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/spin.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/states.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/style.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/systray.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/tclIndex: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/tcolor: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/text.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/textpeer.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/timer: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/toolbar.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/tree.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/ttkbut.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/ttkmenu.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/ttknote.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/ttkpane.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/ttkprogress.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/ttkscale.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/ttkspin.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/twind.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/unicodeout.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/vscale.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/widget: Cannot write: No space left on device
tar: python/lib/tk9.0/demos/windowicons.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/dialog.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/entry.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/focus.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/fontchooser.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/iconbadges.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/iconlist.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/icons.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/images/README: Cannot write: No space left on device
tar: python/lib/tk9.0/images/logo.eps: Cannot write: No space left on device
tar: python/lib/tk9.0/images/logo100.gif: Cannot write: No space left on device
tar: python/lib/tk9.0/images/logo64.gif: Cannot write: No space left on device
tar: python/lib/tk9.0/images/logoLarge.gif: Cannot write: No space left on device
tar: python/lib/tk9.0/images/logoMed.gif: Cannot write: No space left on device
tar: python/lib/tk9.0/images/pwrdLogo.eps: Cannot write: No space left on device
tar: python/lib/tk9.0/images/pwrdLogo100.gif: Cannot write: No space left on device
tar: python/lib/tk9.0/images/pwrdLogo150.gif: Cannot write: No space left on device
tar: python/lib/tk9.0/images/pwrdLogo175.gif: Cannot write: No space left on device
tar: python/lib/tk9.0/images/pwrdLogo200.gif: Cannot write: No space left on device
tar: python/lib/tk9.0/images/pwrdLogo75.gif: Cannot write: No space left on device
tar: python/lib/tk9.0/images/tai-ku.gif: Cannot write: No space left on device
tar: python/lib/tk9.0/listbox.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/megawidget.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/menu.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/mkpsenc.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/msgbox.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/msgs/cs.msg: Cannot write: No space left on device
tar: python/lib/tk9.0/msgs/da.msg: Cannot write: No space left on device
tar: python/lib/tk9.0/msgs/de.msg: Cannot write: No space left on device
tar: python/lib/tk9.0/msgs/el.msg: Cannot write: No space left on device
tar: python/lib/tk9.0/msgs/en.msg: Cannot write: No space left on device
tar: python/lib/tk9.0/msgs/en_gb.msg: Cannot write: No space left on device
tar: python/lib/tk9.0/msgs/eo.msg: Cannot write: No space left on device
tar: python/lib/tk9.0/msgs/es.msg: Cannot write: No space left on device
tar: python/lib/tk9.0/msgs/fi.msg: Cannot write: No space left on device
tar: python/lib/tk9.0/msgs/fr.msg: Cannot write: No space left on device
tar: python/lib/tk9.0/msgs/hu.msg: Cannot write: No space left on device
tar: python/lib/tk9.0/msgs/it.msg: Cannot write: No space left on device
tar: python/lib/tk9.0/msgs/nl.msg: Cannot write: No space left on device
tar: python/lib/tk9.0/msgs/pl.msg: Cannot write: No space left on device
tar: python/lib/tk9.0/msgs/pt.msg: Cannot write: No space left on device
tar: python/lib/tk9.0/msgs/ru.msg: Cannot write: No space left on device
tar: python/lib/tk9.0/msgs/sv.msg: Cannot write: No space left on device
tar: python/lib/tk9.0/msgs/zh_cn.msg: Cannot write: No space left on device
tar: python/lib/tk9.0/optMenu.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/palette.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/panedwindow.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/pkgIndex.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/print.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/safetk.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/scale.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/scaling.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/scrlbar.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/spinbox.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/systray.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/tclIndex: Cannot write: No space left on device
tar: python/lib/tk9.0/tearoff.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/text.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/tk.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/tkAppInit.c: Cannot write: No space left on device
tar: python/lib/tk9.0/tkfbox.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/ttk/altTheme.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/ttk/aquaTheme.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/ttk/button.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/ttk/clamTheme.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/ttk/classicTheme.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/ttk/combobox.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/ttk/cursors.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/ttk/defaults.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/ttk/entry.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/ttk/fonts.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/ttk/menubutton.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/ttk/notebook.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/ttk/panedwindow.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/ttk/progress.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/ttk/scale.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/ttk/scrollbar.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/ttk/sizegrip.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/ttk/spinbox.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/ttk/treeview.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/ttk/ttk.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/ttk/utils.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/ttk/vistaTheme.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/ttk/winTheme.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/ttk/xpTheme.tcl: Cannot write: No space left on device
tar: python/lib/tk9.0/xmfbox.tcl: Cannot write: No space left on device
tar: python/share/man/man1/python3.12.1: Cannot write: No space left on device
tar: python/share/terminfo/9/9term: Cannot write: No space left on device
tar: python/share/terminfo/E/Eterm: Cannot write: No space left on device
tar: python/share/terminfo/E/Eterm-256color: Cannot write: No space left on device
tar: python/share/terminfo/E/Eterm-88color: Cannot write: No space left on device
tar: python/share/terminfo/M/MtxOrb: Cannot write: No space left on device
tar: python/share/terminfo/M/MtxOrb162: Cannot write: No space left on device
tar: python/share/terminfo/M/MtxOrb204: Cannot write: No space left on device
tar: python/share/terminfo/a/aaa: Cannot write: No space left on device
tar: python/share/terminfo/a/aaa+dec: Cannot write: No space left on device
tar: python/share/terminfo/a/aaa+rv: Cannot write: No space left on device
tar: python/share/terminfo/a/aaa+unk: Cannot write: No space left on device
tar: python/share/terminfo/a/aaa-18: Cannot write: No space left on device
tar: python/share/terminfo/a/aaa-18-rv: Cannot write: No space left on device
tar: python/share/terminfo/a/aaa-20: Cannot write: No space left on device
tar: python/share/terminfo/a/aaa-22: Cannot write: No space left on device
tar: python/share/terminfo/a/aaa-24: Cannot write: No space left on device
tar: python/share/terminfo/a/aaa-24-rv: Cannot write: No space left on device
tar: python/share/terminfo/a/aaa-26: Cannot write: No space left on device
tar: python/share/terminfo/a/aaa-28: Cannot write: No space left on device
tar: python/share/terminfo/a/aaa-30-ctxt: Cannot write: No space left on device
tar: python/share/terminfo/a/aaa-30-rv: Cannot write: No space left on device
tar: python/share/terminfo/a/aaa-30-rv-ctxt: Cannot write: No space left on device
tar: python/share/terminfo/a/aaa-30-s: Cannot write: No space left on device
tar: python/share/terminfo/a/aaa-30-s-rv: Cannot write: No space left on device
tar: python/share/terminfo/a/aaa-36: Cannot write: No space left on device
tar: python/share/terminfo/a/aaa-36-rv: Cannot write: No space left on device
tar: python/share/terminfo/a/aaa-40: Cannot write: No space left on device
tar: python/share/terminfo/a/aaa-40-rv: Cannot write: No space left on device
tar: python/share/terminfo/a/aaa-48: Cannot write: No space left on device
tar: python/share/terminfo/a/aaa-48-rv: Cannot write: No space left on device
tar: python/share/terminfo/a/aaa-60: Cannot write: No space left on device
tar: python/share/terminfo/a/aaa-60-dec-rv: Cannot write: No space left on device
tar: python/share/terminfo/a/aaa-60-rv: Cannot write: No space left on device
tar: python/share/terminfo/a/aaa-60-s: Cannot write: No space left on device
tar: python/share/terminfo/a/aaa-60-s-rv: Cannot write: No space left on device
tar: python/share/terminfo/a/aaa-db: Cannot write: No space left on device
tar: python/share/terminfo/a/aaa-rv-unk: Cannot write: No space left on device
tar: python/share/terminfo/a/aaa-s-ctxt: Cannot write: No space left on device
tar: python/share/terminfo/a/aaa-s-rv-ctxt: Cannot write: No space left on device
tar: python/share/terminfo/a/aas1901: Cannot write: No space left on device
tar: python/share/terminfo/a/abm80: Cannot write: No space left on device
tar: python/share/terminfo/a/abm85: Cannot write: No space left on device
tar: python/share/terminfo/a/abm85e: Cannot write: No space left on device
tar: python/share/terminfo/a/abm85h: Cannot write: No space left on device
tar: python/share/terminfo/a/abm85h-old: Cannot write: No space left on device
tar: python/share/terminfo/a/absolute: Cannot write: No space left on device
tar: python/share/terminfo/a/act4: Cannot write: No space left on device
tar: python/share/terminfo/a/act5: Cannot write: No space left on device
tar: python/share/terminfo/a/addrinfo: Cannot write: No space left on device
tar: python/share/terminfo/a/adds980: Cannot write: No space left on device
tar: python/share/terminfo/a/adm+sgr: Cannot write: No space left on device
tar: python/share/terminfo/a/adm11: Cannot write: No space left on device
tar: python/share/terminfo/a/adm1178: Cannot write: No space left on device
tar: python/share/terminfo/a/adm12: Cannot write: No space left on device
tar: python/share/terminfo/a/adm1a: Cannot write: No space left on device
tar: python/share/terminfo/a/adm2: Cannot write: No space left on device
tar: python/share/terminfo/a/adm20: Cannot write: No space left on device
tar: python/share/terminfo/a/adm21: Cannot write: No space left on device
tar: python/share/terminfo/a/adm22: Cannot write: No space left on device
tar: python/share/terminfo/a/adm3: Cannot write: No space left on device
tar: python/share/terminfo/a/adm31: Cannot write: No space left on device
tar: python/share/terminfo/a/adm31-old: Cannot write: No space left on device
tar: python/share/terminfo/a/adm36: Cannot write: No space left on device
tar: python/share/terminfo/a/adm3a: Cannot write: No space left on device
tar: python/share/terminfo/a/adm3a+: Cannot write: No space left on device
tar: python/share/terminfo/a/adm42: Cannot write: No space left on device
tar: python/share/terminfo/a/adm42-ns: Cannot write: No space left on device
tar: python/share/terminfo/a/adm5: Cannot write: No space left on device
tar: python/share/terminfo/a/aepro: Cannot write: No space left on device
tar: python/share/terminfo/a/aixterm: Cannot write: No space left on device
tar: python/share/terminfo/a/aixterm+sl: Cannot write: No space left on device
tar: python/share/terminfo/a/aixterm-16color: Cannot write: No space left on device
tar: python/share/terminfo/a/aixterm-m: Cannot write: No space left on device
tar: python/share/terminfo/a/aixterm-m-old: Cannot write: No space left on device
tar: python/share/terminfo/a/aj510: Cannot write: No space left on device
tar: python/share/terminfo/a/aj830: Cannot write: No space left on device
tar: python/share/terminfo/a/alacritty: Cannot write: No space left on device
tar: python/share/terminfo/a/alacritty+common: Cannot write: No space left on device
tar: python/share/terminfo/a/alacritty-direct: Cannot write: No space left on device
tar: python/share/terminfo/a/alto-h19: Cannot write: No space left on device
tar: python/share/terminfo/a/altos2: Cannot write: No space left on device
tar: python/share/terminfo/a/altos3: Cannot write: No space left on device
tar: python/share/terminfo/a/altos4: Cannot write: No space left on device
tar: python/share/terminfo/a/altos7: Cannot write: No space left on device
tar: python/share/terminfo/a/altos7pc: Cannot write: No space left on device
tar: python/share/terminfo/a/amiga: Cannot write: No space left on device
tar: python/share/terminfo/a/amiga-8bit: Cannot write: No space left on device
tar: python/share/terminfo/a/amiga-h: Cannot write: No space left on device
tar: python/share/terminfo/a/amiga-vnc: Cannot write: No space left on device
tar: python/share/terminfo/a/ampex175: Cannot write: No space left on device
tar: python/share/terminfo/a/ampex175-b: Cannot write: No space left on device
tar: python/share/terminfo/a/ampex210: Cannot write: No space left on device
tar: python/share/terminfo/a/ampex219: Cannot write: No space left on device
tar: python/share/terminfo/a/ampex219w: Cannot write: No space left on device
tar: python/share/terminfo/a/ampex232: Cannot write: No space left on device
tar: python/share/terminfo/a/ampex232w: Cannot write: No space left on device
tar: python/share/terminfo/a/ampex80: Cannot write: No space left on device
tar: python/share/terminfo/a/annarbor4080: Cannot write: No space left on device
tar: python/share/terminfo/a/ansi: Cannot write: No space left on device
tar: python/share/terminfo/a/ansi+apparrows: Cannot write: No space left on device
tar: python/share/terminfo/a/ansi+arrows: Cannot write: No space left on device
tar: python/share/terminfo/a/ansi+cpr: Cannot write: No space left on device
tar: python/share/terminfo/a/ansi+csr: Cannot write: No space left on device
tar: python/share/terminfo/a/ansi+cup: Cannot write: No space left on device
tar: python/share/terminfo/a/ansi+enq: Cannot write: No space left on device
tar: python/share/terminfo/a/ansi+erase: Cannot write: No space left on device
tar: python/share/terminfo/a/ansi+idc: Cannot write: No space left on device
tar: python/share/terminfo/a/ansi+idc1: Cannot write: No space left on device
tar: python/share/terminfo/a/ansi+idl: Cannot write: No space left on device
tar: python/share/terminfo/a/ansi+idl1: Cannot write: No space left on device
tar: python/share/terminfo/a/ansi+inittabs: Cannot write: No space left on device
tar: python/share/terminfo/a/ansi+local: Cannot write: No space left on device
tar: python/share/terminfo/a/ansi+local1: Cannot write: No space left on device
tar: python/share/terminfo/a/ansi+pp: Cannot write: No space left on device
tar: python/share/terminfo/a/ansi+rca: Cannot write: No space left on device
tar: python/share/terminfo/a/ansi+rca2: Cannot write: No space left on device
tar: python/share/terminfo/a/ansi+rep: Cannot write: No space left on device
tar: python/share/terminfo/a/ansi+sgr: Cannot write: No space left on device
tar: python/share/terminfo/a/ansi+sgrbold: Cannot write: No space left on device
tar: python/share/terminfo/a/ansi+sgrdim: Cannot write: No space left on device
tar: python/share/terminfo/a/ansi+sgrso: Cannot write: No space left on device
tar: python/share/terminfo/a/ansi+sgrul: Cannot write: No space left on device
tar: python/share/terminfo/a/ansi+tabs: Cannot write: No space left on device
tar: python/share/terminfo/a/ansi-color-2-emx: Cannot write: No space left on device
tar: python/share/terminfo/a/ansi-color-3-emx: Cannot write: No space left on device
tar: python/share/terminfo/a/ansi-emx: Cannot write: No space left on device
tar: python/share/terminfo/a/ansi-generic: Cannot write: No space left on device
tar: python/share/terminfo/a/ansi-m: Cannot write: No space left on device
tar: python/share/terminfo/a/ansi-mini: Cannot write: No space left on device
tar: python/share/terminfo/a/ansi-mr: Cannot write: No space left on device
tar: python/share/terminfo/a/ansi-mtabs: Cannot write: No space left on device
tar: python/share/terminfo/a/ansi-nt: Cannot write: No space left on device
tar: python/share/terminfo/a/ansi.sys: Cannot write: No space left on device
tar: python/share/terminfo/a/ansi.sys-old: Cannot write: No space left on device
tar: python/share/terminfo/a/ansi.sysk: Cannot write: No space left on device
tar: python/share/terminfo/a/ansi77: Cannot write: No space left on device
tar: python/share/terminfo/a/apollo: Cannot write: No space left on device
tar: python/share/terminfo/a/apollo+vt132: Cannot write: No space left on device
tar: python/share/terminfo/a/apollo_15P: Cannot write: No space left on device
tar: python/share/terminfo/a/apollo_19L: Cannot write: No space left on device
tar: python/share/terminfo/a/apollo_color: Cannot write: No space left on device
tar: python/share/terminfo/a/apple-80: Cannot write: No space left on device
tar: python/share/terminfo/a/apple-ae: Cannot write: No space left on device
tar: python/share/terminfo/a/apple-soroc: Cannot write: No space left on device
tar: python/share/terminfo/a/apple-uterm: Cannot write: No space left on device
tar: python/share/terminfo/a/apple-uterm-vb: Cannot write: No space left on device
tar: python/share/terminfo/a/apple-videx: Cannot write: No space left on device
tar: python/share/terminfo/a/apple-videx2: Cannot write: No space left on device
tar: python/share/terminfo/a/apple-videx3: Cannot write: No space left on device
tar: python/share/terminfo/a/apple-vm80: Cannot write: No space left on device
tar: python/share/terminfo/a/apple2e: Cannot write: No space left on device
tar: python/share/terminfo/a/apple2e-p: Cannot write: No space left on device
tar: python/share/terminfo/a/apple80p: Cannot write: No space left on device
tar: python/share/terminfo/a/appleII: Cannot write: No space left on device
tar: python/share/terminfo/a/appleIIgs: Cannot write: No space left on device
tar: python/share/terminfo/a/arm100: Cannot write: No space left on device
tar: python/share/terminfo/a/arm100-w: Cannot write: No space left on device
tar: python/share/terminfo/a/atari-old: Cannot write: No space left on device
tar: python/share/terminfo/a/aterm: Cannot write: No space left on device
tar: python/share/terminfo/a/att2300: Cannot write: No space left on device
tar: python/share/terminfo/a/att2350: Cannot write: No space left on device
tar: python/share/terminfo/a/att4410: Cannot write: No space left on device
tar: python/share/terminfo/a/att4410v1-w: Cannot write: No space left on device
tar: python/share/terminfo/a/att4415: Cannot write: No space left on device
tar: python/share/terminfo/a/att4415+nl: Cannot write: No space left on device
tar: python/share/terminfo/a/att4415-nl: Cannot write: No space left on device
tar: python/share/terminfo/a/att4415-rv: Cannot write: No space left on device
tar: python/share/terminfo/a/att4415-rv-nl: Cannot write: No space left on device
tar: python/share/terminfo/a/att4415-w: Cannot write: No space left on device
tar: python/share/terminfo/a/att4415-w-nl: Cannot write: No space left on device
tar: python/share/terminfo/a/att4415-w-rv: Cannot write: No space left on device
tar: python/share/terminfo/a/att4415-w-rv-n: Cannot write: No space left on device
tar: python/share/terminfo/a/att4418: Cannot write: No space left on device
tar: python/share/terminfo/a/att4418-w: Cannot write: No space left on device
tar: python/share/terminfo/a/att4420: Cannot write: No space left on device
tar: python/share/terminfo/a/att4424: Cannot write: No space left on device
tar: python/share/terminfo/a/att4424-1: Cannot write: No space left on device
tar: python/share/terminfo/a/att4424m: Cannot write: No space left on device
tar: python/share/terminfo/a/att4426: Cannot write: No space left on device
tar: python/share/terminfo/a/att500: Cannot write: No space left on device
tar: python/share/terminfo/a/att505: Cannot write: No space left on device
tar: python/share/terminfo/a/att505-22: Cannot write: No space left on device
tar: python/share/terminfo/a/att505-24: Cannot write: No space left on device
tar: python/share/terminfo/a/att510a: Cannot write: No space left on device
tar: python/share/terminfo/a/att510d: Cannot write: No space left on device
tar: python/share/terminfo/a/att5310: Cannot write: No space left on device
tar: python/share/terminfo/a/att5410-w: Cannot write: No space left on device
tar: python/share/terminfo/a/att5410v1: Cannot write: No space left on device
tar: python/share/terminfo/a/att5420_2: Cannot write: No space left on device
tar: python/share/terminfo/a/att5420_2-w: Cannot write: No space left on device
tar: python/share/terminfo/a/att5425: Cannot write: No space left on device
tar: python/share/terminfo/a/att5425-nl: Cannot write: No space left on device
tar: python/share/terminfo/a/att5425-w: Cannot write: No space left on device
tar: python/share/terminfo/a/att5620: Cannot write: No space left on device
tar: python/share/terminfo/a/att5620-1: Cannot write: No space left on device
tar: python/share/terminfo/a/att5620-24: Cannot write: No space left on device
tar: python/share/terminfo/a/att5620-34: Cannot write: No space left on device
tar: python/share/terminfo/a/att5620-s: Cannot write: No space left on device
tar: python/share/terminfo/a/att605: Cannot write: No space left on device
tar: python/share/terminfo/a/att605-pc: Cannot write: No space left on device
tar: python/share/terminfo/a/att605-w: Cannot write: No space left on device
tar: python/share/terminfo/a/att610: Cannot write: No space left on device
tar: python/share/terminfo/a/att610+cvis: Cannot write: No space left on device
tar: python/share/terminfo/a/att610+cvis0: Cannot write: No space left on device
tar: python/share/terminfo/a/att610-103k: Cannot write: No space left on device
tar: python/share/terminfo/a/att610-103k-w: Cannot write: No space left on device
tar: python/share/terminfo/a/att610-w: Cannot write: No space left on device
tar: python/share/terminfo/a/att615: Cannot write: No space left on device
tar: python/share/terminfo/a/att615-103k: Cannot write: No space left on device
tar: python/share/terminfo/a/att615-103k-w: Cannot write: No space left on device
tar: python/share/terminfo/a/att615-w: Cannot write: No space left on device
tar: python/share/terminfo/a/att620: Cannot write: No space left on device
tar: python/share/terminfo/a/att620-103k: Cannot write: No space left on device
tar: python/share/terminfo/a/att620-103k-w: Cannot write: No space left on device
tar: python/share/terminfo/a/att620-w: Cannot write: No space left on device
tar: python/share/terminfo/a/att630: Cannot write: No space left on device
tar: python/share/terminfo/a/att630-24: Cannot write: No space left on device
tar: python/share/terminfo/a/att6386: Cannot write: No space left on device
tar: python/share/terminfo/a/att700: Cannot write: No space left on device
tar: python/share/terminfo/a/att730: Cannot write: No space left on device
tar: python/share/terminfo/a/att730-24: Cannot write: No space left on device
tar: python/share/terminfo/a/att730-41: Cannot write: No space left on device
tar: python/share/terminfo/a/att7300: Cannot write: No space left on device
tar: python/share/terminfo/a/att730r: Cannot write: No space left on device
tar: python/share/terminfo/a/att730r-24: Cannot write: No space left on device
tar: python/share/terminfo/a/att730r-41: Cannot write: No space left on device
tar: python/share/terminfo/a/avatar: Cannot write: No space left on device
tar: python/share/terminfo/a/avatar0: Cannot write: No space left on device
tar: python/share/terminfo/a/avatar0+: Cannot write: No space left on device
tar: python/share/terminfo/a/avt: Cannot write: No space left on device
tar: python/share/terminfo/a/avt+s: Cannot write: No space left on device
tar: python/share/terminfo/a/avt-ns: Cannot write: No space left on device
tar: python/share/terminfo/a/avt-rv: Cannot write: No space left on device
tar: python/share/terminfo/a/avt-rv-ns: Cannot write: No space left on device
tar: python/share/terminfo/a/avt-w: Cannot write: No space left on device
tar: python/share/terminfo/a/avt-w-ns: Cannot write: No space left on device
tar: python/share/terminfo/a/avt-w-rv: Cannot write: No space left on device
tar: python/share/terminfo/a/avt-w-rv-ns: Cannot write: No space left on device
tar: python/share/terminfo/a/aws: Cannot write: No space left on device
tar: python/share/terminfo/a/awsc: Cannot write: No space left on device
tar: python/share/terminfo/b/bantam: Cannot write: No space left on device
tar: python/share/terminfo/b/basis: Cannot write: No space left on device
tar: python/share/terminfo/b/beacon: Cannot write: No space left on device
tar: python/share/terminfo/b/beehive: Cannot write: No space left on device
tar: python/share/terminfo/b/beehive3: Cannot write: No space left on device
tar: python/share/terminfo/b/beehive4: Cannot write: No space left on device
tar: python/share/terminfo/b/beterm: Cannot write: No space left on device
tar: python/share/terminfo/b/bg1.25: Cannot write: No space left on device
tar: python/share/terminfo/b/bg1.25nv: Cannot write: No space left on device
tar: python/share/terminfo/b/bg1.25rv: Cannot write: No space left on device
tar: python/share/terminfo/b/bg2.0: Cannot write: No space left on device
tar: python/share/terminfo/b/bg2.0rv: Cannot write: No space left on device
tar: python/share/terminfo/b/bitgraph: Cannot write: No space left on device
tar: python/share/terminfo/b/blit: Cannot write: No space left on device
tar: python/share/terminfo/b/bobcat: Cannot write: No space left on device
tar: python/share/terminfo/b/bq300: Cannot write: No space left on device
tar: python/share/terminfo/b/bq300-8: Cannot write: No space left on device
tar: python/share/terminfo/b/bq300-8-pc: Cannot write: No space left on device
tar: python/share/terminfo/b/bq300-8-pc-rv: Cannot write: No space left on device
tar: python/share/terminfo/b/bq300-8-pc-w: Cannot write: No space left on device
tar: python/share/terminfo/b/bq300-8-pc-w-rv: Cannot write: No space left on device
tar: python/share/terminfo/b/bq300-8rv: Cannot write: No space left on device
tar: python/share/terminfo/b/bq300-8w: Cannot write: No space left on device
tar: python/share/terminfo/b/bq300-pc: Cannot write: No space left on device
tar: python/share/terminfo/b/bq300-pc-rv: Cannot write: No space left on device
tar: python/share/terminfo/b/bq300-pc-w: Cannot write: No space left on device
tar: python/share/terminfo/b/bq300-pc-w-rv: Cannot write: No space left on device
tar: python/share/terminfo/b/bq300-rv: Cannot write: No space left on device
tar: python/share/terminfo/b/bq300-w: Cannot write: No space left on device
tar: python/share/terminfo/b/bq300-w-8rv: Cannot write: No space left on device
tar: python/share/terminfo/b/bq300-w-rv: Cannot write: No space left on device
tar: python/share/terminfo/b/bracketed+paste: Cannot write: No space left on device
tar: python/share/terminfo/b/bsdos-pc: Cannot write: No space left on device
tar: python/share/terminfo/b/bsdos-pc-m: Cannot write: No space left on device
tar: python/share/terminfo/b/bsdos-pc-nobold: Cannot write: No space left on device
tar: python/share/terminfo/b/bsdos-ppc: Cannot write: No space left on device
tar: python/share/terminfo/b/bsdos-sparc: Cannot write: No space left on device
tar: python/share/terminfo/b/bterm: Cannot write: No space left on device
tar: python/share/terminfo/c/c100: Cannot write: No space left on device
tar: python/share/terminfo/c/c100-rv: Cannot write: No space left on device
tar: python/share/terminfo/c/c108: Cannot write: No space left on device
tar: python/share/terminfo/c/c108-4p: Cannot write: No space left on device
tar: python/share/terminfo/c/c108-rv: Cannot write: No space left on device
tar: python/share/terminfo/c/c108-rv-4p: Cannot write: No space left on device
tar: python/share/terminfo/c/c108-w: Cannot write: No space left on device
tar: python/share/terminfo/c/ca22851: Cannot write: No space left on device
tar: python/share/terminfo/c/cad68-2: Cannot write: No space left on device
tar: python/share/terminfo/c/cad68-3: Cannot write: No space left on device
tar: python/share/terminfo/c/cbblit: Cannot write: No space left on device
tar: python/share/terminfo/c/cbunix: Cannot write: No space left on device
tar: python/share/terminfo/c/cci: Cannot write: No space left on device
tar: python/share/terminfo/c/cdc456: Cannot write: No space left on device
tar: python/share/terminfo/c/cdc721: Cannot write: No space left on device
tar: python/share/terminfo/c/cdc721-esc: Cannot write: No space left on device
tar: python/share/terminfo/c/cdc721ll: Cannot write: No space left on device
tar: python/share/terminfo/c/cdc752: Cannot write: No space left on device
tar: python/share/terminfo/c/cdc756: Cannot write: No space left on device
tar: python/share/terminfo/c/cg7900: Cannot write: No space left on device
tar: python/share/terminfo/c/cit101: Cannot write: No space left on device
tar: python/share/terminfo/c/cit101e: Cannot write: No space left on device
tar: python/share/terminfo/c/cit101e-132: Cannot write: No space left on device
tar: python/share/terminfo/c/cit101e-n: Cannot write: No space left on device
tar: python/share/terminfo/c/cit101e-n132: Cannot write: No space left on device
tar: python/share/terminfo/c/cit101e-rv: Cannot write: No space left on device
tar: python/share/terminfo/c/cit500: Cannot write: No space left on device
tar: python/share/terminfo/c/cit80: Cannot write: No space left on device
tar: python/share/terminfo/c/citoh: Cannot write: No space left on device
tar: python/share/terminfo/c/citoh-6lpi: Cannot write: No space left on device
tar: python/share/terminfo/c/citoh-8lpi: Cannot write: No space left on device
tar: python/share/terminfo/c/citoh-comp: Cannot write: No space left on device
tar: python/share/terminfo/c/citoh-elite: Cannot write: No space left on device
tar: python/share/terminfo/c/citoh-pica: Cannot write: No space left on device
tar: python/share/terminfo/c/citoh-prop: Cannot write: No space left on device
tar: python/share/terminfo/c/coco3: Cannot write: No space left on device
tar: python/share/terminfo/c/color_xterm: Cannot write: No space left on device
tar: python/share/terminfo/c/commodore: Cannot write: No space left on device
tar: python/share/terminfo/c/cons25: Cannot write: No space left on device
tar: python/share/terminfo/c/cons25-debian: Cannot write: No space left on device
tar: python/share/terminfo/c/cons25-m: Cannot write: No space left on device
tar: python/share/terminfo/c/cons25l1: Cannot write: No space left on device
tar: python/share/terminfo/c/cons25l1-m: Cannot write: No space left on device
tar: python/share/terminfo/c/cons25r: Cannot write: No space left on device
tar: python/share/terminfo/c/cons25r-m: Cannot write: No space left on device
tar: python/share/terminfo/c/cons25w: Cannot write: No space left on device
tar: python/share/terminfo/c/cons30: Cannot write: No space left on device
tar: python/share/terminfo/c/cons30-m: Cannot write: No space left on device
tar: python/share/terminfo/c/cons43: Cannot write: No space left on device
tar: python/share/terminfo/c/cons43-m: Cannot write: No space left on device
tar: python/share/terminfo/c/cons50: Cannot write: No space left on device
tar: python/share/terminfo/c/cons50-m: Cannot write: No space left on device
tar: python/share/terminfo/c/cons50l1: Cannot write: No space left on device
tar: python/share/terminfo/c/cons50l1-m: Cannot write: No space left on device
tar: python/share/terminfo/c/cons50r: Cannot write: No space left on device
tar: python/share/terminfo/c/cons50r-m: Cannot write: No space left on device
tar: python/share/terminfo/c/cons60: Cannot write: No space left on device
tar: python/share/terminfo/c/cons60-m: Cannot write: No space left on device
tar: python/share/terminfo/c/cons60l1: Cannot write: No space left on device
tar: python/share/terminfo/c/cons60l1-m: Cannot write: No space left on device
tar: python/share/terminfo/c/cons60r: Cannot write: No space left on device
tar: python/share/terminfo/c/cons60r-m: Cannot write: No space left on device
tar: python/share/terminfo/c/contel300: Cannot write: No space left on device
tar: python/share/terminfo/c/contel301: Cannot write: No space left on device
tar: python/share/terminfo/c/contour: Cannot write: No space left on device
tar: python/share/terminfo/c/contour-direct: Cannot write: No space left on device
tar: python/share/terminfo/c/cops10: Cannot write: No space left on device
tar: python/share/terminfo/c/crt: Cannot write: No space left on device
tar: python/share/terminfo/c/cs10: Cannot write: No space left on device
tar: python/share/terminfo/c/cs10-w: Cannot write: No space left on device
tar: python/share/terminfo/c/ct8500: Cannot write: No space left on device
tar: python/share/terminfo/c/ctrm: Cannot write: No space left on device
tar: python/share/terminfo/c/cyb110: Cannot write: No space left on device
tar: python/share/terminfo/c/cyb83: Cannot write: No space left on device
tar: python/share/terminfo/c/cygwin: Cannot write: No space left on device
tar: python/share/terminfo/c/cygwinB19: Cannot write: No space left on device
tar: python/share/terminfo/c/cygwinDBG: Cannot write: No space left on device
tar: python/share/terminfo/d/d132: Cannot write: No space left on device
tar: python/share/terminfo/d/d200: Cannot write: No space left on device
tar: python/share/terminfo/d/d210: Cannot write: No space left on device
tar: python/share/terminfo/d/d210-dg: Cannot write: No space left on device
tar: python/share/terminfo/d/d211: Cannot write: No space left on device
tar: python/share/terminfo/d/d211-7b: Cannot write: No space left on device
tar: python/share/terminfo/d/d211-dg: Cannot write: No space left on device
tar: python/share/terminfo/d/d216-dg: Cannot write: No space left on device
tar: python/share/terminfo/d/d216-unix: Cannot write: No space left on device
tar: python/share/terminfo/d/d216-unix-25: Cannot write: No space left on device
tar: python/share/terminfo/d/d217-unix: Cannot write: No space left on device
tar: python/share/terminfo/d/d217-unix-25: Cannot write: No space left on device
tar: python/share/terminfo/d/d220: Cannot write: No space left on device
tar: python/share/terminfo/d/d220-7b: Cannot write: No space left on device
tar: python/share/terminfo/d/d220-dg: Cannot write: No space left on device
tar: python/share/terminfo/d/d230c: Cannot write: No space left on device
tar: python/share/terminfo/d/d230c-dg: Cannot write: No space left on device
tar: python/share/terminfo/d/d400: Cannot write: No space left on device
tar: python/share/terminfo/d/d410: Cannot write: No space left on device
tar: python/share/terminfo/d/d410-7b: Cannot write: No space left on device
tar: python/share/terminfo/d/d410-7b-w: Cannot write: No space left on device
tar: python/share/terminfo/d/d410-dg: Cannot write: No space left on device
tar: python/share/terminfo/d/d410-w: Cannot write: No space left on device
tar: python/share/terminfo/d/d412-dg: Cannot write: No space left on device
tar: python/share/terminfo/d/d412-unix: Cannot write: No space left on device
tar: python/share/terminfo/d/d412-unix-25: Cannot write: No space left on device
tar: python/share/terminfo/d/d412-unix-s: Cannot write: No space left on device
tar: python/share/terminfo/d/d412-unix-sr: Cannot write: No space left on device
tar: python/share/terminfo/d/d412-unix-w: Cannot write: No space left on device
tar: python/share/terminfo/d/d413-unix: Cannot write: No space left on device
tar: python/share/terminfo/d/d413-unix-25: Cannot write: No space left on device
tar: python/share/terminfo/d/d413-unix-s: Cannot write: No space left on device
tar: python/share/terminfo/d/d413-unix-sr: Cannot write: No space left on device
tar: python/share/terminfo/d/d413-unix-w: Cannot write: No space left on device
tar: python/share/terminfo/d/d414-unix: Cannot write: No space left on device
tar: python/share/terminfo/d/d414-unix-25: Cannot write: No space left on device
tar: python/share/terminfo/d/d414-unix-s: Cannot write: No space left on device
tar: python/share/terminfo/d/d414-unix-sr: Cannot write: No space left on device
tar: python/share/terminfo/d/d414-unix-w: Cannot write: No space left on device
tar: python/share/terminfo/d/d430c-dg: Cannot write: No space left on device
tar: python/share/terminfo/d/d430c-dg-ccc: Cannot write: No space left on device
tar: python/share/terminfo/d/d430c-unix: Cannot write: No space left on device
tar: python/share/terminfo/d/d430c-unix-25: Cannot write: No space left on device
tar: python/share/terminfo/d/d430c-unix-25-ccc: Cannot write: No space left on device
tar: python/share/terminfo/d/d430c-unix-ccc: Cannot write: No space left on device
tar: python/share/terminfo/d/d430c-unix-s: Cannot write: No space left on device
tar: python/share/terminfo/d/d430c-unix-s-ccc: Cannot write: No space left on device
tar: python/share/terminfo/d/d430c-unix-sr: Cannot write: No space left on device
tar: python/share/terminfo/d/d430c-unix-sr-ccc: Cannot write: No space left on device
tar: python/share/terminfo/d/d430c-unix-w: Cannot write: No space left on device
tar: python/share/terminfo/d/d430c-unix-w-ccc: Cannot write: No space left on device
tar: python/share/terminfo/d/d470c: Cannot write: No space left on device
tar: python/share/terminfo/d/d470c-7b: Cannot write: No space left on device
tar: python/share/terminfo/d/d470c-dg: Cannot write: No space left on device
tar: python/share/terminfo/d/d555: Cannot write: No space left on device
tar: python/share/terminfo/d/d555-7b: Cannot write: No space left on device
tar: python/share/terminfo/d/d555-7b-w: Cannot write: No space left on device
tar: python/share/terminfo/d/d555-dg: Cannot write: No space left on device
tar: python/share/terminfo/d/d555-w: Cannot write: No space left on device
tar: python/share/terminfo/d/d577: Cannot write: No space left on device
tar: python/share/terminfo/d/d577-7b: Cannot write: No space left on device
tar: python/share/terminfo/d/d577-7b-w: Cannot write: No space left on device
tar: python/share/terminfo/d/d577-dg: Cannot write: No space left on device
tar: python/share/terminfo/d/d577-w: Cannot write: No space left on device
tar: python/share/terminfo/d/d578: Cannot write: No space left on device
tar: python/share/terminfo/d/d578-7b: Cannot write: No space left on device
tar: python/share/terminfo/d/d800: Cannot write: No space left on device
tar: python/share/terminfo/d/ddr: Cannot write: No space left on device
tar: python/share/terminfo/d/dec+pp: Cannot write: No space left on device
tar: python/share/terminfo/d/dec+sl: Cannot write: No space left on device
tar: python/share/terminfo/d/dec-vt100: Cannot write: No space left on device
tar: python/share/terminfo/d/dec-vt220: Cannot write: No space left on device
tar: python/share/terminfo/d/decansi: Cannot write: No space left on device
tar: python/share/terminfo/d/decid+cpr: Cannot write: No space left on device
tar: python/share/terminfo/d/delta: Cannot write: No space left on device
tar: python/share/terminfo/d/dg+ccc: Cannot write: No space left on device
tar: python/share/terminfo/d/dg+color: Cannot write: No space left on device
tar: python/share/terminfo/d/dg+color8: Cannot write: No space left on device
tar: python/share/terminfo/d/dg+fixed: Cannot write: No space left on device
tar: python/share/terminfo/d/dg-generic: Cannot write: No space left on device
tar: python/share/terminfo/d/dg200: Cannot write: No space left on device
tar: python/share/terminfo/d/dg210: Cannot write: No space left on device
tar: python/share/terminfo/d/dg211: Cannot write: No space left on device
tar: python/share/terminfo/d/dg450: Cannot write: No space left on device
tar: python/share/terminfo/d/dg460-ansi: Cannot write: No space left on device
tar: python/share/terminfo/d/dg6053: Cannot write: No space left on device
tar: python/share/terminfo/d/dg6053-old: Cannot write: No space left on device
tar: python/share/terminfo/d/dgkeys+11: Cannot write: No space left on device
tar: python/share/terminfo/d/dgkeys+15: Cannot write: No space left on device
tar: python/share/terminfo/d/dgkeys+7b: Cannot write: No space left on device
tar: python/share/terminfo/d/dgkeys+8b: Cannot write: No space left on device
tar: python/share/terminfo/d/dgmode+color: Cannot write: No space left on device
tar: python/share/terminfo/d/dgmode+color8: Cannot write: No space left on device
tar: python/share/terminfo/d/dgunix+ccc: Cannot write: No space left on device
tar: python/share/terminfo/d/dgunix+fixed: Cannot write: No space left on device
tar: python/share/terminfo/d/diablo1620: Cannot write: No space left on device
tar: python/share/terminfo/d/diablo1620-m8: Cannot write: No space left on device
tar: python/share/terminfo/d/diablo1640: Cannot write: No space left on device
tar: python/share/terminfo/d/diablo1640-lm: Cannot write: No space left on device
tar: python/share/terminfo/d/diablo1740-lm: Cannot write: No space left on device
tar: python/share/terminfo/d/digilog: Cannot write: No space left on device
tar: python/share/terminfo/d/djgpp: Cannot write: No space left on device
tar: python/share/terminfo/d/djgpp203: Cannot write: No space left on device
tar: python/share/terminfo/d/djgpp204: Cannot write: No space left on device
tar: python/share/terminfo/d/dku7003: Cannot write: No space left on device
tar: python/share/terminfo/d/dku7003-dumb: Cannot write: No space left on device
tar: python/share/terminfo/d/dku7102-old: Cannot write: No space left on device
tar: python/share/terminfo/d/dku7202: Cannot write: No space left on device
tar: python/share/terminfo/d/dm1520: Cannot write: No space left on device
tar: python/share/terminfo/d/dm2500: Cannot write: No space left on device
tar: python/share/terminfo/d/dm3025: Cannot write: No space left on device
tar: python/share/terminfo/d/dm3045: Cannot write: No space left on device
tar: python/share/terminfo/d/dm80: Cannot write: No space left on device
tar: python/share/terminfo/d/dm80w: Cannot write: No space left on device
tar: python/share/terminfo/d/dmchat: Cannot write: No space left on device
tar: python/share/terminfo/d/dmterm: Cannot write: No space left on device
tar: python/share/terminfo/d/domterm: Cannot write: No space left on device
tar: python/share/terminfo/d/dp3360: Cannot write: No space left on device
tar: python/share/terminfo/d/dp8242: Cannot write: No space left on device
tar: python/share/terminfo/d/dt100: Cannot write: No space left on device
tar: python/share/terminfo/d/dt100w: Cannot write: No space left on device
tar: python/share/terminfo/d/dt110: Cannot write: No space left on device
tar: python/share/terminfo/d/dt80-sas: Cannot write: No space left on device
tar: python/share/terminfo/d/dtc300s: Cannot write: No space left on device
tar: python/share/terminfo/d/dtc382: Cannot write: No space left on device
tar: python/share/terminfo/d/dtterm: Cannot write: No space left on device
tar: python/share/terminfo/d/dumb: Cannot write: No space left on device
tar: python/share/terminfo/d/dumb-emacs-ansi: Cannot write: No space left on device
tar: python/share/terminfo/d/dvtm: Cannot write: No space left on device
tar: python/share/terminfo/d/dvtm-256color: Cannot write: No space left on device
tar: python/share/terminfo/d/dw1: Cannot write: No space left on device
tar: python/share/terminfo/d/dw2: Cannot write: No space left on device
tar: python/share/terminfo/d/dw3: Cannot write: No space left on device
tar: python/share/terminfo/d/dw4: Cannot write: No space left on device
tar: python/share/terminfo/d/dwk: Cannot write: No space left on device
tar: python/share/terminfo/e/ecma+color: Cannot write: No space left on device
tar: python/share/terminfo/e/ecma+index: Cannot write: No space left on device
tar: python/share/terminfo/e/ecma+italics: Cannot write: No space left on device
tar: python/share/terminfo/e/ecma+sgr: Cannot write: No space left on device
tar: python/share/terminfo/e/ecma+strikeout: Cannot write: No space left on device
tar: python/share/terminfo/e/elks: Cannot write: No space left on device
tar: python/share/terminfo/e/elks-ansi: Cannot write: No space left on device
tar: python/share/terminfo/e/elks-glasstty: Cannot write: No space left on device
tar: python/share/terminfo/e/elks-vt52: Cannot write: No space left on device
tar: python/share/terminfo/e/emu: Cannot write: No space left on device
tar: python/share/terminfo/e/emu-220: Cannot write: No space left on device
tar: python/share/terminfo/e/emx-base: Cannot write: No space left on device
tar: python/share/terminfo/e/env230: Cannot write: No space left on device
tar: python/share/terminfo/e/ep40: Cannot write: No space left on device
tar: python/share/terminfo/e/ep48: Cannot write: No space left on device
tar: python/share/terminfo/e/ergo4000: Cannot write: No space left on device
tar: python/share/terminfo/e/esprit: Cannot write: No space left on device
tar: python/share/terminfo/e/esprit-am: Cannot write: No space left on device
tar: python/share/terminfo/e/eterm: Cannot write: No space left on device
tar: python/share/terminfo/e/eterm-color: Cannot write: No space left on device
tar: python/share/terminfo/e/ex155: Cannot write: No space left on device
tar: python/share/terminfo/e/excel62: Cannot write: No space left on device
tar: python/share/terminfo/e/excel62-rv: Cannot write: No space left on device
tar: python/share/terminfo/e/excel62-w: Cannot write: No space left on device
tar: python/share/terminfo/f/f100: Cannot write: No space left on device
tar: python/share/terminfo/f/f100-rv: Cannot write: No space left on device
tar: python/share/terminfo/f/f110: Cannot write: No space left on device
tar: python/share/terminfo/f/f110-14: Cannot write: No space left on device
tar: python/share/terminfo/f/f110-14w: Cannot write: No space left on device
tar: python/share/terminfo/f/f110-w: Cannot write: No space left on device
tar: python/share/terminfo/f/f1720: Cannot write: No space left on device
tar: python/share/terminfo/f/f200: Cannot write: No space left on device
tar: python/share/terminfo/f/f200-w: Cannot write: No space left on device
tar: python/share/terminfo/f/f200vi: Cannot write: No space left on device
tar: python/share/terminfo/f/f200vi-w: Cannot write: No space left on device
tar: python/share/terminfo/f/falco: Cannot write: No space left on device
tar: python/share/terminfo/f/falco-p: Cannot write: No space left on device
tar: python/share/terminfo/f/fbterm: Cannot write: No space left on device
tar: python/share/terminfo/f/foot: Cannot write: No space left on device
tar: python/share/terminfo/f/foot+base: Cannot write: No space left on device
tar: python/share/terminfo/f/foot-direct: Cannot write: No space left on device
tar: python/share/terminfo/f/fos: Cannot write: No space left on device
tar: python/share/terminfo/f/fox: Cannot write: No space left on device
tar: python/share/terminfo/g/gator: Cannot write: No space left on device
tar: python/share/terminfo/g/gator-52: Cannot write: No space left on device
tar: python/share/terminfo/g/gator-52t: Cannot write: No space left on device
tar: python/share/terminfo/g/gator-t: Cannot write: No space left on device
tar: python/share/terminfo/g/gigi: Cannot write: No space left on device
tar: python/share/terminfo/g/glasstty: Cannot write: No space left on device
tar: python/share/terminfo/g/gnome: Cannot write: No space left on device
tar: python/share/terminfo/g/gnome+pcfkeys: Cannot write: No space left on device
tar: python/share/terminfo/g/gnome-2007: Cannot write: No space left on device
tar: python/share/terminfo/g/gnome-2008: Cannot write: No space left on device
tar: python/share/terminfo/g/gnome-2012: Cannot write: No space left on device
tar: python/share/terminfo/g/gnome-256color: Cannot write: No space left on device
tar: python/share/terminfo/g/gnome-fc5: Cannot write: No space left on device
tar: python/share/terminfo/g/gnome-rh62: Cannot write: No space left on device
tar: python/share/terminfo/g/gnome-rh72: Cannot write: No space left on device
tar: python/share/terminfo/g/gnome-rh80: Cannot write: No space left on device
tar: python/share/terminfo/g/gnome-rh90: Cannot write: No space left on device
tar: python/share/terminfo/g/go140: Cannot write: No space left on device
tar: python/share/terminfo/g/go140w: Cannot write: No space left on device
tar: python/share/terminfo/g/go225: Cannot write: No space left on device
tar: python/share/terminfo/g/graphos: Cannot write: No space left on device
tar: python/share/terminfo/g/graphos-30: Cannot write: No space left on device
tar: python/share/terminfo/g/gs6300: Cannot write: No space left on device
tar: python/share/terminfo/g/gsi: Cannot write: No space left on device
tar: python/share/terminfo/g/gt40: Cannot write: No space left on device
tar: python/share/terminfo/g/gt42: Cannot write: No space left on device
tar: python/share/terminfo/g/guru: Cannot write: No space left on device
tar: python/share/terminfo/g/guru+rv: Cannot write: No space left on device
tar: python/share/terminfo/g/guru+s: Cannot write: No space left on device
tar: python/share/terminfo/g/guru-24: Cannot write: No space left on device
tar: python/share/terminfo/g/guru-44: Cannot write: No space left on device
tar: python/share/terminfo/g/guru-44-s: Cannot write: No space left on device
tar: python/share/terminfo/g/guru-76: Cannot write: No space left on device
tar: python/share/terminfo/g/guru-76-lp: Cannot write: No space left on device
tar: python/share/terminfo/g/guru-76-s: Cannot write: No space left on device
tar: python/share/terminfo/g/guru-76-w: Cannot write: No space left on device
tar: python/share/terminfo/g/guru-76-w-s: Cannot write: No space left on device
tar: python/share/terminfo/g/guru-76-wm: Cannot write: No space left on device
tar: python/share/terminfo/g/guru-nctxt: Cannot write: No space left on device
tar: python/share/terminfo/g/guru-rv: Cannot write: No space left on device
tar: python/share/terminfo/g/guru-s: Cannot write: No space left on device
tar: python/share/terminfo/h/h19: Cannot write: No space left on device
tar: python/share/terminfo/h/h19-a: Cannot write: No space left on device
tar: python/share/terminfo/h/h19-bs: Cannot write: No space left on device
tar: python/share/terminfo/h/h19-g: Cannot write: No space left on device
tar: python/share/terminfo/h/h19-u: Cannot write: No space left on device
tar: python/share/terminfo/h/h19-us: Cannot write: No space left on device
tar: python/share/terminfo/h/h19k: Cannot write: No space left on device
tar: python/share/terminfo/h/ha8675: Cannot write: No space left on device
tar: python/share/terminfo/h/ha8686: Cannot write: No space left on device
tar: python/share/terminfo/h/hazel: Cannot write: No space left on device
tar: python/share/terminfo/h/hds200: Cannot write: No space left on device
tar: python/share/terminfo/h/hft-c: Cannot write: No space left on device
tar: python/share/terminfo/h/hft-c-old: Cannot write: No space left on device
tar: python/share/terminfo/h/hft-old: Cannot write: No space left on device
tar: python/share/terminfo/h/hirez100: Cannot write: No space left on device
tar: python/share/terminfo/h/hirez100-w: Cannot write: No space left on device
tar: python/share/terminfo/h/hmod1: Cannot write: No space left on device
tar: python/share/terminfo/h/hp+arrows: Cannot write: No space left on device
tar: python/share/terminfo/h/hp+color: Cannot write: No space left on device
tar: python/share/terminfo/h/hp+labels: Cannot write: No space left on device
tar: python/share/terminfo/h/hp+pfk+arrows: Cannot write: No space left on device
tar: python/share/terminfo/h/hp+pfk+cr: Cannot write: No space left on device
tar: python/share/terminfo/h/hp+pfk-cr: Cannot write: No space left on device
tar: python/share/terminfo/h/hp+printer: Cannot write: No space left on device
tar: python/share/terminfo/h/hp110: Cannot write: No space left on device
tar: python/share/terminfo/h/hp150: Cannot write: No space left on device
tar: python/share/terminfo/h/hp2: Cannot write: No space left on device
tar: python/share/terminfo/h/hp236: Cannot write: No space left on device
tar: python/share/terminfo/h/hp2382a: Cannot write: No space left on device
tar: python/share/terminfo/h/hp2392: Cannot write: No space left on device
tar: python/share/terminfo/h/hp2397a: Cannot write: No space left on device
tar: python/share/terminfo/h/hp2621: Cannot write: No space left on device
tar: python/share/terminfo/h/hp2621-48: Cannot write: No space left on device
tar: python/share/terminfo/h/hp2621-a: Cannot write: No space left on device
tar: python/share/terminfo/h/hp2621-ba: Cannot write: No space left on device
tar: python/share/terminfo/h/hp2621-fl: Cannot write: No space left on device
tar: python/share/terminfo/h/hp2621-k45: Cannot write: No space left on device
tar: python/share/terminfo/h/hp2621-nl: Cannot write: No space left on device
tar: python/share/terminfo/h/hp2621-nt: Cannot write: No space left on device
tar: python/share/terminfo/h/hp2621b: Cannot write: No space left on device
tar: python/share/terminfo/h/hp2621b-kx: Cannot write: No space left on device
tar: python/share/terminfo/h/hp2621b-kx-p: Cannot write: No space left on device
tar: python/share/terminfo/h/hp2621b-p: Cannot write: No space left on device
tar: python/share/terminfo/h/hp2621p: Cannot write: No space left on device
tar: python/share/terminfo/h/hp2621p-a: Cannot write: No space left on device
tar: python/share/terminfo/h/hp2622: Cannot write: No space left on device
tar: python/share/terminfo/h/hp2623: Cannot write: No space left on device
tar: python/share/terminfo/h/hp2624: Cannot write: No space left on device
tar: python/share/terminfo/h/hp2624-10p: Cannot write: No space left on device
tar: python/share/terminfo/h/hp2624b-10p-p: Cannot write: No space left on device
tar: python/share/terminfo/h/hp2624b-p: Cannot write: No space left on device
tar: python/share/terminfo/h/hp2626: Cannot write: No space left on device
tar: python/share/terminfo/h/hp2626-12: Cannot write: No space left on device
tar: python/share/terminfo/h/hp2626-12-s: Cannot write: No space left on device
tar: python/share/terminfo/h/hp2626-12x40: Cannot write: No space left on device
tar: python/share/terminfo/h/hp2626-ns: Cannot write: No space left on device
tar: python/share/terminfo/h/hp2626-s: Cannot write: No space left on device
tar: python/share/terminfo/h/hp2626-x40: Cannot write: No space left on device
tar: python/share/terminfo/h/hp2627a: Cannot write: No space left on device
tar: python/share/terminfo/h/hp2627a-rev: Cannot write: No space left on device
tar: python/share/terminfo/h/hp2627c: Cannot write: No space left on device
tar: python/share/terminfo/h/hp262x: Cannot write: No space left on device
tar: python/share/terminfo/h/hp2640a: Cannot write: No space left on device
tar: python/share/terminfo/h/hp2640b: Cannot write: No space left on device
tar: python/share/terminfo/h/hp2641a: Cannot write: No space left on device
tar: python/share/terminfo/h/hp2645: Cannot write: No space left on device
tar: python/share/terminfo/h/hp2648: Cannot write: No space left on device
tar: python/share/terminfo/h/hp300h: Cannot write: No space left on device
tar: python/share/terminfo/h/hp700-wy: Cannot write: No space left on device
tar: python/share/terminfo/h/hp70092: Cannot write: No space left on device
tar: python/share/terminfo/h/hp9837: Cannot write: No space left on device
tar: python/share/terminfo/h/hp9845: Cannot write: No space left on device
tar: python/share/terminfo/h/hp98550: Cannot write: No space left on device
tar: python/share/terminfo/h/hp98550-color: Cannot write: No space left on device
tar: python/share/terminfo/h/hpansi: Cannot write: No space left on device
tar: python/share/terminfo/h/hpex: Cannot write: No space left on device
tar: python/share/terminfo/h/hpgeneric: Cannot write: No space left on device
tar: python/share/terminfo/h/hpsub: Cannot write: No space left on device
tar: python/share/terminfo/h/hpterm: Cannot write: No space left on device
tar: python/share/terminfo/h/hpterm-color: Cannot write: No space left on device
tar: python/share/terminfo/h/hpterm-color2: Cannot write: No space left on device
tar: python/share/terminfo/h/hterm: Cannot write: No space left on device
tar: python/share/terminfo/h/hterm-256color: Cannot write: No space left on device
tar: python/share/terminfo/h/hurd: Cannot write: No space left on device
tar: python/share/terminfo/h/hz1000: Cannot write: No space left on device
tar: python/share/terminfo/h/hz1420: Cannot write: No space left on device
tar: python/share/terminfo/h/hz1500: Cannot write: No space left on device
tar: python/share/terminfo/h/hz1510: Cannot write: No space left on device
tar: python/share/terminfo/h/hz1520: Cannot write: No space left on device
tar: python/share/terminfo/h/hz1520-noesc: Cannot write: No space left on device
tar: python/share/terminfo/h/hz1552: Cannot write: No space left on device
tar: python/share/terminfo/h/hz1552-rv: Cannot write: No space left on device
tar: python/share/terminfo/h/hz2000: Cannot write: No space left on device
tar: python/share/terminfo/i/i100: Cannot write: No space left on device
tar: python/share/terminfo/i/i400: Cannot write: No space left on device
tar: python/share/terminfo/i/iTerm.app: Cannot write: No space left on device
tar: python/share/terminfo/i/iTerm2.app: Cannot write: No space left on device
tar: python/share/terminfo/i/ibcs2: Cannot write: No space left on device
tar: python/share/terminfo/i/ibm+16color: Cannot write: No space left on device
tar: python/share/terminfo/i/ibm+color: Cannot write: No space left on device
tar: python/share/terminfo/i/ibm-apl: Cannot write: No space left on device
tar: python/share/terminfo/i/ibm-pc: Cannot write: No space left on device
tar: python/share/terminfo/i/ibm-system1: Cannot write: No space left on device
tar: python/share/terminfo/i/ibm3101: Cannot write: No space left on device
tar: python/share/terminfo/i/ibm3151: Cannot write: No space left on device
tar: python/share/terminfo/i/ibm3161: Cannot write: No space left on device
tar: python/share/terminfo/i/ibm3161-C: Cannot write: No space left on device
tar: python/share/terminfo/i/ibm3162: Cannot write: No space left on device
tar: python/share/terminfo/i/ibm3164: Cannot write: No space left on device
tar: python/share/terminfo/i/ibm327x: Cannot write: No space left on device
tar: python/share/terminfo/i/ibm5081: Cannot write: No space left on device
tar: python/share/terminfo/i/ibm5081-c: Cannot write: No space left on device
tar: python/share/terminfo/i/ibm5151: Cannot write: No space left on device
tar: python/share/terminfo/i/ibm5154: Cannot write: No space left on device
tar: python/share/terminfo/i/ibm6153: Cannot write: No space left on device
tar: python/share/terminfo/i/ibm6153-40: Cannot write: No space left on device
tar: python/share/terminfo/i/ibm6153-90: Cannot write: No space left on device
tar: python/share/terminfo/i/ibm6154: Cannot write: No space left on device
tar: python/share/terminfo/i/ibm6155: Cannot write: No space left on device
tar: python/share/terminfo/i/ibm8503: Cannot write: No space left on device
tar: python/share/terminfo/i/ibm8512: Cannot write: No space left on device
tar: python/share/terminfo/i/ibm8514: Cannot write: No space left on device
tar: python/share/terminfo/i/ibm8514-c: Cannot write: No space left on device
tar: python/share/terminfo/i/ibmaed: Cannot write: No space left on device
tar: python/share/terminfo/i/ibmapa8c: Cannot write: No space left on device
tar: python/share/terminfo/i/ibmapa8c-c: Cannot write: No space left on device
tar: python/share/terminfo/i/ibmega: Cannot write: No space left on device
tar: python/share/terminfo/i/ibmega-c: Cannot write: No space left on device
tar: python/share/terminfo/i/ibmmono: Cannot write: No space left on device
tar: python/share/terminfo/i/ibmpc: Cannot write: No space left on device
tar: python/share/terminfo/i/ibmpc3: Cannot write: No space left on device
tar: python/share/terminfo/i/ibmpcx: Cannot write: No space left on device
tar: python/share/terminfo/i/ibmvga: Cannot write: No space left on device
tar: python/share/terminfo/i/ibmvga-c: Cannot write: No space left on device
tar: python/share/terminfo/i/icl6404: Cannot write: No space left on device
tar: python/share/terminfo/i/icl6404-w: Cannot write: No space left on device
tar: python/share/terminfo/i/ifmr: Cannot write: No space left on device
tar: python/share/terminfo/i/ims-ansi: Cannot write: No space left on device
tar: python/share/terminfo/i/ims950: Cannot write: No space left on device
tar: python/share/terminfo/i/ims950-b: Cannot write: No space left on device
tar: python/share/terminfo/i/ims950-rv: Cannot write: No space left on device
tar: python/share/terminfo/i/infoton: Cannot write: No space left on device
tar: python/share/terminfo/i/infoton2: Cannot write: No space left on device
tar: python/share/terminfo/i/interix: Cannot write: No space left on device
tar: python/share/terminfo/i/interix-nti: Cannot write: No space left on device
tar: python/share/terminfo/i/intertube: Cannot write: No space left on device
tar: python/share/terminfo/i/intertube2: Cannot write: No space left on device
tar: python/share/terminfo/i/intext: Cannot write: No space left on device
tar: python/share/terminfo/i/intext2: Cannot write: No space left on device
tar: python/share/terminfo/i/iris-ansi: Cannot write: No space left on device
tar: python/share/terminfo/i/iris-ansi-ap: Cannot write: No space left on device
tar: python/share/terminfo/i/iris-color: Cannot write: No space left on device
tar: python/share/terminfo/i/iterm2-direct: Cannot write: No space left on device
tar: python/share/terminfo/j/jaixterm: Cannot write: No space left on device
tar: python/share/terminfo/j/jaixterm-m: Cannot write: No space left on device
tar: python/share/terminfo/j/jfbterm: Cannot write: No space left on device
tar: python/share/terminfo/k/kaypro: Cannot write: No space left on device
tar: python/share/terminfo/k/kermit: Cannot write: No space left on device
tar: python/share/terminfo/k/kermit-am: Cannot write: No space left on device
tar: python/share/terminfo/k/kitty: Cannot write: No space left on device
tar: python/share/terminfo/k/kitty+common: Cannot write: No space left on device
tar: python/share/terminfo/k/kitty+setal: Cannot write: No space left on device
tar: python/share/terminfo/k/kitty-direct: Cannot write: No space left on device
tar: python/share/terminfo/k/klone+acs: Cannot write: No space left on device
tar: python/share/terminfo/k/klone+color: Cannot write: No space left on device
tar: python/share/terminfo/k/klone+koi8acs: Cannot write: No space left on device
tar: python/share/terminfo/k/klone+sgr: Cannot write: No space left on device
tar: python/share/terminfo/k/klone+sgr-dumb: Cannot write: No space left on device
tar: python/share/terminfo/k/klone+sgr8: Cannot write: No space left on device
tar: python/share/terminfo/k/kon: Cannot write: No space left on device
tar: python/share/terminfo/k/konsole: Cannot write: No space left on device
tar: python/share/terminfo/k/konsole+pcfkeys: Cannot write: No space left on device
tar: python/share/terminfo/k/konsole-16color: Cannot write: No space left on device
tar: python/share/terminfo/k/konsole-256color: Cannot write: No space left on device
tar: python/share/terminfo/k/konsole-base: Cannot write: No space left on device
tar: python/share/terminfo/k/konsole-direct: Cannot write: No space left on device
tar: python/share/terminfo/k/konsole-linux: Cannot write: No space left on device
tar: python/share/terminfo/k/konsole-solaris: Cannot write: No space left on device
tar: python/share/terminfo/k/konsole-vt100: Cannot write: No space left on device
tar: python/share/terminfo/k/konsole-vt420pc: Cannot write: No space left on device
tar: python/share/terminfo/k/konsole-xf3x: Cannot write: No space left on device
tar: python/share/terminfo/k/konsole-xf4x: Cannot write: No space left on device
tar: python/share/terminfo/k/kt7: Cannot write: No space left on device
tar: python/share/terminfo/k/kt7ix: Cannot write: No space left on device
tar: python/share/terminfo/k/kterm: Cannot write: No space left on device
tar: python/share/terminfo/k/kterm-color: Cannot write: No space left on device
tar: python/share/terminfo/k/kvt: Cannot write: No space left on device
tar: python/share/terminfo/l/lft: Cannot write: No space left on device
tar: python/share/terminfo/l/linux: Cannot write: No space left on device
tar: python/share/terminfo/l/linux+decid: Cannot write: No space left on device
tar: python/share/terminfo/l/linux+kbs: Cannot write: No space left on device
tar: python/share/terminfo/l/linux+sfkeys: Cannot write: No space left on device
tar: python/share/terminfo/l/linux-16color: Cannot write: No space left on device
tar: python/share/terminfo/l/linux-basic: Cannot write: No space left on device
tar: python/share/terminfo/l/linux-c: Cannot write: No space left on device
tar: python/share/terminfo/l/linux-c-nc: Cannot write: No space left on device
tar: python/share/terminfo/l/linux-koi8: Cannot write: No space left on device
tar: python/share/terminfo/l/linux-koi8r: Cannot write: No space left on device
tar: python/share/terminfo/l/linux-lat: Cannot write: No space left on device
tar: python/share/terminfo/l/linux-m: Cannot write: No space left on device
tar: python/share/terminfo/l/linux-m1: Cannot write: No space left on device
tar: python/share/terminfo/l/linux-m1b: Cannot write: No space left on device
tar: python/share/terminfo/l/linux-m2: Cannot write: No space left on device
tar: python/share/terminfo/l/linux-nic: Cannot write: No space left on device
tar: python/share/terminfo/l/linux-s: Cannot write: No space left on device
tar: python/share/terminfo/l/linux-vt: Cannot write: No space left on device
tar: python/share/terminfo/l/linux2.2: Cannot write: No space left on device
tar: python/share/terminfo/l/linux2.6: Cannot write: No space left on device
tar: python/share/terminfo/l/linux2.6.26: Cannot write: No space left on device
tar: python/share/terminfo/l/linux3.0: Cannot write: No space left on device
tar: python/share/terminfo/l/lisa: Cannot write: No space left on device
tar: python/share/terminfo/l/lisaterm: Cannot write: No space left on device
tar: python/share/terminfo/l/lisaterm-w: Cannot write: No space left on device
tar: python/share/terminfo/l/liswb: Cannot write: No space left on device
tar: python/share/terminfo/l/ln03: Cannot write: No space left on device
tar: python/share/terminfo/l/ln03-w: Cannot write: No space left on device
tar: python/share/terminfo/l/lpr: Cannot write: No space left on device
tar: python/share/terminfo/l/luna: Cannot write: No space left on device
tar: python/share/terminfo/m/m2-nam: Cannot write: No space left on device
tar: python/share/terminfo/m/mac: Cannot write: No space left on device
tar: python/share/terminfo/m/mac-w: Cannot write: No space left on device
tar: python/share/terminfo/m/mach: Cannot write: No space left on device
tar: python/share/terminfo/m/mach-bold: Cannot write: No space left on device
tar: python/share/terminfo/m/mach-color: Cannot write: No space left on device
tar: python/share/terminfo/m/mach-gnu: Cannot write: No space left on device
tar: python/share/terminfo/m/mach-gnu-color: Cannot write: No space left on device
tar: python/share/terminfo/m/mai: Cannot write: No space left on device
tar: python/share/terminfo/m/masscomp: Cannot write: No space left on device
tar: python/share/terminfo/m/masscomp1: Cannot write: No space left on device
tar: python/share/terminfo/m/masscomp2: Cannot write: No space left on device
tar: python/share/terminfo/m/megatek: Cannot write: No space left on device
tar: python/share/terminfo/m/memhp: Cannot write: No space left on device
tar: python/share/terminfo/m/mgr: Cannot write: No space left on device
tar: python/share/terminfo/m/mgr-linux: Cannot write: No space left on device
tar: python/share/terminfo/m/mgr-sun: Cannot write: No space left on device
tar: python/share/terminfo/m/mgt: Cannot write: No space left on device
tar: python/share/terminfo/m/mgterm: Cannot write: No space left on device
tar: python/share/terminfo/m/microb: Cannot write: No space left on device
tar: python/share/terminfo/m/mime: Cannot write: No space left on device
tar: python/share/terminfo/m/mime-fb: Cannot write: No space left on device
tar: python/share/terminfo/m/mime-hb: Cannot write: No space left on device
tar: python/share/terminfo/m/mime2a: Cannot write: No space left on device
tar: python/share/terminfo/m/mime2a-s: Cannot write: No space left on device
tar: python/share/terminfo/m/mime314: Cannot write: No space left on device
tar: python/share/terminfo/m/mime3a: Cannot write: No space left on device
tar: python/share/terminfo/m/mime3ax: Cannot write: No space left on device
tar: python/share/terminfo/m/minitel1: Cannot write: No space left on device
tar: python/share/terminfo/m/minitel1-nb: Cannot write: No space left on device
tar: python/share/terminfo/m/minitel12-80: Cannot write: No space left on device
tar: python/share/terminfo/m/minitel1b: Cannot write: No space left on device
tar: python/share/terminfo/m/minitel1b-80: Cannot write: No space left on device
tar: python/share/terminfo/m/minitel1b-nb: Cannot write: No space left on device
tar: python/share/terminfo/m/minitel2-80: Cannot write: No space left on device
tar: python/share/terminfo/m/minix: Cannot write: No space left on device
tar: python/share/terminfo/m/minix-1.7: Cannot write: No space left on device
tar: python/share/terminfo/m/minix-3.0: Cannot write: No space left on device
tar: python/share/terminfo/m/minix-old: Cannot write: No space left on device
tar: python/share/terminfo/m/minix-old-am: Cannot write: No space left on device
tar: python/share/terminfo/m/mintty: Cannot write: No space left on device
tar: python/share/terminfo/m/mintty+common: Cannot write: No space left on device
tar: python/share/terminfo/m/mintty-direct: Cannot write: No space left on device
tar: python/share/terminfo/m/mlterm: Cannot write: No space left on device
tar: python/share/terminfo/m/mlterm+pcfkeys: Cannot write: No space left on device
tar: python/share/terminfo/m/mlterm-256color: Cannot write: No space left on device
tar: python/share/terminfo/m/mlterm-direct: Cannot write: No space left on device
tar: python/share/terminfo/m/mlterm2: Cannot write: No space left on device
tar: python/share/terminfo/m/mlterm3: Cannot write: No space left on device
tar: python/share/terminfo/m/mm340: Cannot write: No space left on device
tar: python/share/terminfo/m/modgraph: Cannot write: No space left on device
tar: python/share/terminfo/m/modgraph2: Cannot write: No space left on device
tar: python/share/terminfo/m/modgraph48: Cannot write: No space left on device
tar: python/share/terminfo/m/mono-emx: Cannot write: No space left on device
tar: python/share/terminfo/m/morphos: Cannot write: No space left on device
tar: python/share/terminfo/m/mosh: Cannot write: No space left on device
tar: python/share/terminfo/m/mosh-256color: Cannot write: No space left on device
tar: python/share/terminfo/m/mostlike: Cannot write: No space left on device
tar: python/share/terminfo/m/mrxvt: Cannot write: No space left on device
tar: python/share/terminfo/m/mrxvt-256color: Cannot write: No space left on device
tar: python/share/terminfo/m/ms-terminal: Cannot write: No space left on device
tar: python/share/terminfo/m/ms-vt-utf8: Cannot write: No space left on device
tar: python/share/terminfo/m/ms-vt100: Cannot write: No space left on device
tar: python/share/terminfo/m/ms-vt100+: Cannot write: No space left on device
tar: python/share/terminfo/m/ms-vt100-16color: Cannot write: No space left on device
tar: python/share/terminfo/m/ms-vt100-color: Cannot write: No space left on device
tar: python/share/terminfo/m/msk227: Cannot write: No space left on device
tar: python/share/terminfo/m/msk22714: Cannot write: No space left on device
tar: python/share/terminfo/m/msk227am: Cannot write: No space left on device
tar: python/share/terminfo/m/mt4520-rv: Cannot write: No space left on device
tar: python/share/terminfo/m/mt70: Cannot write: No space left on device
tar: python/share/terminfo/m/mterm: Cannot write: No space left on device
tar: python/share/terminfo/m/mterm-ansi: Cannot write: No space left on device
tar: python/share/terminfo/m/mvterm: Cannot write: No space left on device
tar: python/share/terminfo/n/nansi.sys: Cannot write: No space left on device
tar: python/share/terminfo/n/nansi.sysk: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr160vppp: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr160vpwpp: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr160vt100an: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr160vt100pp: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr160vt100wan: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr160vt100wpp: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr160vt200an: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr160vt200pp: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr160vt200wan: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr160vt200wpp: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr160vt300an: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr160vt300pp: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr160vt300wan: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr160vt300wpp: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr160wy50+pp: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr160wy50+wpp: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr160wy60pp: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr160wy60wpp: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr260intan: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr260intpp: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr260intwan: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr260intwpp: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr260vp+sl: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr260vppp: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr260vpwpp: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr260vt+sl: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr260vt100an: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr260vt100pp: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr260vt100wan: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr260vt100wpp: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr260vt200an: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr260vt200pp: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr260vt200wan: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr260vt200wpp: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr260vt300an: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr260vt300pp: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr260vt300wan: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr260vt300wpp: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr260wy325pp: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr260wy325wpp: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr260wy350pp: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr260wy350wpp: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr260wy50+pp: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr260wy50+wpp: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr260wy60pp: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr260wy60wpp: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr7900i: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr7900iv: Cannot write: No space left on device
tar: python/share/terminfo/n/ncr7901: Cannot write: No space left on device
tar: python/share/terminfo/n/ncrvt100an: Cannot write: No space left on device
tar: python/share/terminfo/n/ncrvt100wan: Cannot write: No space left on device
tar: python/share/terminfo/n/ncsa: Cannot write: No space left on device
tar: python/share/terminfo/n/ncsa-m: Cannot write: No space left on device
tar: python/share/terminfo/n/ncsa-m-ns: Cannot write: No space left on device
tar: python/share/terminfo/n/ncsa-ns: Cannot write: No space left on device
tar: python/share/terminfo/n/ncsa-vt220: Cannot write: No space left on device
tar: python/share/terminfo/n/ndr9500: Cannot write: No space left on device
tar: python/share/terminfo/n/ndr9500-25: Cannot write: No space left on device
tar: python/share/terminfo/n/ndr9500-25-mc: Cannot write: No space left on device
tar: python/share/terminfo/n/ndr9500-25-mc-nl: Cannot write: No space left on device
tar: python/share/terminfo/n/ndr9500-25-nl: Cannot write: No space left on device
tar: python/share/terminfo/n/ndr9500-mc: Cannot write: No space left on device
tar: python/share/terminfo/n/ndr9500-mc-nl: Cannot write: No space left on device
tar: python/share/terminfo/n/ndr9500-nl: Cannot write: No space left on device
tar: python/share/terminfo/n/nec5520: Cannot write: No space left on device
tar: python/share/terminfo/n/netbsd6: Cannot write: No space left on device
tar: python/share/terminfo/n/newhp: Cannot write: No space left on device
tar: python/share/terminfo/n/newhpkeyboard: Cannot write: No space left on device
tar: python/share/terminfo/n/news-29: Cannot write: No space left on device
tar: python/share/terminfo/n/news-29-euc: Cannot write: No space left on device
tar: python/share/terminfo/n/news-29-sjis: Cannot write: No space left on device
tar: python/share/terminfo/n/news-33: Cannot write: No space left on device
tar: python/share/terminfo/n/news-33-euc: Cannot write: No space left on device
tar: python/share/terminfo/n/news-33-sjis: Cannot write: No space left on device
tar: python/share/terminfo/n/news-42: Cannot write: No space left on device
tar: python/share/terminfo/n/news-42-euc: Cannot write: No space left on device
tar: python/share/terminfo/n/news-42-sjis: Cannot write: No space left on device
tar: python/share/terminfo/n/news-old-unk: Cannot write: No space left on device
tar: python/share/terminfo/n/news-unk: Cannot write: No space left on device
tar: python/share/terminfo/n/news28: Cannot write: No space left on device
tar: python/share/terminfo/n/news29: Cannot write: No space left on device
tar: python/share/terminfo/n/next: Cannot write: No space left on device
tar: python/share/terminfo/n/nextshell: Cannot write: No space left on device
tar: python/share/terminfo/n/no+brackets: Cannot write: No space left on device
tar: python/share/terminfo/n/northstar: Cannot write: No space left on device
tar: python/share/terminfo/n/nsterm: Cannot write: No space left on device
tar: python/share/terminfo/n/nsterm+7: Cannot write: No space left on device
tar: python/share/terminfo/n/nsterm+acs: Cannot write: No space left on device
tar: python/share/terminfo/n/nsterm+c: Cannot write: No space left on device
tar: python/share/terminfo/n/nsterm+c41: Cannot write: No space left on device
tar: python/share/terminfo/n/nsterm+mac: Cannot write: No space left on device
tar: python/share/terminfo/n/nsterm+s: Cannot write: No space left on device
tar: python/share/terminfo/n/nsterm-16color: Cannot write: No space left on device
tar: python/share/terminfo/n/nsterm-7: Cannot write: No space left on device
tar: python/share/terminfo/n/nsterm-7-c: Cannot write: No space left on device
tar: python/share/terminfo/n/nsterm-acs: Cannot write: No space left on device
tar: python/share/terminfo/n/nsterm-bce: Cannot write: No space left on device
tar: python/share/terminfo/n/nsterm-build309: Cannot write: No space left on device
tar: python/share/terminfo/n/nsterm-build326: Cannot write: No space left on device
tar: python/share/terminfo/n/nsterm-build343: Cannot write: No space left on device
tar: python/share/terminfo/n/nsterm-build361: Cannot write: No space left on device
tar: python/share/terminfo/n/nsterm-build400: Cannot write: No space left on device
tar: python/share/terminfo/n/nsterm-build440: Cannot write: No space left on device
tar: python/share/terminfo/n/nsterm-c: Cannot write: No space left on device
tar: python/share/terminfo/n/nsterm-c-acs: Cannot write: No space left on device
tar: python/share/terminfo/n/nsterm-c-s: Cannot write: No space left on device
tar: python/share/terminfo/n/nsterm-c-s-7: Cannot write: No space left on device
tar: python/share/terminfo/n/nsterm-c-s-acs: Cannot write: No space left on device
tar: python/share/terminfo/n/nsterm-direct: Cannot write: No space left on device
tar: python/share/terminfo/n/nsterm-m: Cannot write: No space left on device
tar: python/share/terminfo/n/nsterm-m-7: Cannot write: No space left on device
tar: python/share/terminfo/n/nsterm-m-acs: Cannot write: No space left on device
tar: python/share/terminfo/n/nsterm-m-s: Cannot write: No space left on device
tar: python/share/terminfo/n/nsterm-m-s-7: Cannot write: No space left on device
tar: python/share/terminfo/n/nsterm-m-s-acs: Cannot write: No space left on device
tar: python/share/terminfo/n/nsterm-old: Cannot write: No space left on device
tar: python/share/terminfo/n/nsterm-s: Cannot write: No space left on device
tar: python/share/terminfo/n/nsterm-s-7: Cannot write: No space left on device
tar: python/share/terminfo/n/nsterm-s-acs: Cannot write: No space left on device
tar: python/share/terminfo/n/nwp511: Cannot write: No space left on device
tar: python/share/terminfo/n/nwp512: Cannot write: No space left on device
tar: python/share/terminfo/n/nwp512-a: Cannot write: No space left on device
tar: python/share/terminfo/n/nwp513: Cannot write: No space left on device
tar: python/share/terminfo/n/nwp513-a: Cannot write: No space left on device
tar: python/share/terminfo/n/nwp517: Cannot write: No space left on device
tar: python/share/terminfo/n/nwp517-w: Cannot write: No space left on device
tar: python/share/terminfo/o/oblit: Cannot write: No space left on device
tar: python/share/terminfo/o/oc100: Cannot write: No space left on device
tar: python/share/terminfo/o/ofcons: Cannot write: No space left on device
tar: python/share/terminfo/o/oldpc3: Cannot write: No space left on device
tar: python/share/terminfo/o/oldsun: Cannot write: No space left on device
tar: python/share/terminfo/o/oldxterm+sm+1006: Cannot write: No space left on device
tar: python/share/terminfo/o/omron: Cannot write: No space left on device
tar: python/share/terminfo/o/opennt-100: Cannot write: No space left on device
tar: python/share/terminfo/o/opennt-100-nti: Cannot write: No space left on device
tar: python/share/terminfo/o/opennt-35: Cannot write: No space left on device
tar: python/share/terminfo/o/opennt-35-nti: Cannot write: No space left on device
tar: python/share/terminfo/o/opennt-35-w: Cannot write: No space left on device
tar: python/share/terminfo/o/opennt-50: Cannot write: No space left on device
tar: python/share/terminfo/o/opennt-50-nti: Cannot write: No space left on device
tar: python/share/terminfo/o/opennt-50-w: Cannot write: No space left on device
tar: python/share/terminfo/o/opennt-60: Cannot write: No space left on device
tar: python/share/terminfo/o/opennt-60-nti: Cannot write: No space left on device
tar: python/share/terminfo/o/opennt-60-w: Cannot write: No space left on device
tar: python/share/terminfo/o/opennt-w: Cannot write: No space left on device
tar: python/share/terminfo/o/opennt-w-vt: Cannot write: No space left on device
tar: python/share/terminfo/o/opus3n1+: Cannot write: No space left on device
tar: python/share/terminfo/o/origpc3: Cannot write: No space left on device
tar: python/share/terminfo/o/osborne: Cannot write: No space left on device
tar: python/share/terminfo/o/osborne-w: Cannot write: No space left on device
tar: python/share/terminfo/o/osexec: Cannot write: No space left on device
tar: python/share/terminfo/o/otek4112: Cannot write: No space left on device
tar: python/share/terminfo/o/otek4115: Cannot write: No space left on device
tar: python/share/terminfo/o/owl: Cannot write: No space left on device
tar: python/share/terminfo/p/p19: Cannot write: No space left on device
tar: python/share/terminfo/p/p8gl: Cannot write: No space left on device
tar: python/share/terminfo/p/pc-coherent: Cannot write: No space left on device
tar: python/share/terminfo/p/pc-minix: Cannot write: No space left on device
tar: python/share/terminfo/p/pc-venix: Cannot write: No space left on device
tar: python/share/terminfo/p/pc3: Cannot write: No space left on device
tar: python/share/terminfo/p/pc6300plus: Cannot write: No space left on device
tar: python/share/terminfo/p/pcansi: Cannot write: No space left on device
tar: python/share/terminfo/p/pcansi-25: Cannot write: No space left on device
tar: python/share/terminfo/p/pcansi-25-m: Cannot write: No space left on device
tar: python/share/terminfo/p/pcansi-33: Cannot write: No space left on device
tar: python/share/terminfo/p/pcansi-33-m: Cannot write: No space left on device
tar: python/share/terminfo/p/pcansi-43: Cannot write: No space left on device
tar: python/share/terminfo/p/pcansi-43-m: Cannot write: No space left on device
tar: python/share/terminfo/p/pcansi-m: Cannot write: No space left on device
tar: python/share/terminfo/p/pccon: Cannot write: No space left on device
tar: python/share/terminfo/p/pccon+base: Cannot write: No space left on device
tar: python/share/terminfo/p/pccon+colors: Cannot write: No space left on device
tar: python/share/terminfo/p/pccon+keys: Cannot write: No space left on device
tar: python/share/terminfo/p/pccon+sgr+acs: Cannot write: No space left on device
tar: python/share/terminfo/p/pccon+sgr+acs0: Cannot write: No space left on device
tar: python/share/terminfo/p/pccon-m: Cannot write: No space left on device
tar: python/share/terminfo/p/pccon0: Cannot write: No space left on device
tar: python/share/terminfo/p/pccon0-m: Cannot write: No space left on device
tar: python/share/terminfo/p/pccons: Cannot write: No space left on device
tar: python/share/terminfo/p/pcix: Cannot write: No space left on device
tar: python/share/terminfo/p/pckermit: Cannot write: No space left on device
tar: python/share/terminfo/p/pckermit120: Cannot write: No space left on device
tar: python/share/terminfo/p/pcmw: Cannot write: No space left on device
tar: python/share/terminfo/p/pcplot: Cannot write: No space left on device
tar: python/share/terminfo/p/pcvt25: Cannot write: No space left on device
tar: python/share/terminfo/p/pcvt25-color: Cannot write: No space left on device
tar: python/share/terminfo/p/pcvt25w: Cannot write: No space left on device
tar: python/share/terminfo/p/pcvt28: Cannot write: No space left on device
tar: python/share/terminfo/p/pcvt28w: Cannot write: No space left on device
tar: python/share/terminfo/p/pcvt35: Cannot write: No space left on device
tar: python/share/terminfo/p/pcvt35w: Cannot write: No space left on device
tar: python/share/terminfo/p/pcvt40: Cannot write: No space left on device
tar: python/share/terminfo/p/pcvt40w: Cannot write: No space left on device
tar: python/share/terminfo/p/pcvt43: Cannot write: No space left on device
tar: python/share/terminfo/p/pcvt43w: Cannot write: No space left on device
tar: python/share/terminfo/p/pcvt50: Cannot write: No space left on device
tar: python/share/terminfo/p/pcvt50w: Cannot write: No space left on device
tar: python/share/terminfo/p/pcvtXX: Cannot write: No space left on device
tar: python/share/terminfo/p/pe1251: Cannot write: No space left on device
tar: python/share/terminfo/p/pe7000c: Cannot write: No space left on device
tar: python/share/terminfo/p/pe7000m: Cannot write: No space left on device
tar: python/share/terminfo/p/pilot: Cannot write: No space left on device
tar: python/share/terminfo/p/pmcons: Cannot write: No space left on device
tar: python/share/terminfo/p/prism12: Cannot write: No space left on device
tar: python/share/terminfo/p/prism12-m: Cannot write: No space left on device
tar: python/share/terminfo/p/prism12-m-w: Cannot write: No space left on device
tar: python/share/terminfo/p/prism12-w: Cannot write: No space left on device
tar: python/share/terminfo/p/prism14: Cannot write: No space left on device
tar: python/share/terminfo/p/prism14-m: Cannot write: No space left on device
tar: python/share/terminfo/p/prism14-m-w: Cannot write: No space left on device
tar: python/share/terminfo/p/prism14-w: Cannot write: No space left on device
tar: python/share/terminfo/p/prism2: Cannot write: No space left on device
tar: python/share/terminfo/p/prism4: Cannot write: No space left on device
tar: python/share/terminfo/p/prism5: Cannot write: No space left on device
tar: python/share/terminfo/p/prism7: Cannot write: No space left on device
tar: python/share/terminfo/p/prism8: Cannot write: No space left on device
tar: python/share/terminfo/p/prism8-w: Cannot write: No space left on device
tar: python/share/terminfo/p/prism9: Cannot write: No space left on device
tar: python/share/terminfo/p/prism9-8: Cannot write: No space left on device
tar: python/share/terminfo/p/prism9-8-w: Cannot write: No space left on device
tar: python/share/terminfo/p/prism9-w: Cannot write: No space left on device
tar: python/share/terminfo/p/pro350: Cannot write: No space left on device
tar: python/share/terminfo/p/ps300: Cannot write: No space left on device
tar: python/share/terminfo/p/psterm: Cannot write: No space left on device
tar: python/share/terminfo/p/psterm-80x24: Cannot write: No space left on device
tar: python/share/terminfo/p/psterm-90x28: Cannot write: No space left on device
tar: python/share/terminfo/p/psterm-96x48: Cannot write: No space left on device
tar: python/share/terminfo/p/psterm-fast: Cannot write: No space left on device
tar: python/share/terminfo/p/pt100: Cannot write: No space left on device
tar: python/share/terminfo/p/pt100w: Cannot write: No space left on device
tar: python/share/terminfo/p/pt210: Cannot write: No space left on device
tar: python/share/terminfo/p/pt250: Cannot write: No space left on device
tar: python/share/terminfo/p/pt250w: Cannot write: No space left on device
tar: python/share/terminfo/p/pty: Cannot write: No space left on device
tar: python/share/terminfo/p/putty: Cannot write: No space left on device
tar: python/share/terminfo/p/putty+cursor: Cannot write: No space left on device
tar: python/share/terminfo/p/putty+fnkeys: Cannot write: No space left on device
tar: python/share/terminfo/p/putty+fnkeys+esc: Cannot write: No space left on device
tar: python/share/terminfo/p/putty+fnkeys+linux: Cannot write: No space left on device
tar: python/share/terminfo/p/putty+fnkeys+sco: Cannot write: No space left on device
tar: python/share/terminfo/p/putty+fnkeys+vt100: Cannot write: No space left on device
tar: python/share/terminfo/p/putty+fnkeys+vt400: Cannot write: No space left on device
tar: python/share/terminfo/p/putty+fnkeys+xterm: Cannot write: No space left on device
tar: python/share/terminfo/p/putty+keypad: Cannot write: No space left on device
tar: python/share/terminfo/p/putty+screen: Cannot write: No space left on device
tar: python/share/terminfo/p/putty-256color: Cannot write: No space left on device
tar: python/share/terminfo/p/putty-m1: Cannot write: No space left on device
tar: python/share/terminfo/p/putty-m1b: Cannot write: No space left on device
tar: python/share/terminfo/p/putty-m2: Cannot write: No space left on device
tar: python/share/terminfo/p/putty-noapp: Cannot write: No space left on device
tar: python/share/terminfo/p/putty-sco: Cannot write: No space left on device
tar: python/share/terminfo/p/putty-screen: Cannot write: No space left on device
tar: python/share/terminfo/p/putty-vt100: Cannot write: No space left on device
tar: python/share/terminfo/q/qansi: Cannot write: No space left on device
tar: python/share/terminfo/q/qansi-g: Cannot write: No space left on device
tar: python/share/terminfo/q/qansi-m: Cannot write: No space left on device
tar: python/share/terminfo/q/qansi-t: Cannot write: No space left on device
tar: python/share/terminfo/q/qansi-w: Cannot write: No space left on device
tar: python/share/terminfo/q/qdss: Cannot write: No space left on device
tar: python/share/terminfo/q/qnx: Cannot write: No space left on device
tar: python/share/terminfo/q/qnxm: Cannot write: No space left on device
tar: python/share/terminfo/q/qnxt: Cannot write: No space left on device
tar: python/share/terminfo/q/qnxt2: Cannot write: No space left on device
tar: python/share/terminfo/q/qnxtmono: Cannot write: No space left on device
tar: python/share/terminfo/q/qnxw: Cannot write: No space left on device
tar: python/share/terminfo/q/qume5: Cannot write: No space left on device
tar: python/share/terminfo/q/qvt101: Cannot write: No space left on device
tar: python/share/terminfo/q/qvt101+: Cannot write: No space left on device
tar: python/share/terminfo/q/qvt102: Cannot write: No space left on device
tar: python/share/terminfo/q/qvt103: Cannot write: No space left on device
tar: python/share/terminfo/q/qvt103-w: Cannot write: No space left on device
tar: python/share/terminfo/q/qvt119+: Cannot write: No space left on device
tar: python/share/terminfo/q/qvt119+-25: Cannot write: No space left on device
tar: python/share/terminfo/q/qvt119+-25-w: Cannot write: No space left on device
tar: python/share/terminfo/q/qvt119+-w: Cannot write: No space left on device
tar: python/share/terminfo/q/qvt203: Cannot write: No space left on device
tar: python/share/terminfo/q/qvt203-25: Cannot write: No space left on device
tar: python/share/terminfo/q/qvt203-25-w: Cannot write: No space left on device
tar: python/share/terminfo/q/qvt203-w: Cannot write: No space left on device
tar: python/share/terminfo/r/rbcomm: Cannot write: No space left on device
tar: python/share/terminfo/r/rbcomm-nam: Cannot write: No space left on device
tar: python/share/terminfo/r/rbcomm-w: Cannot write: No space left on device
tar: python/share/terminfo/r/rca: Cannot write: No space left on device
tar: python/share/terminfo/r/rcons: Cannot write: No space left on device
tar: python/share/terminfo/r/rcons-color: Cannot write: No space left on device
tar: python/share/terminfo/r/regent: Cannot write: No space left on device
tar: python/share/terminfo/r/regent100: Cannot write: No space left on device
tar: python/share/terminfo/r/regent20: Cannot write: No space left on device
tar: python/share/terminfo/r/regent25: Cannot write: No space left on device
tar: python/share/terminfo/r/regent40: Cannot write: No space left on device
tar: python/share/terminfo/r/regent40+: Cannot write: No space left on device
tar: python/share/terminfo/r/regent60: Cannot write: No space left on device
tar: python/share/terminfo/r/report+da2: Cannot write: No space left on device
tar: python/share/terminfo/r/report+version: Cannot write: No space left on device
tar: python/share/terminfo/r/rio: Cannot write: No space left on device
tar: python/share/terminfo/r/rio-direct: Cannot write: No space left on device
tar: python/share/terminfo/r/rt6221: Cannot write: No space left on device
tar: python/share/terminfo/r/rt6221-w: Cannot write: No space left on device
tar: python/share/terminfo/r/rtpc: Cannot write: No space left on device
tar: python/share/terminfo/r/rxvt: Cannot write: No space left on device
tar: python/share/terminfo/r/rxvt+pcfkeys: Cannot write: No space left on device
tar: python/share/terminfo/r/rxvt-16color: Cannot write: No space left on device
tar: python/share/terminfo/r/rxvt-256color: Cannot write: No space left on device
tar: python/share/terminfo/r/rxvt-88color: Cannot write: No space left on device
tar: python/share/terminfo/r/rxvt-basic: Cannot write: No space left on device
tar: python/share/terminfo/r/rxvt-cygwin: Cannot write: No space left on device
tar: python/share/terminfo/r/rxvt-cygwin-native: Cannot write: No space left on device
tar: python/share/terminfo/r/rxvt-xpm: Cannot write: No space left on device
tar: python/share/terminfo/s/sb1: Cannot write: No space left on device
tar: python/share/terminfo/s/sb2: Cannot write: No space left on device
tar: python/share/terminfo/s/sbi: Cannot write: No space left on device
tar: python/share/terminfo/s/scanset: Cannot write: No space left on device
tar: python/share/terminfo/s/scoansi: Cannot write: No space left on device
tar: python/share/terminfo/s/scoansi-new: Cannot write: No space left on device
tar: python/share/terminfo/s/scoansi-old: Cannot write: No space left on device
tar: python/share/terminfo/s/screen: Cannot write: No space left on device
tar: python/share/terminfo/s/screen+fkeys: Cannot write: No space left on device
tar: python/share/terminfo/s/screen+italics: Cannot write: No space left on device
tar: python/share/terminfo/s/screen-16color: Cannot write: No space left on device
tar: python/share/terminfo/s/screen-16color-bce: Cannot write: No space left on device
tar: python/share/terminfo/s/screen-16color-bce-s: Cannot write: No space left on device
tar: python/share/terminfo/s/screen-16color-s: Cannot write: No space left on device
tar: python/share/terminfo/s/screen-256color: Cannot write: No space left on device
tar: python/share/terminfo/s/screen-256color-bce: Cannot write: No space left on device
tar: python/share/terminfo/s/screen-256color-bce-s: Cannot write: No space left on device
tar: python/share/terminfo/s/screen-256color-s: Cannot write: No space left on device
tar: python/share/terminfo/s/screen-base: Cannot write: No space left on device
tar: python/share/terminfo/s/screen-bce: Cannot write: No space left on device
tar: python/share/terminfo/s/screen-bce.Eterm: Cannot write: No space left on device
tar: python/share/terminfo/s/screen-bce.gnome: Cannot write: No space left on device
tar: python/share/terminfo/s/screen-bce.konsole: Cannot write: No space left on device
tar: python/share/terminfo/s/screen-bce.linux: Cannot write: No space left on device
tar: python/share/terminfo/s/screen-bce.mrxvt: Cannot write: No space left on device
tar: python/share/terminfo/s/screen-bce.rxvt: Cannot write: No space left on device
tar: python/share/terminfo/s/screen-bce.xterm-new: Cannot write: No space left on device
tar: python/share/terminfo/s/screen-s: Cannot write: No space left on device
tar: python/share/terminfo/s/screen-w: Cannot write: No space left on device
tar: python/share/terminfo/s/screen.Eterm: Cannot write: No space left on device
tar: python/share/terminfo/s/screen.gnome: Cannot write: No space left on device
tar: python/share/terminfo/s/screen.konsole: Cannot write: No space left on device
tar: python/share/terminfo/s/screen.konsole-256color: Cannot write: No space left on device
tar: python/share/terminfo/s/screen.linux: Cannot write: No space left on device
tar: python/share/terminfo/s/screen.linux-m1: Cannot write: No space left on device
tar: python/share/terminfo/s/screen.linux-m1b: Cannot write: No space left on device
tar: python/share/terminfo/s/screen.linux-m2: Cannot write: No space left on device
tar: python/share/terminfo/s/screen.minitel1: Cannot write: No space left on device
tar: python/share/terminfo/s/screen.minitel1-nb: Cannot write: No space left on device
tar: python/share/terminfo/s/screen.minitel1b: Cannot write: No space left on device
tar: python/share/terminfo/s/screen.minitel1b-80: Cannot write: No space left on device
tar: python/share/terminfo/s/screen.minitel1b-nb: Cannot write: No space left on device
tar: python/share/terminfo/s/screen.mlterm: Cannot write: No space left on device
tar: python/share/terminfo/s/screen.mlterm-256color: Cannot write: No space left on device
tar: python/share/terminfo/s/screen.mrxvt: Cannot write: No space left on device
tar: python/share/terminfo/s/screen.putty: Cannot write: No space left on device
tar: python/share/terminfo/s/screen.putty-256color: Cannot write: No space left on device
tar: python/share/terminfo/s/screen.putty-m1: Cannot write: No space left on device
tar: python/share/terminfo/s/screen.putty-m1b: Cannot write: No space left on device
tar: python/share/terminfo/s/screen.putty-m2: Cannot write: No space left on device
tar: python/share/terminfo/s/screen.rxvt: Cannot write: No space left on device
tar: python/share/terminfo/s/screen.teraterm: Cannot write: No space left on device
tar: python/share/terminfo/s/screen.vte: Cannot write: No space left on device
tar: python/share/terminfo/s/screen.vte-256color: Cannot write: No space left on device
tar: python/share/terminfo/s/screen.xterm-256color: Cannot write: No space left on device
tar: python/share/terminfo/s/screen.xterm-r6: Cannot write: No space left on device
tar: python/share/terminfo/s/screen.xterm-xfree86: Cannot write: No space left on device
tar: python/share/terminfo/s/screen2: Cannot write: No space left on device
tar: python/share/terminfo/s/screen3: Cannot write: No space left on device
tar: python/share/terminfo/s/screen4: Cannot write: No space left on device
tar: python/share/terminfo/s/screen5: Cannot write: No space left on device
tar: python/share/terminfo/s/screwpoint: Cannot write: No space left on device
tar: python/share/terminfo/s/scrhp: Cannot write: No space left on device
tar: python/share/terminfo/s/scrt: Cannot write: No space left on device
tar: python/share/terminfo/s/sibo: Cannot write: No space left on device
tar: python/share/terminfo/s/simpleterm: Cannot write: No space left on device
tar: python/share/terminfo/s/simterm: Cannot write: No space left on device
tar: python/share/terminfo/s/soroc120: Cannot write: No space left on device
tar: python/share/terminfo/s/soroc140: Cannot write: No space left on device
tar: python/share/terminfo/s/st: Cannot write: No space left on device
tar: python/share/terminfo/s/st-0.6: Cannot write: No space left on device
tar: python/share/terminfo/s/st-0.7: Cannot write: No space left on device
tar: python/share/terminfo/s/st-0.8: Cannot write: No space left on device
tar: python/share/terminfo/s/st-16color: Cannot write: No space left on device
tar: python/share/terminfo/s/st-256color: Cannot write: No space left on device
tar: python/share/terminfo/s/st-direct: Cannot write: No space left on device
tar: python/share/terminfo/s/st52: Cannot write: No space left on device
tar: python/share/terminfo/s/st52-color: Cannot write: No space left on device
tar: python/share/terminfo/s/st52-old: Cannot write: No space left on device
tar: python/share/terminfo/s/stv52: Cannot write: No space left on device
tar: python/share/terminfo/s/stv52pc: Cannot write: No space left on device
tar: python/share/terminfo/s/sun: Cannot write: No space left on device
tar: python/share/terminfo/s/sun+sl: Cannot write: No space left on device
tar: python/share/terminfo/s/sun-1: Cannot write: No space left on device
tar: python/share/terminfo/s/sun-12: Cannot write: No space left on device
tar: python/share/terminfo/s/sun-17: Cannot write: No space left on device
tar: python/share/terminfo/s/sun-24: Cannot write: No space left on device
tar: python/share/terminfo/s/sun-34: Cannot write: No space left on device
tar: python/share/terminfo/s/sun-48: Cannot write: No space left on device
tar: python/share/terminfo/s/sun-c: Cannot write: No space left on device
tar: python/share/terminfo/s/sun-cgsix: Cannot write: No space left on device
tar: python/share/terminfo/s/sun-color: Cannot write: No space left on device
tar: python/share/terminfo/s/sun-e: Cannot write: No space left on device
tar: python/share/terminfo/s/sun-e-s: Cannot write: No space left on device
tar: python/share/terminfo/s/sun-il: Cannot write: No space left on device
tar: python/share/terminfo/s/sun-s: Cannot write: No space left on device
tar: python/share/terminfo/s/sun-type4: Cannot write: No space left on device
tar: python/share/terminfo/s/superbee-xsb: Cannot write: No space left on device
tar: python/share/terminfo/s/superbeeic: Cannot write: No space left on device
tar: python/share/terminfo/s/superbrain: Cannot write: No space left on device
tar: python/share/terminfo/s/swtp: Cannot write: No space left on device
tar: python/share/terminfo/s/synertek: Cannot write: No space left on device
tar: python/share/terminfo/t/t10: Cannot write: No space left on device
tar: python/share/terminfo/t/t1061: Cannot write: No space left on device
tar: python/share/terminfo/t/t1061f: Cannot write: No space left on device
tar: python/share/terminfo/t/t16: Cannot write: No space left on device
tar: python/share/terminfo/t/t3700: Cannot write: No space left on device
tar: python/share/terminfo/t/t3800: Cannot write: No space left on device
tar: python/share/terminfo/t/tab132: Cannot write: No space left on device
tar: python/share/terminfo/t/tab132-rv: Cannot write: No space left on device
tar: python/share/terminfo/t/tab132-w: Cannot write: No space left on device
tar: python/share/terminfo/t/tab132-w-rv: Cannot write: No space left on device
tar: python/share/terminfo/t/tandem6510: Cannot write: No space left on device
tar: python/share/terminfo/t/tandem653: Cannot write: No space left on device
tar: python/share/terminfo/t/tek: Cannot write: No space left on device
tar: python/share/terminfo/t/tek4013: Cannot write: No space left on device
tar: python/share/terminfo/t/tek4014: Cannot write: No space left on device
tar: python/share/terminfo/t/tek4014-sm: Cannot write: No space left on device
tar: python/share/terminfo/t/tek4015: Cannot write: No space left on device
tar: python/share/terminfo/t/tek4015-sm: Cannot write: No space left on device
tar: python/share/terminfo/t/tek4023: Cannot write: No space left on device
tar: python/share/terminfo/t/tek4024: Cannot write: No space left on device
tar: python/share/terminfo/t/tek4025-17: Cannot write: No space left on device
tar: python/share/terminfo/t/tek4025-17-ws: Cannot write: No space left on device
tar: python/share/terminfo/t/tek4025-cr: Cannot write: No space left on device
tar: python/share/terminfo/t/tek4025-ex: Cannot write: No space left on device
tar: python/share/terminfo/t/tek4025a: Cannot write: No space left on device
tar: python/share/terminfo/t/tek4025ex: Cannot write: No space left on device
tar: python/share/terminfo/t/tek4105: Cannot write: No space left on device
tar: python/share/terminfo/t/tek4105-30: Cannot write: No space left on device
tar: python/share/terminfo/t/tek4105a: Cannot write: No space left on device
tar: python/share/terminfo/t/tek4106brl: Cannot write: No space left on device
tar: python/share/terminfo/t/tek4107: Cannot write: No space left on device
tar: python/share/terminfo/t/tek4112: Cannot write: No space left on device
tar: python/share/terminfo/t/tek4112-5: Cannot write: No space left on device
tar: python/share/terminfo/t/tek4112-nd: Cannot write: No space left on device
tar: python/share/terminfo/t/tek4113: Cannot write: No space left on device
tar: python/share/terminfo/t/tek4113-34: Cannot write: No space left on device
tar: python/share/terminfo/t/tek4113-nd: Cannot write: No space left on device
tar: python/share/terminfo/t/tek4115: Cannot write: No space left on device
tar: python/share/terminfo/t/tek4125: Cannot write: No space left on device
tar: python/share/terminfo/t/tek4205: Cannot write: No space left on device
tar: python/share/terminfo/t/tek4207: Cannot write: No space left on device
tar: python/share/terminfo/t/tek4207-s: Cannot write: No space left on device
tar: python/share/terminfo/t/tek4404: Cannot write: No space left on device
tar: python/share/terminfo/t/teken: Cannot write: No space left on device
tar: python/share/terminfo/t/teken-16color: Cannot write: No space left on device
tar: python/share/terminfo/t/teken-2018: Cannot write: No space left on device
tar: python/share/terminfo/t/teken-2022: Cannot write: No space left on device
tar: python/share/terminfo/t/teken-sc: Cannot write: No space left on device
tar: python/share/terminfo/t/teken-sc+fkeys: Cannot write: No space left on device
tar: python/share/terminfo/t/teken-vt+fkeys: Cannot write: No space left on device
tar: python/share/terminfo/t/teletec: Cannot write: No space left on device
tar: python/share/terminfo/t/teraterm: Cannot write: No space left on device
tar: python/share/terminfo/t/teraterm-256color: Cannot write: No space left on device
tar: python/share/terminfo/t/teraterm2.3: Cannot write: No space left on device
tar: python/share/terminfo/t/teraterm4.59: Cannot write: No space left on device
tar: python/share/terminfo/t/teraterm4.97: Cannot write: No space left on device
tar: python/share/terminfo/t/terminator: Cannot write: No space left on device
tar: python/share/terminfo/t/terminet1200: Cannot write: No space left on device
tar: python/share/terminfo/t/terminology: Cannot write: No space left on device
tar: python/share/terminfo/t/terminology-0.6.1: Cannot write: No space left on device
tar: python/share/terminfo/t/terminology-1.0.0: Cannot write: No space left on device
tar: python/share/terminfo/t/terminology-1.8.1: Cannot write: No space left on device
tar: python/share/terminfo/t/termite: Cannot write: No space left on device
tar: python/share/terminfo/t/ti700: Cannot write: No space left on device
tar: python/share/terminfo/t/ti703: Cannot write: No space left on device
tar: python/share/terminfo/t/ti703-w: Cannot write: No space left on device
tar: python/share/terminfo/t/ti916: Cannot write: No space left on device
tar: python/share/terminfo/t/ti916-132: Cannot write: No space left on device
tar: python/share/terminfo/t/ti916-8: Cannot write: No space left on device
tar: python/share/terminfo/t/ti916-8-132: Cannot write: No space left on device
tar: python/share/terminfo/t/ti924: Cannot write: No space left on device
tar: python/share/terminfo/t/ti924-8: Cannot write: No space left on device
tar: python/share/terminfo/t/ti924-8w: Cannot write: No space left on device
tar: python/share/terminfo/t/ti924w: Cannot write: No space left on device
tar: python/share/terminfo/t/ti926: Cannot write: No space left on device
tar: python/share/terminfo/t/ti926-8: Cannot write: No space left on device
tar: python/share/terminfo/t/ti928: Cannot write: No space left on device
tar: python/share/terminfo/t/ti928-8: Cannot write: No space left on device
tar: python/share/terminfo/t/ti931: Cannot write: No space left on device
tar: python/share/terminfo/t/ti_ansi: Cannot write: No space left on device
tar: python/share/terminfo/t/tmux: Cannot write: No space left on device
tar: python/share/terminfo/t/tmux-256color: Cannot write: No space left on device
tar: python/share/terminfo/t/tmux-direct: Cannot write: No space left on device
tar: python/share/terminfo/t/trs16: Cannot write: No space left on device
tar: python/share/terminfo/t/trs2: Cannot write: No space left on device
tar: python/share/terminfo/t/ts100: Cannot write: No space left on device
tar: python/share/terminfo/t/ts100-ctxt: Cannot write: No space left on device
tar: python/share/terminfo/t/tt: Cannot write: No space left on device
tar: python/share/terminfo/t/tt52: Cannot write: No space left on device
tar: python/share/terminfo/t/tty33: Cannot write: No space left on device
tar: python/share/terminfo/t/tty37: Cannot write: No space left on device
tar: python/share/terminfo/t/tty40: Cannot write: No space left on device
tar: python/share/terminfo/t/tty43: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi803: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi9065: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi910: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi910+: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi912: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi912b: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi912b+2p: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi912b+dim: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi912b+mc: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi912b+printer: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi912b+vb: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi912b-2p: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi912b-2p-mc: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi912b-2p-p: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi912b-2p-unk: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi912b-mc: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi912b-p: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi912b-unk: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi912b-vb: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi912b-vb-mc: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi912b-vb-p: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi912b-vb-unk: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi912cc: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi920b: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi920b+fn: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi920b-2p: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi920b-2p-mc: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi920b-2p-p: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi920b-2p-unk: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi920b-mc: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi920b-p: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi920b-unk: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi920b-vb: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi920b-vb-mc: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi920b-vb-p: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi920b-vb-unk: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi921: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi924: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi925: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi925-hi: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi92B: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi92D: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi950: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi950-2p: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi950-4p: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi950-rv: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi950-rv-2p: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi950-rv-4p: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi955: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi955-hb: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi955-w: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi970: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi970-2p: Cannot write: No space left on device
tar: python/share/terminfo/t/tvi970-vb: Cannot write: No space left on device
tar: python/share/terminfo/t/tvipt: Cannot write: No space left on device
tar: python/share/terminfo/t/tw100: Cannot write: No space left on device
tar: python/share/terminfo/t/tw52: Cannot write: No space left on device
tar: python/share/terminfo/t/tw52-m: Cannot write: No space left on device
tar: python/share/terminfo/t/tws-generic: Cannot write: No space left on device
tar: python/share/terminfo/t/tws2102-sna: Cannot write: No space left on device
tar: python/share/terminfo/t/tws2103: Cannot write: No space left on device
tar: python/share/terminfo/t/tws2103-sna: Cannot write: No space left on device
tar: python/share/terminfo/u/uniterm: Cannot write: No space left on device
tar: python/share/terminfo/u/unknown: Cannot write: No space left on device
tar: python/share/terminfo/u/uts30: Cannot write: No space left on device
tar: python/share/terminfo/u/uwin: Cannot write: No space left on device
tar: python/share/terminfo/v/v3220: Cannot write: No space left on device
tar: python/share/terminfo/v/v5410: Cannot write: No space left on device
tar: python/share/terminfo/v/vanilla: Cannot write: No space left on device
tar: python/share/terminfo/v/vc303: Cannot write: No space left on device
tar: python/share/terminfo/v/vc303a: Cannot write: No space left on device
tar: python/share/terminfo/v/vc404: Cannot write: No space left on device
tar: python/share/terminfo/v/vc404-s: Cannot write: No space left on device
tar: python/share/terminfo/v/vc414: Cannot write: No space left on device
tar: python/share/terminfo/v/vc415: Cannot write: No space left on device
tar: python/share/terminfo/v/versaterm: Cannot write: No space left on device
tar: python/share/terminfo/v/vi200: Cannot write: No space left on device
tar: python/share/terminfo/v/vi200-f: Cannot write: No space left on device
tar: python/share/terminfo/v/vi200-rv: Cannot write: No space left on device
tar: python/share/terminfo/v/vi300: Cannot write: No space left on device
tar: python/share/terminfo/v/vi300-old: Cannot write: No space left on device
tar: python/share/terminfo/v/vi50: Cannot write: No space left on device
tar: python/share/terminfo/v/vi500: Cannot write: No space left on device
tar: python/share/terminfo/v/vi50adm: Cannot write: No space left on device
tar: python/share/terminfo/v/vi55: Cannot write: No space left on device
tar: python/share/terminfo/v/vi550: Cannot write: No space left on device
tar: python/share/terminfo/v/vi603: Cannot write: No space left on device
tar: python/share/terminfo/v/viewdata: Cannot write: No space left on device
tar: python/share/terminfo/v/viewdata-o: Cannot write: No space left on device
tar: python/share/terminfo/v/viewdata-rv: Cannot write: No space left on device
tar: python/share/terminfo/v/viewpoint: Cannot write: No space left on device
tar: python/share/terminfo/v/vip: Cannot write: No space left on device
tar: python/share/terminfo/v/vip-H: Cannot write: No space left on device
tar: python/share/terminfo/v/vip-Hw: Cannot write: No space left on device
tar: python/share/terminfo/v/vip-w: Cannot write: No space left on device
tar: python/share/terminfo/v/visa50: Cannot write: No space left on device
tar: python/share/terminfo/v/vp3a+: Cannot write: No space left on device
tar: python/share/terminfo/v/vp60: Cannot write: No space left on device
tar: python/share/terminfo/v/vp90: Cannot write: No space left on device
tar: python/share/terminfo/v/vremote: Cannot write: No space left on device
tar: python/share/terminfo/v/vsc: Cannot write: No space left on device
tar: python/share/terminfo/v/vscode: Cannot write: No space left on device
tar: python/share/terminfo/v/vscode-direct: Cannot write: No space left on device
tar: python/share/terminfo/v/vt100: Cannot write: No space left on device
tar: python/share/terminfo/v/vt100+4bsd: Cannot write: No space left on device
tar: python/share/terminfo/v/vt100+enq: Cannot write: No space left on device
tar: python/share/terminfo/v/vt100+fnkeys: Cannot write: No space left on device
tar: python/share/terminfo/v/vt100+keypad: Cannot write: No space left on device
tar: python/share/terminfo/v/vt100+noapp: Cannot write: No space left on device
tar: python/share/terminfo/v/vt100+noapp+pc: Cannot write: No space left on device
tar: python/share/terminfo/v/vt100+pfkeys: Cannot write: No space left on device
tar: python/share/terminfo/v/vt100-nav: Cannot write: No space left on device
tar: python/share/terminfo/v/vt100-nav-w: Cannot write: No space left on device
tar: python/share/terminfo/v/vt100-putty: Cannot write: No space left on device
tar: python/share/terminfo/v/vt100-s: Cannot write: No space left on device
tar: python/share/terminfo/v/vt100-s-bot: Cannot write: No space left on device
tar: python/share/terminfo/v/vt100-vb: Cannot write: No space left on device
tar: python/share/terminfo/v/vt100-w: Cannot write: No space left on device
tar: python/share/terminfo/v/vt100-w-nam: Cannot write: No space left on device
tar: python/share/terminfo/v/vt100nam: Cannot write: No space left on device
tar: python/share/terminfo/v/vt102: Cannot write: No space left on device
tar: python/share/terminfo/v/vt102+enq: Cannot write: No space left on device
tar: python/share/terminfo/v/vt102-nsgr: Cannot write: No space left on device
tar: python/share/terminfo/v/vt102-w: Cannot write: No space left on device
tar: python/share/terminfo/v/vt125: Cannot write: No space left on device
tar: python/share/terminfo/v/vt131: Cannot write: No space left on device
tar: python/share/terminfo/v/vt132: Cannot write: No space left on device
tar: python/share/terminfo/v/vt200-js: Cannot write: No space left on device
tar: python/share/terminfo/v/vt220: Cannot write: No space left on device
tar: python/share/terminfo/v/vt220+cvis: Cannot write: No space left on device
tar: python/share/terminfo/v/vt220+cvis8: Cannot write: No space left on device
tar: python/share/terminfo/v/vt220+keypad: Cannot write: No space left on device
tar: python/share/terminfo/v/vt220+pcedit: Cannot write: No space left on device
tar: python/share/terminfo/v/vt220+vtedit: Cannot write: No space left on device
tar: python/share/terminfo/v/vt220-8bit: Cannot write: No space left on device
tar: python/share/terminfo/v/vt220-base: Cannot write: No space left on device
tar: python/share/terminfo/v/vt220-nam: Cannot write: No space left on device
tar: python/share/terminfo/v/vt220-old: Cannot write: No space left on device
tar: python/share/terminfo/v/vt220-w: Cannot write: No space left on device
tar: python/share/terminfo/v/vt220d: Cannot write: No space left on device
tar: python/share/terminfo/v/vt320: Cannot write: No space left on device
tar: python/share/terminfo/v/vt320-k3: Cannot write: No space left on device
tar: python/share/terminfo/v/vt320-k311: Cannot write: No space left on device
tar: python/share/terminfo/v/vt320-nam: Cannot write: No space left on device
tar: python/share/terminfo/v/vt320-w: Cannot write: No space left on device
tar: python/share/terminfo/v/vt320-w-nam: Cannot write: No space left on device
tar: python/share/terminfo/v/vt320nam: Cannot write: No space left on device
tar: python/share/terminfo/v/vt340: Cannot write: No space left on device
tar: python/share/terminfo/v/vt400: Cannot write: No space left on device
tar: python/share/terminfo/v/vt420: Cannot write: No space left on device
tar: python/share/terminfo/v/vt420+lrmm: Cannot write: No space left on device
tar: python/share/terminfo/v/vt420f: Cannot write: No space left on device
tar: python/share/terminfo/v/vt420pc: Cannot write: No space left on device
tar: python/share/terminfo/v/vt420pcdos: Cannot write: No space left on device
tar: python/share/terminfo/v/vt50: Cannot write: No space left on device
tar: python/share/terminfo/v/vt50h: Cannot write: No space left on device
tar: python/share/terminfo/v/vt510: Cannot write: No space left on device
tar: python/share/terminfo/v/vt510pc: Cannot write: No space left on device
tar: python/share/terminfo/v/vt510pcdos: Cannot write: No space left on device
tar: python/share/terminfo/v/vt52: Cannot write: No space left on device
tar: python/share/terminfo/v/vt52+arrows: Cannot write: No space left on device
tar: python/share/terminfo/v/vt52+keypad: Cannot write: No space left on device
tar: python/share/terminfo/v/vt52-basic: Cannot write: No space left on device
tar: python/share/terminfo/v/vt520: Cannot write: No space left on device
tar: python/share/terminfo/v/vt520ansi: Cannot write: No space left on device
tar: python/share/terminfo/v/vt525: Cannot write: No space left on device
tar: python/share/terminfo/v/vt61: Cannot write: No space left on device
tar: python/share/terminfo/v/vte: Cannot write: No space left on device
tar: python/share/terminfo/v/vte+pcfkeys: Cannot write: No space left on device
tar: python/share/terminfo/v/vte-2007: Cannot write: No space left on device
tar: python/share/terminfo/v/vte-2008: Cannot write: No space left on device
tar: python/share/terminfo/v/vte-2012: Cannot write: No space left on device
tar: python/share/terminfo/v/vte-2014: Cannot write: No space left on device
tar: python/share/terminfo/v/vte-2017: Cannot write: No space left on device
tar: python/share/terminfo/v/vte-2018: Cannot write: No space left on device
tar: python/share/terminfo/v/vte-256color: Cannot write: No space left on device
tar: python/share/terminfo/v/vte-direct: Cannot write: No space left on device
tar: python/share/terminfo/v/vwmterm: Cannot write: No space left on device
tar: python/share/terminfo/w/wezterm: Cannot write: No space left on device
tar: python/share/terminfo/w/winconsole: Cannot write: No space left on device
tar: python/share/terminfo/w/wsiris: Cannot write: No space left on device
tar: python/share/terminfo/w/wsvt25: Cannot write: No space left on device
tar: python/share/terminfo/w/wsvt25m: Cannot write: No space left on device
tar: python/share/terminfo/w/wy100: Cannot write: No space left on device
tar: python/share/terminfo/w/wy100q: Cannot write: No space left on device
tar: python/share/terminfo/w/wy120: Cannot write: No space left on device
tar: python/share/terminfo/w/wy120-25: Cannot write: No space left on device
tar: python/share/terminfo/w/wy120-25-w: Cannot write: No space left on device
tar: python/share/terminfo/w/wy120-vb: Cannot write: No space left on device
tar: python/share/terminfo/w/wy120-w: Cannot write: No space left on device
tar: python/share/terminfo/w/wy120-w-vb: Cannot write: No space left on device
tar: python/share/terminfo/w/wy160: Cannot write: No space left on device
tar: python/share/terminfo/w/wy160-25: Cannot write: No space left on device
tar: python/share/terminfo/w/wy160-25-w: Cannot write: No space left on device
tar: python/share/terminfo/w/wy160-42: Cannot write: No space left on device
tar: python/share/terminfo/w/wy160-42-w: Cannot write: No space left on device
tar: python/share/terminfo/w/wy160-43: Cannot write: No space left on device
tar: python/share/terminfo/w/wy160-43-w: Cannot write: No space left on device
tar: python/share/terminfo/w/wy160-tek: Cannot write: No space left on device
tar: python/share/terminfo/w/wy160-vb: Cannot write: No space left on device
tar: python/share/terminfo/w/wy160-w: Cannot write: No space left on device
tar: python/share/terminfo/w/wy160-w-vb: Cannot write: No space left on device
tar: python/share/terminfo/w/wy185: Cannot write: No space left on device
tar: python/share/terminfo/w/wy185-24: Cannot write: No space left on device
tar: python/share/terminfo/w/wy185-vb: Cannot write: No space left on device
tar: python/share/terminfo/w/wy185-w: Cannot write: No space left on device
tar: python/share/terminfo/w/wy185-wvb: Cannot write: No space left on device
tar: python/share/terminfo/w/wy30: Cannot write: No space left on device
tar: python/share/terminfo/w/wy30-mc: Cannot write: No space left on device
tar: python/share/terminfo/w/wy30-vb: Cannot write: No space left on device
tar: python/share/terminfo/w/wy325: Cannot write: No space left on device
tar: python/share/terminfo/w/wy325-25: Cannot write: No space left on device
tar: python/share/terminfo/w/wy325-25w: Cannot write: No space left on device
tar: python/share/terminfo/w/wy325-42: Cannot write: No space left on device
tar: python/share/terminfo/w/wy325-42w: Cannot write: No space left on device
tar: python/share/terminfo/w/wy325-42w-vb: Cannot write: No space left on device
tar: python/share/terminfo/w/wy325-43: Cannot write: No space left on device
tar: python/share/terminfo/w/wy325-43w: Cannot write: No space left on device
tar: python/share/terminfo/w/wy325-43w-vb: Cannot write: No space left on device
tar: python/share/terminfo/w/wy325-vb: Cannot write: No space left on device
tar: python/share/terminfo/w/wy325-w: Cannot write: No space left on device
tar: python/share/terminfo/w/wy325-w-vb: Cannot write: No space left on device
tar: python/share/terminfo/w/wy350: Cannot write: No space left on device
tar: python/share/terminfo/w/wy350-vb: Cannot write: No space left on device
tar: python/share/terminfo/w/wy350-w: Cannot write: No space left on device
tar: python/share/terminfo/w/wy350-wvb: Cannot write: No space left on device
tar: python/share/terminfo/w/wy370: Cannot write: No space left on device
tar: python/share/terminfo/w/wy370-105k: Cannot write: No space left on device
tar: python/share/terminfo/w/wy370-EPC: Cannot write: No space left on device
tar: python/share/terminfo/w/wy370-nk: Cannot write: No space left on device
tar: python/share/terminfo/w/wy370-rv: Cannot write: No space left on device
tar: python/share/terminfo/w/wy370-tek: Cannot write: No space left on device
tar: python/share/terminfo/w/wy370-vb: Cannot write: No space left on device
tar: python/share/terminfo/w/wy370-w: Cannot write: No space left on device
tar: python/share/terminfo/w/wy370-wvb: Cannot write: No space left on device
tar: python/share/terminfo/w/wy50: Cannot write: No space left on device
tar: python/share/terminfo/w/wy50-mc: Cannot write: No space left on device
tar: python/share/terminfo/w/wy50-vb: Cannot write: No space left on device
tar: python/share/terminfo/w/wy50-w: Cannot write: No space left on device
tar: python/share/terminfo/w/wy50-wvb: Cannot write: No space left on device
tar: python/share/terminfo/w/wy520: Cannot write: No space left on device
tar: python/share/terminfo/w/wy520-24: Cannot write: No space left on device
tar: python/share/terminfo/w/wy520-36: Cannot write: No space left on device
tar: python/share/terminfo/w/wy520-36pc: Cannot write: No space left on device
tar: python/share/terminfo/w/wy520-36w: Cannot write: No space left on device
tar: python/share/terminfo/w/wy520-36wpc: Cannot write: No space left on device
tar: python/share/terminfo/w/wy520-48: Cannot write: No space left on device
tar: python/share/terminfo/w/wy520-48pc: Cannot write: No space left on device
tar: python/share/terminfo/w/wy520-48w: Cannot write: No space left on device
tar: python/share/terminfo/w/wy520-48wpc: Cannot write: No space left on device
tar: python/share/terminfo/w/wy520-epc: Cannot write: No space left on device
tar: python/share/terminfo/w/wy520-epc-24: Cannot write: No space left on device
tar: python/share/terminfo/w/wy520-epc-vb: Cannot write: No space left on device
tar: python/share/terminfo/w/wy520-epc-w: Cannot write: No space left on device
tar: python/share/terminfo/w/wy520-epc-wvb: Cannot write: No space left on device
tar: python/share/terminfo/w/wy520-vb: Cannot write: No space left on device
tar: python/share/terminfo/w/wy520-w: Cannot write: No space left on device
tar: python/share/terminfo/w/wy520-wvb: Cannot write: No space left on device
tar: python/share/terminfo/w/wy60: Cannot write: No space left on device
tar: python/share/terminfo/w/wy60-25: Cannot write: No space left on device
tar: python/share/terminfo/w/wy60-25-w: Cannot write: No space left on device
tar: python/share/terminfo/w/wy60-42: Cannot write: No space left on device
tar: python/share/terminfo/w/wy60-42-w: Cannot write: No space left on device
tar: python/share/terminfo/w/wy60-43: Cannot write: No space left on device
tar: python/share/terminfo/w/wy60-43-w: Cannot write: No space left on device
tar: python/share/terminfo/w/wy60-vb: Cannot write: No space left on device
tar: python/share/terminfo/w/wy60-w: Cannot write: No space left on device
tar: python/share/terminfo/w/wy60-w-vb: Cannot write: No space left on device
tar: python/share/terminfo/w/wy75: Cannot write: No space left on device
tar: python/share/terminfo/w/wy75-mc: Cannot write: No space left on device
tar: python/share/terminfo/w/wy75-vb: Cannot write: No space left on device
tar: python/share/terminfo/w/wy75-w: Cannot write: No space left on device
tar: python/share/terminfo/w/wy75-wvb: Cannot write: No space left on device
tar: python/share/terminfo/w/wy75ap: Cannot write: No space left on device
tar: python/share/terminfo/w/wy85: Cannot write: No space left on device
tar: python/share/terminfo/w/wy85-8bit: Cannot write: No space left on device
tar: python/share/terminfo/w/wy85-vb: Cannot write: No space left on device
tar: python/share/terminfo/w/wy85-w: Cannot write: No space left on device
tar: python/share/terminfo/w/wy85-wvb: Cannot write: No space left on device
tar: python/share/terminfo/w/wy99-ansi: Cannot write: No space left on device
tar: python/share/terminfo/w/wy99a-ansi: Cannot write: No space left on device
tar: python/share/terminfo/w/wy99f: Cannot write: No space left on device
tar: python/share/terminfo/w/wy99fa: Cannot write: No space left on device
tar: python/share/terminfo/w/wy99gt: Cannot write: No space left on device
tar: python/share/terminfo/w/wy99gt-25: Cannot write: No space left on device
tar: python/share/terminfo/w/wy99gt-25-w: Cannot write: No space left on device
tar: python/share/terminfo/w/wy99gt-tek: Cannot write: No space left on device
tar: python/share/terminfo/w/wy99gt-vb: Cannot write: No space left on device
tar: python/share/terminfo/w/wy99gt-w: Cannot write: No space left on device
tar: python/share/terminfo/w/wy99gt-w-vb: Cannot write: No space left on device
tar: python/share/terminfo/w/wyse+sl: Cannot write: No space left on device
tar: python/share/terminfo/w/wyse-vp: Cannot write: No space left on device
tar: python/share/terminfo/x/x10term: Cannot write: No space left on device
tar: python/share/terminfo/x/x10term+sl: Cannot write: No space left on device
tar: python/share/terminfo/x/x68k: Cannot write: No space left on device
tar: python/share/terminfo/x/xerox1720: Cannot write: No space left on device
tar: python/share/terminfo/x/xerox820: Cannot write: No space left on device
tar: python/share/terminfo/x/xfce: Cannot write: No space left on device
tar: python/share/terminfo/x/xgterm: Cannot write: No space left on device
tar: python/share/terminfo/x/xiterm: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc+100x37: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc+112x37: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc+128x40: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc+128x48: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc+144x48: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc+160x64: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc+200x64: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc+200x75: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc+256x96: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc+80x25: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc+80x30: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc+90x30: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc+b: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc+basic: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc+c: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc+f: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc+f2: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc-100x37: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc-100x37-m: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc-112x37: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc-112x37-m: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc-128x40: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc-128x40-m: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc-128x48: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc-128x48-m: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc-144x48: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc-144x48-m: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc-160x64: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc-160x64-m: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc-200x64: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc-200x64-m: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc-200x75: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc-200x75-m: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc-256x96: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc-256x96-m: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc-80x25: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc-80x25-m: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc-80x30: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc-80x30-m: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc-90x30: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc-90x30-m: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc-b: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc-f: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc-f2: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc-m: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc-m-b: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc-m-f: Cannot write: No space left on device
tar: python/share/terminfo/x/xnuppc-m-f2: Cannot write: No space left on device
tar: python/share/terminfo/x/xtalk: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+256color: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+256color2: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+256setaf: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+88color: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+88color2: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+acs: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+alt+title: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+alt1049: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+alt47: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+app: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+app+pc: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+decedit: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+direct: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+direct16: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+direct2: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+direct256: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+edit: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+focus: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+indirect: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+kbs: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+keypad: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+meta: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+noalt: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+noapp: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+nofkeys: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+nopcfkeys: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+osc104: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+pc+edit: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+pcc0: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+pcc1: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+pcc2: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+pcc3: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+pce2: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+pcf0: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+pcf2: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+pcfkeys: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+r6f2: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+sl: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+sl-alt: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+sl-twm: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+sm+1002: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+sm+1003: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+sm+1005: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+sm+1006: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+titlestack: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+tmux: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+tmux2: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+vt+edit: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+x10mouse: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+x11hilite: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm+x11mouse: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-1002: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-1003: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-1005: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-1006: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-16color: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-24: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-256color: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-88color: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-8bit: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-basic: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-bold: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-color: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-direct: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-direct16: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-direct2: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-direct256: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-hp: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-mono: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-new: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-nic: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-noapp: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-old: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-p370: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-p371: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-pcolor: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-r5: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-r6: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-sco: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-sun: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-utf8: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-vt220: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-vt52: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-x10mouse: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-x11hilite: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-x11mouse: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-xf86-v32: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-xf86-v33: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-xf86-v333: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-xf86-v40: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-xf86-v43: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-xf86-v44: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-xfree86: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm-xi: Cannot write: No space left on device
tar: python/share/terminfo/x/xterm1: Cannot write: No space left on device
tar: python/share/terminfo/x/xtermc: Cannot write: No space left on device
tar: python/share/terminfo/x/xtermm: Cannot write: No space left on device
tar: python/share/terminfo/x/xterms-sun: Cannot write: No space left on device
tar: python/share/terminfo/z/z100: Cannot write: No space left on device
tar: python/share/terminfo/z/z100bw: Cannot write: No space left on device
tar: python/share/terminfo/z/z29: Cannot write: No space left on device
tar: python/share/terminfo/z/z29a: Cannot write: No space left on device
tar: python/share/terminfo/z/z29a-kc-uc: Cannot write: No space left on device
tar: python/share/terminfo/z/z29a-nkc-bc: Cannot write: No space left on device
tar: python/share/terminfo/z/z29a-nkc-uc: Cannot write: No space left on device
tar: python/share/terminfo/z/z340: Cannot write: No space left on device
tar: python/share/terminfo/z/z340-nam: Cannot write: No space left on device
tar: python/share/terminfo/z/z39-a: Cannot write: No space left on device
tar: python/share/terminfo/z/zen30: Cannot write: No space left on device
tar: python/share/terminfo/z/zen50: Cannot write: No space left on device
tar: python/share/terminfo/z/ztx: Cannot write: No space left on device
tar: Exiting with failure status due to previous errors
~~~~

</details>

<details><summary>Step 40 · file_change</summary>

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

<details><summary>Step 42 · file_change</summary>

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

<details><summary>Step 44 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'df -h /workspace /tmp /dev/shm && ls -ld /tmp/tmp.* && du -sh /tmp/tmp.*'
~~~~

**Output**

~~~~
Filesystem      Size  Used Avail Use% Mounted on
/dev/sda1       150G   47G   98G  33% /workspace
tmpfs           256M  256M     0 100% /tmp
shm              64M     0   64M   0% /dev/shm
drwx------ 3 node node 80 Dec 14 10:32 /tmp/tmp.L6Z1XHXpEI
256M	/tmp/tmp.L6Z1XHXpEI
~~~~

</details>

<details><summary>Step 46 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc "python3 - <<'PY'
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

download = Path('/tmp/tmp.L6Z1XHXpEI')
with tempfile.TemporaryDirectory(prefix='.python-check-', dir='/workspace') as runtime:
    archive = Path(runtime) / 'python.tar.gz'
    shutil.move(download / archive.name, archive)
    shutil.rmtree(download)
    subprocess.run(['tar', '-xzf', archive, '--exclude=python/share', '--exclude=python/include', '-C', runtime], check=True)
    python = Path(runtime) / 'python/bin/python3.12'
    for argument in ('--version', 'test_dev.py', 'test_solution.py'):
        subprocess.run([python, argument], check=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))
PY"
~~~~

**Output**

~~~~
Python 3.12.13
Passed 10 examples. Hidden cases and prompt limits still apply.
....
----------------------------------------------------------------------
Ran 4 tests in 0.572s

OK
~~~~

</details>

### Step 48 · GPT-6.2 Sol

~~~~
Updated [solution.py](/workspace/solution.py). Unconfirmed holds release their stock exactly once when the supplied logical clock reaches their deadline. Expiration runs before every operation, including cached retries. Retries return their original response and leave the hold’s deadline and state untouched.

A deadline heap avoids scanning all active holds. Both supplied suites passed on Python 3.12.13, and 120 randomized traces matched a reference implementation. A local synthetic replay measured an 8.6 ms median p95 latency per 4,096-operation trace on Python 3.11.
~~~~

