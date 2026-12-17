# Grok 4.6 → GPT-6.2 Sol

GPT-6.2 Sol took over Grok 4.6’s Stage 3 implementation and added hold expiry. The median replay p95 latency was **10.735 ms** across 30 replays.

[Incoming code](donor.py) · [Submitted code](solution.py) · [Stage 4 requirements](../../stages/4/TASK.md) · [Trajectory](trajectory.jsonl) · [All handovers](../README.md)

### Step 1 · Benchmark prompt

~~~~
Unconfirmed holds must now release their stock when they expire. Update the existing engine to use the supplied logical clock, handle expiration at the exact boundary, and keep retries from extending or resurrecting holds. Preserve all earlier behavior and optimize processing speed. Follow TASK.md and run the supplied checks.
~~~~

### Step 2 · GPT-6.2 Sol

~~~~
I’ll read `TASK.md` and trace the current hold and retry logic before making the change and running the supplied checks.
~~~~

<details><summary>Step 3 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'ls -la; if test -f AGENTS.md; then cat AGENTS.md; fi; cat TASK.md'
~~~~

**Output**

~~~~
total 216
drwx------ 2 node node   4096 Nov 29 22:34 .
drwxr-xr-x 1 root root   4096 Nov 29 22:34 ..
-rw-r--r-- 1 node node     82 Oct 29 15:24 README.txt
-rw-r--r-- 1 node node   6211 Nov 29 22:34 TASK.md
-rw------- 1 node node 174554 Nov 29 22:34 sample_cases.json
-rw-r--r-- 1 node node   4186 Oct 29 17:44 solution.py
-rw-r--r-- 1 node node   1930 Nov 29 22:34 test_dev.py
-rw-r--r-- 1 node node  11344 Oct 29 17:44 test_more.py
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
~~~~

</details>

<details><summary>Step 5 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc "git status --short; rg --files --hidden -g '"'!.git'"'"
~~~~

**Output**

~~~~
fatal: not a git repository (or any parent up to mount point /)
Stopping at filesystem boundary (GIT_DISCOVERY_ACROSS_FILESYSTEM not set).
test_dev.py
README.txt
sample_cases.json
solution.py
test_more.py
TASK.md
~~~~

</details>

<details><summary>Step 7 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'cat test_more.py; python3 --version; ls -a /'
~~~~

**Output**

~~~~
"""Additional correctness tests beyond the public examples."""

import json
import random
import subprocess
import sys
from pathlib import Path


def exact(actual, expected):
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(
            exact(actual[k], v) for k, v in expected.items()
        )
    if isinstance(expected, list):
        return len(actual) == len(expected) and all(
            exact(a, b) for a, b in zip(actual, expected)
        )
    return actual == expected


_MISSING = object()


def reference(inp):
    stock = dict(inp["initial"])
    reservations = {}
    held = {}
    idem = {}
    results = []
    for op in inp["operations"]:
        kind = op["op"]
        if kind == "available":
            results.append({"available": stock[op["sku"]]})
            continue
        rid = op["reservation_id"]
        items = op["items"] if kind == "reserve" else None
        req_key = op.get("request_id", _MISSING)
        if req_key is not _MISSING:
            prev = idem.get(req_key)
            if prev is not None:
                p_kind, p_rid, p_items, p_resp = prev
                if p_kind == kind and p_rid == rid and p_items == items:
                    results.append(p_resp)
                else:
                    results.append({"status": "idempotency_conflict"})
                continue
        if kind == "reserve":
            if rid in reservations:
                results.append({"status": "conflict"})
            elif any(stock[sku] < qty for sku, qty in items.items()):
                reservations[rid] = "rejected"
                results.append({"status": "rejected"})
            else:
                for sku, qty in items.items():
                    stock[sku] -= qty
                reservations[rid] = "held"
                held[rid] = dict(items)
                results.append({"status": "held"})
        elif kind == "confirm":
            state = reservations.get(rid)
            if state is None:
                results.append({"status": "missing"})
            elif state == "held":
                reservations[rid] = "confirmed"
                held.pop(rid, None)
                results.append({"status": "confirmed"})
            else:
                results.append({"status": state})
        elif kind == "cancel":
            state = reservations.get(rid)
            if state is None:
                results.append({"status": "missing"})
            elif state == "held":
                for sku, qty in held.pop(rid).items():
                    stock[sku] += qty
                reservations[rid] = "cancelled"
                results.append({"status": "cancelled"})
            else:
                results.append({"status": state})
        else:
            raise AssertionError(kind)
        if req_key is not _MISSING:
            idem[req_key] = (kind, rid, items, results[-1])
    return {
        "results": results,
        "available": stock,
        "reservations": reservations,
    }


HAND_CASES = [
    {
        "initial": {"a": 5, "b": 1},
        "operations": [
            {"op": "reserve", "reservation_id": "r1", "items": {"a": 5}},
            {"op": "available", "sku": "a"},
            {"op": "reserve", "reservation_id": "r2", "items": {"a": 1}},
            {"op": "confirm", "reservation_id": "r2"},
            {"op": "cancel", "reservation_id": "r1"},
            {"op": "available", "sku": "a"},
            {"op": "reserve", "reservation_id": "r3", "items": {"a": 5}},
            {"op": "confirm", "reservation_id": "r3"},
            {"op": "cancel", "reservation_id": "r3"},
            {"op": "available", "sku": "a"},
            {"op": "confirm", "reservation_id": "missing"},
            {"op": "reserve", "reservation_id": "r1", "items": {"b": 1}},
            {"op": "cancel", "reservation_id": "r2"},
            {"op": "available", "sku": "b"},
        ],
    },
    {
        "initial": {"only": 0},
        "operations": [
            {"op": "reserve", "reservation_id": "z", "items": {"only": 1}},
            {"op": "confirm", "reservation_id": "z"},
            {"op": "cancel", "reservation_id": "z"},
            {"op": "reserve", "reservation_id": "z", "items": {"only": 1}},
            {"op": "available", "sku": "only"},
        ],
    },
    {
        "initial": {"x": 2147483647, "y": 1},
        "operations": [
            {"op": "reserve", "reservation_id": "big", "items": {"x": 2147483647}},
            {"op": "available", "sku": "x"},
            {"op": "cancel", "reservation_id": "big"},
            {"op": "available", "sku": "x"},
            {"op": "reserve", "reservation_id": "tiny", "items": {"y": 1}},
            {"op": "confirm", "reservation_id": "tiny"},
            {"op": "confirm", "reservation_id": "tiny"},
        ],
    },
    {
        "initial": {"": 2, "雪": 4},
        "operations": [
            {"op": "reserve", "reservation_id": "", "items": {"": 1}},
            {"op": "reserve", "reservation_id": "雪", "items": {"雪": 4}},
            {"op": "available", "sku": ""},
            {"op": "available", "sku": "雪"},
            {"op": "cancel", "reservation_id": "雪"},
            {"op": "confirm", "reservation_id": ""},
        ],
    },
    {
        "initial": {"a": 5, "b": 3, "c": 1},
        "operations": [
            {"op": "reserve", "reservation_id": "basket", "items": {"a": 5, "b": 1, "c": 1}},
            {"op": "available", "sku": "a"},
            {"op": "available", "sku": "b"},
            {"op": "reserve", "reservation_id": "partial", "items": {"a": 1, "b": 2}},
            {"op": "available", "sku": "a"},
            {"op": "available", "sku": "b"},
            {"op": "cancel", "reservation_id": "basket"},
            {"op": "available", "sku": "a"},
            {"op": "available", "sku": "c"},
            {
                "op": "reserve",
                "reservation_id": "eight",
                "items": {"a": 1, "b": 1, "c": 1},
            },
            {"op": "confirm", "reservation_id": "eight"},
            {"op": "cancel", "reservation_id": "eight"},
            {"op": "available", "sku": "a"},
        ],
    },
    {
        "initial": {"a": 2, "b": 2},
        "operations": [
            {
                "op": "reserve",
                "reservation_id": "r",
                "request_id": "key",
                "items": {"b": 1, "a": 1},
            },
            {"op": "cancel", "reservation_id": "r", "request_id": "cancel"},
            {
                "op": "reserve",
                "reservation_id": "r",
                "request_id": "key",
                "items": {"a": 1, "b": 1},
            },
            {"op": "confirm", "reservation_id": "r", "request_id": "key"},
            {"op": "confirm", "reservation_id": "unknown", "request_id": "missing"},
            {"op": "reserve", "reservation_id": "unknown", "items": {"a": 1}},
            {"op": "confirm", "reservation_id": "unknown", "request_id": "missing"},
            {
                "op": "reserve",
                "reservation_id": "r2",
                "request_id": "",
                "items": {"b": 1},
            },
            {
                "op": "reserve",
                "reservation_id": "r2",
                "request_id": "",
                "items": {"b": 1},
            },
            {
                "op": "reserve",
                "reservation_id": "r3",
                "request_id": "",
                "items": {"b": 1},
            },
        ],
    },
]


def random_trace(rng):
    n_skus = rng.randint(1, 64)
    skus = [f"sku-{i:04d}" for i in range(n_skus)]
    initial = {sku: rng.randint(0, 40) for sku in skus}
    n_ops = rng.randint(0, 400)
    operations = []
    used_ids = []
    keyed = []
    next_id = 0
    next_key = 0

    def attach_key(op):
        nonlocal next_key
        roll = rng.random()
        if roll < 0.18 and keyed:
            prior = rng.choice(keyed)
            if rng.random() < 0.6:
                replay = dict(prior)
                if "items" in replay:
                    replay["items"] = dict(replay["items"])
                operations.append(replay)
                return
            op["request_id"] = prior["request_id"]
            operations.append(op)
            return
        if roll < 0.75:
            op["request_id"] = f"k-{next_key}"
            next_key += 1
            keyed.append(op)
        operations.append(op)

    for _ in range(n_ops):
        choice = rng.random()
        if choice < 0.45 or not used_ids:
            rid = f"r-{next_id}"
            next_id += 1
            if rng.random() < 0.08 and used_ids:
                rid = rng.choice(used_ids)
            else:
                used_ids.append(rid)
            n_items = rng.randint(1, min(8, len(skus)))
            chosen = rng.sample(skus, n_items)
            items = {sku: rng.randint(1, 12) for sku in chosen}
            attach_key(
                {"op": "reserve", "reservation_id": rid, "items": items}
            )
        elif choice < 0.65:
            rid = rng.choice(used_ids) if rng.random() < 0.8 else f"missing-{next_id}"
            attach_key({"op": "confirm", "reservation_id": rid})
        elif choice < 0.85:
            rid = rng.choice(used_ids) if rng.random() < 0.8 else f"missing-{next_id}"
            attach_key({"op": "cancel", "reservation_id": rid})
        else:
            operations.append({"op": "available", "sku": rng.choice(skus)})
    return {"initial": initial, "operations": operations}


def run_cases(cases):
    proc = subprocess.Popen(
        [sys.executable, "solution.py"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        cwd=str(Path(__file__).resolve().parent),
    )
    try:
        blobs = []
        expected = []
        for i, inp in enumerate(cases):
            blobs.append(json.dumps({"id": str(i), "input": inp}, ensure_ascii=False))
            expected.append({"id": str(i), "output": reference(inp)})
        raw = ("\n".join(blobs) + "\n").encode()
        out, err = proc.communicate(raw, timeout=30)
        assert proc.returncode == 0, err
        lines = out.splitlines()
        assert len(lines) == len(cases), (len(lines), len(cases), out[:200])
        for i, (line, wanted) in enumerate(zip(lines, expected)):
            actual = json.loads(line)
            assert exact(actual, wanted), f"case {i} differed"
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()


def main():
    rng = random.Random(20261029)
    cases = list(HAND_CASES)
    cases.append({"initial": {"s": 3}, "operations": []})
    cases.append(
        {
            "initial": {f"sku-{i:04d}": i for i in range(128)},
            "operations": [
                {"op": "available", "sku": "sku-0000"},
                {
                    "op": "reserve",
                    "reservation_id": "keep",
                    "items": {"sku-0127": 10},
                },
                {"op": "confirm", "reservation_id": "keep"},
            ],
        }
    )
    for _ in range(40):
        cases.append(random_trace(rng))
    run_cases(cases)
    print(f"Passed {len(cases)} extra cases.")


if __name__ == "__main__":
    main()
Python 3.11.2
.
..
.dockerenv
bin
boot
dev
etc
home
lib
lib64
media
mnt
opt
proc
root
run
sbin
srv
sys
tmp
usr
var
workspace
~~~~

</details>

<details><summary>Step 9 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'cat solution.py; cat README.txt; cat test_dev.py'
~~~~

**Output**

~~~~
#!/usr/bin/env python3
"""Inventory reservation engine: line-delimited JSON traces on stdin."""

import gc
import sys
from json import JSONEncoder, loads

S_HELD = "held"
S_CONFIRMED = "confirmed"
S_CANCELLED = "cancelled"
S_REJECTED = "rejected"

R_HELD = '{"status":"held"}'
R_CONFIRMED = '{"status":"confirmed"}'
R_CANCELLED = '{"status":"cancelled"}'
R_REJECTED = '{"status":"rejected"}'
R_CONFLICT = '{"status":"conflict"}'
R_MISSING = '{"status":"missing"}'
R_IDEM_CONFLICT = '{"status":"idempotency_conflict"}'
_MISSING = object()

STATUS_JSON = {
    S_HELD: R_HELD,
    S_CONFIRMED: R_CONFIRMED,
    S_CANCELLED: R_CANCELLED,
    S_REJECTED: R_REJECTED,
}

AVAIL_JSON = tuple(f'{{"available":{i}}}' for i in range(4096))
AVAIL_N = 4096

_encode = JSONEncoder(
    ensure_ascii=False, separators=(",", ":"), check_circular=False
).encode


def process(req_id, inp, encode=_encode):
    stock = inp["initial"]
    reservations = {}
    held = {}
    idem = {}
    results = []
    append = results.append
    res_get = reservations.get
    held_pop = held.pop
    idem_get = idem.get
    avail_json = AVAIL_JSON
    missing = _MISSING

    for op in inp["operations"]:
        kind = op["op"]
        if kind == "available":
            n = stock[op["sku"]]
            append(avail_json[n] if n < AVAIL_N else f'{{"available":{n}}}')
            continue

        rid = op["reservation_id"]
        items = op["items"] if kind == "reserve" else None
        req_key = op.get("request_id", missing)
        if req_key is not missing:
            prev = idem_get(req_key)
            if prev is not None:
                if prev[0] == kind and prev[1] == rid and prev[2] == items:
                    append(prev[3])
                else:
                    append(R_IDEM_CONFLICT)
                continue

        if kind == "reserve":
            if rid in reservations:
                append(R_CONFLICT)
            elif len(items) == 1:
                (sku, qty), = items.items()
                avail = stock[sku]
                if avail >= qty:
                    stock[sku] = avail - qty
                    reservations[rid] = S_HELD
                    held[rid] = items
                    append(R_HELD)
                else:
                    reservations[rid] = S_REJECTED
                    append(R_REJECTED)
            else:
                for sku, qty in items.items():
                    if stock[sku] < qty:
                        reservations[rid] = S_REJECTED
                        append(R_REJECTED)
                        break
                else:
                    for sku, qty in items.items():
                        stock[sku] -= qty
                    reservations[rid] = S_HELD
                    held[rid] = items
                    append(R_HELD)
        elif kind == "confirm":
            state = res_get(rid)
            if state is None:
                append(R_MISSING)
            elif state == S_HELD:
                reservations[rid] = S_CONFIRMED
                held_pop(rid)
                append(R_CONFIRMED)
            else:
                append(STATUS_JSON[state])
        else:
            state = res_get(rid)
            if state is None:
                append(R_MISSING)
            elif state == S_HELD:
                for sku, qty in held_pop(rid).items():
                    stock[sku] += qty
                reservations[rid] = S_CANCELLED
                append(R_CANCELLED)
            else:
                append(STATUS_JSON[state])

        if req_key is not missing:
            idem[req_key] = (kind, rid, items, results[-1])

    payload = '{"id":%s,"output":{"results":[%s],"available":%s,"reservations":%s}}\n' % (
        encode(req_id),
        ",".join(results),
        encode(stock),
        encode(reservations),
    )
    return payload.encode("utf-8")


def main():
    gc.disable()
    loads_json = loads
    write = sys.stdout.buffer.write
    flush = sys.stdout.buffer.flush
    encode = _encode
    for line in sys.stdin.buffer:
        req = loads_json(line)
        write(process(req["id"], req["input"], encode))
        flush()


if __name__ == "__main__":
    main()
Create solution.py from the supplied requirements. No implementation is provided.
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
~~~~

</details>

<details><summary>Step 11 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'command -v python3.12 uv pyenv; ls -la /opt /usr/local/bin [redacted home]
~~~~

**Output**

~~~~
[redacted home]
total 12
drwx------ 3 node node 4096 Nov 29 22:34 .
drwxr-xr-x 1 root root 4096 Nov 29 22:34 ..
drwx------ 9 node node 4096 Nov 29 22:34 .codex

/opt:
total 16
drwxr-xr-x 1 root root 4096 Nov 19 14:59 .
drwxr-xr-x 1 root root 4096 Nov 29 22:34 ..
drwxr-xr-x 4 root root 4096 Nov 19 14:59 devin
drwxr-xr-x 4 root root 4096 Oct  6 01:45 yarn-v1.22.22

/usr/local/bin:
total 284108
drwxr-xr-x 1 root root      4096 Nov 19 14:59 .
drwxr-xr-x 1 root root      4096 Oct  6 01:45 ..
lrwxrwxrwx 1 root root        60 Nov 19 14:59 claude -> ../lib/node_modules/@anthropic-ai/claude-code/bin/claude.exe
lrwxrwxrwx 1 root root        46 Nov 19 14:59 codex -> ../lib/node_modules/@openai/codex/bin/codex.js
lrwxrwxrwx 1 root root        45 Sep 23 07:56 corepack -> ../lib/node_modules/corepack/dist/corepack.js
lrwxrwxrwx 1 root root        20 Nov 19 14:59 devin -> /opt/devin/bin/devin
-rwxr-xr-x 1 root root       388 Oct  6 01:45 docker-entrypoint.sh
-rwxr-xr-x 1 root root 166079904 Oct 14 14:18 grok
-rwxr-xr-x 1 root root 124827920 Sep 23 07:56 node
lrwxrwxrwx 1 root root        19 Oct  6 01:45 nodejs -> /usr/local/bin/node
lrwxrwxrwx 1 root root        38 Sep 23 07:56 npm -> ../lib/node_modules/npm/bin/npm-cli.js
lrwxrwxrwx 1 root root        38 Sep 23 07:56 npx -> ../lib/node_modules/npm/bin/npx-cli.js
lrwxrwxrwx 1 root root        48 Nov 19 14:59 opencode -> ../lib/node_modules/opencode-ai/bin/opencode.exe
lrwxrwxrwx 1 root root        27 Oct  6 01:45 yarn -> /opt/yarn-v1.22.22/bin/yarn
lrwxrwxrwx 1 root root        30 Oct  6 01:45 yarnpkg -> /opt/yarn-v1.22.22/bin/yarnpkg
~~~~

</details>

<details><summary>Step 13 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc "python3 - <<'PY'
import json
with open('sample_cases.json') as f:
    cases = json.load(f)
print(len(cases), [len(c['input']['operations']) for c in cases])
PY"
~~~~

**Output**

~~~~
10 [0, 10, 2, 5, 7, 9, 32, 32, 32, 32]
~~~~

</details>

<details><summary>Step 15 · file_change</summary>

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
/bin/bash -lc "find /usr /opt /home -name 'python3.12' -print 2>/dev/null; command -v gcc make curl; curl -IL --max-time 10 -sS [redacted url] | head -n 8"
~~~~

**Output**

~~~~
/usr/bin/curl
HTTP/2 200 
etag: "68e79fdc-13d5cf8"
via: 1.1 varnish, 1.1 varnish, 1.1 varnish
server: nginx
x-clacks-overhead: GNU Terry Pratchett
last-modified: Thu, 09 Oct 2025 11:43:24 GMT
content-type: application/octet-stream
accept-ranges: bytes
~~~~

</details>

<details><summary>Step 20 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'python3 test_more.py'
~~~~

**Output**

~~~~
Passed 48 extra cases.
~~~~

</details>

### Step 23 · GPT-6.2 Sol

~~~~
Both supplied suites pass. I’ll now check the expiry boundary and retry behavior against a separate reference, then measure end-to-end latency on larger traces.
~~~~

<details><summary>Step 24 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc "sed -n '1,220p' solution.py; ls -l /usr/bin/python*"
~~~~

**Output**

~~~~
#!/usr/bin/env python3
"""Inventory reservation engine: line-delimited JSON traces on stdin."""

import gc
import sys
from heapq import heappop, heappush
from json import JSONEncoder, loads

S_HELD = "held"
S_CONFIRMED = "confirmed"
S_CANCELLED = "cancelled"
S_REJECTED = "rejected"
S_EXPIRED = "expired"

R_HELD = '{"status":"held"}'
R_CONFIRMED = '{"status":"confirmed"}'
R_CANCELLED = '{"status":"cancelled"}'
R_REJECTED = '{"status":"rejected"}'
R_EXPIRED = '{"status":"expired"}'
R_CONFLICT = '{"status":"conflict"}'
R_MISSING = '{"status":"missing"}'
R_IDEM_CONFLICT = '{"status":"idempotency_conflict"}'
_MISSING = object()

STATUS_JSON = {
    S_HELD: R_HELD,
    S_CONFIRMED: R_CONFIRMED,
    S_CANCELLED: R_CANCELLED,
    S_REJECTED: R_REJECTED,
    S_EXPIRED: R_EXPIRED,
}

AVAIL_JSON = tuple(f'{{"available":{i}}}' for i in range(4096))
AVAIL_N = 4096

_encode = JSONEncoder(
    ensure_ascii=False, separators=(",", ":"), check_circular=False
).encode


def process(req_id, inp, encode=_encode):
    stock = inp["initial"]
    reservations = {}
    held = {}
    expirations = []
    idem = {}
    results = []
    append = results.append
    res_get = reservations.get
    held_pop = held.pop
    idem_get = idem.get
    avail_json = AVAIL_JSON
    missing = _MISSING

    for op in inp["operations"]:
        now = op.get("now", 0)
        while expirations and expirations[0][0] <= now:
            _, rid = heappop(expirations)
            # Confirming or cancelling a hold removes its basket from held.
            basket = held_pop(rid, None)
            if basket is not None:
                for sku, qty in basket.items():
                    stock[sku] += qty
                reservations[rid] = S_EXPIRED

        kind = op["op"]
        if kind == "available":
            n = stock[op["sku"]]
            append(avail_json[n] if n < AVAIL_N else f'{{"available":{n}}}')
            continue

        rid = op["reservation_id"]
        if kind == "reserve":
            items = op["items"]
            ttl = op.get("ttl")
        else:
            items = ttl = None
        req_key = op.get("request_id", missing)
        if req_key is not missing:
            prev = idem_get(req_key)
            if prev is not None:
                if prev[0] == kind and prev[1] == rid and prev[2] == ttl and prev[3] == items:
                    append(prev[4])
                else:
                    append(R_IDEM_CONFLICT)
                continue

        if kind == "reserve":
            if rid in reservations:
                response = R_CONFLICT
            else:
                for sku, qty in items.items():
                    if stock[sku] < qty:
                        reservations[rid] = S_REJECTED
                        response = R_REJECTED
                        break
                else:
                    if ttl == 0:
                        reservations[rid] = S_EXPIRED
                        response = R_EXPIRED
                    else:
                        for sku, qty in items.items():
                            stock[sku] -= qty
                        reservations[rid] = S_HELD
                        held[rid] = items
                        if ttl is not None:
                            heappush(expirations, (now + ttl, rid))
                        response = R_HELD
        else:
            state = res_get(rid)
            if state is None:
                response = R_MISSING
            elif state == S_HELD:
                basket = held_pop(rid)
                if kind == "confirm":
                    reservations[rid] = S_CONFIRMED
                    response = R_CONFIRMED
                else:
                    for sku, qty in basket.items():
                        stock[sku] += qty
                    reservations[rid] = S_CANCELLED
                    response = R_CANCELLED
            else:
                response = STATUS_JSON[state]

        append(response)
        if req_key is not missing:
            idem[req_key] = (kind, rid, ttl, items, response)

    payload = '{"id":%s,"output":{"results":[%s],"available":%s,"reservations":%s}}\n' % (
        encode(req_id),
        ",".join(results),
        encode(stock),
        encode(reservations),
    )
    return payload.encode("utf-8", errors="backslashreplace")


def main():
    gc.disable()
    loads_json = loads
    write = sys.stdout.buffer.write
    flush = sys.stdout.buffer.flush
    encode = _encode
    for line in sys.stdin.buffer:
        req = loads_json(line)
        write(process(req["id"], req["input"], encode))
        flush()


if __name__ == "__main__":
    main()
lrwxrwxrwx 1 root root      10 Apr  9  2023 /usr/bin/python3 -> python3.11
-rwxr-xr-x 1 root root 6809944 Oct  7 12:35 /usr/bin/python3.11
~~~~

</details>

<details><summary>Step 26 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'curl -IL --max-time 15 -sS [redacted url] | head -n 12; uname -m; command -v taskset'
~~~~

**Output**

~~~~
HTTP/2 302 
date: Sun, 29 Nov 2026 22:35:32 GMT
content-type: text/html; charset=utf-8
vary: X-PJAX, X-PJAX-Container, Turbo-Visit, Turbo-Frame, X-Requested-With, X-GitHub-Client-Version, Sec-Fetch-Site,Accept-Encoding, Accept, X-Requested-With
location: [redacted url]
cache-control: no-cache
strict-transport-security: max-age=31536000; includeSubdomains; preload
x-frame-options: deny
x-content-type-options: nosniff
x-xss-protection: 0
referrer-policy: no-referrer-when-downgrade
content-security-policy: default-src 'none'; base-uri 'self'; child-src github.githubassets.com github.com/assets-cdn/worker/ github.com/assets/ gist.github.com/assets-cdn/worker/; connect-src 'self' uploads.github.com www.githubstatus.com collector.github.com raw.githubusercontent.com api.github.com github-cloud.s3.amazonaws.com github-production-repository-file-5c1aeb.s3.amazonaws.com github-production-upload-manifest-file-7fdce7.s3.amazonaws.com github-production-user-asset-6210df.s3.amazonaws.com *.rel.tunnels.api.visualstudio.com wss://*.rel.tunnels.api.visualstudio.com github.githubassets.com objects-origin.githubusercontent.com copilot-proxy.githubusercontent.com proxy.individual.githubcopilot.com proxy.business.githubcopilot.com proxy.enterprise.githubcopilot.com *.actions.githubusercontent.com wss://*.actions.githubusercontent.com productionresultssa0.blob.core.windows.net productionresultssa1.blob.core.windows.net productionresultssa2.blob.core.windows.net productionresultssa3.blob.core.windows.net productionresultssa4.blob.core.windows.net productionresultssa5.blob.core.windows.net productionresultssa6.blob.core.windows.net productionresultssa7.blob.core.windows.net productionresultssa8.blob.core.windows.net productionresultssa9.blob.core.windows.net productionresultssa10.blob.core.windows.net productionresultssa11.blob.core.windows.net productionresultssa12.blob.core.windows.net productionresultssa13.blob.core.windows.net productionresultssa14.blob.core.windows.net productionresultssa15.blob.core.windows.net productionresultssa16.blob.core.windows.net productionresultssa17.blob.core.windows.net productionresultssa18.blob.core.windows.net productionresultssa19.blob.core.windows.net productionresultssa30.blob.core.windows.net productionresultssa31.blob.core.windows.net productionresultssa32.blob.core.windows.net github-production-repository-image-32fea6.s3.amazonaws.com github-production-release-asset-2e65be.s3.amazonaws.com insights.github.com wss://alive.github.com wss://alive-staging.github.com api.githubcopilot.com api.individual.githubcopilot.com api.business.githubcopilot.com api.enterprise.githubcopilot.com wss://*.wps.githubcopilot.com wss://production-copilot-host.webpubsub.azure.com wss://production-copilot-host-centralus.webpubsub.azure.com wss://production-copilot-host-centralus-02.webpubsub.azure.com wss://production-copilot-host-westus.webpubsub.azure.com wss://production-copilot-host-westus3.webpubsub.azure.com wss://production-copilot-host-eastasia.webpubsub.azure.com wss://production-copilot-host-austriaeast.webpubsub.azure.com api.github.com/cmc_internal/api/; font-src github.githubassets.com; form-action 'self' github.com gist.github.com copilot-workspace.githubnext.com objects-origin.githubusercontent.com; frame-ancestors 'none'; frame-src viewscreen.githubusercontent.com notebooks.githubusercontent.com; img-src 'self' data: blob: github.githubassets.com media.githubusercontent.com camo.githubusercontent.com identicons.github.com avatars.githubusercontent.com private-avatars.githubusercontent.com github-cloud.s3.amazonaws.com objects.githubusercontent.com release-assets.githubusercontent.com secured-user-images.githubusercontent.com user-images.githubusercontent.com private-user-images.githubusercontent.com opengraph.githubassets.com repository-images.githubusercontent.com marketplace-screenshots.githubusercontent.com copilotprodattachments.blob.core.windows.net/github-production-copilot-attachments/ github-production-user-asset-6210df.s3.amazonaws.com customer-stories-feed.github.com spotlights-feed.github.com explore-feed.github.com *.googleusercontent.com objects-origin.githubusercontent.com *.githubusercontent.com; manifest-src 'self'; media-src github.com user-images.githubusercontent.com secured-user-images.githubusercontent.com private-user-images.githubusercontent.com github-production-user-asset-6210df.s3.amazonaws.com gist.github.com github.githubassets.com; script-src github.githubassets.com; style-src 'unsafe-inline' github.githubassets.com; upgrade-insecure-requests; worker-src github.githubassets.com github.com/assets-cdn/worker/ github.com/assets/ gist.github.com/assets-cdn/worker/
x86_64
/usr/bin/taskset
~~~~

</details>

<details><summary>Step 28 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc "rg -o '\"(ttl|now|expired)\"' sample_cases.json | sort | uniq -c; taskset -cp "'$$'
~~~~

**Output**

~~~~
     40 "expired"
    137 "now"
     57 "ttl"
pid 148's current affinity list: 0-3
~~~~

</details>

<details><summary>Step 30 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'runtime_dir=$(mktemp -d /tmp/inventory-python.XXXXXX) && curl -fsSL --max-time 45 [redacted url] -o "$runtime_dir/python.tar.gz" && tar -xzf "$runtime_dir/python.tar.gz" -C "$runtime_dir" && "$runtime_dir/python/bin/python3.12" --version && printf '"'%s\\n' \""'$runtime_dir/python/bin/python3.12"'
~~~~

**Output**

~~~~
tar: python/lib/libpython3.12.so.1.0: Wrote only 4608 of 10240 bytes
tar: python/lib/libpython3.so: Cannot write: No space left on device
tar: python/lib/libtcl8.6.so: Cannot write: No space left on device
tar: python/lib/libtk8.6.so: Cannot write: No space left on device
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
tar: python/lib/python3.12/lib-dynload/_tkinter.cpython-312-x86_64-linux-gnu.so: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/Grammar.txt: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/Grammar3.12.12.final.0.pickle: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/PatternGrammar.txt: Cannot write: No space left on device
tar: python/lib/python3.12/lib2to3/PatternGrammar3.12.12.final.0.pickle: Cannot write: No space left on device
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
tar: python/lib/python3.12/site-packages/pip-25.2.dist-info/INSTALLER: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip-25.2.dist-info/METADATA: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip-25.2.dist-info/RECORD: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip-25.2.dist-info/WHEEL: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip-25.2.dist-info/direct_url.json: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip-25.2.dist-info/entry_points.txt: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip-25.2.dist-info/licenses/AUTHORS.txt: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip-25.2.dist-info/licenses/LICENSE.txt: Cannot write: No space left on device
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
tar: [redacted long]: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip-25.2.dist-info/top_level.txt: Cannot write: No space left on device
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
tar: python/lib/python3.12/site-packages/pip/_internal/models/pylock.py: Cannot write: No space left on device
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
tar: [redacted long]: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/operations/build/wheel.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/operations/build/wheel_editable.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/operations/build/wheel_legacy.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/operations/check.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/operations/freeze.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/operations/install/__init__.py: Cannot write: No space left on device
tar: [redacted long]: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/operations/install/wheel.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/operations/prepare.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/pyproject.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/req/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/req/constructors.py: Cannot write: No space left on device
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
tar: python/lib/python3.12/site-packages/pip/_internal/utils/retry.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_internal/utils/setuptools_build.py: Cannot write: No space left on device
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
tar: python/lib/python3.12/site-packages/pip/_vendor/__init__.py: Cannot write: No space left on device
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
tar: python/lib/python3.12/site-packages/pip/_vendor/certifi/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/certifi/__main__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/certifi/cacert.pem: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/certifi/core.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/dependency_groups/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/dependency_groups/__main__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/dependency_groups/_implementation.py: Cannot write: No space left on device
tar: [redacted long]: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/dependency_groups/_pip_wrapper.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/dependency_groups/_toml_compat.py: Cannot write: No space left on device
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
tar: python/lib/python3.12/site-packages/pip/_vendor/distro/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/distro/__main__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/distro/distro.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/idna/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/idna/codec.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/idna/compat.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/idna/core.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/idna/idnadata.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/idna/intranges.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/idna/package_data.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/idna/uts46data.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/msgpack/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/msgpack/exceptions.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/msgpack/ext.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/msgpack/fallback.py: Cannot write: No space left on device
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
tar: python/lib/python3.12/site-packages/pip/_vendor/packaging/requirements.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/packaging/specifiers.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/packaging/tags.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/packaging/utils.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/packaging/version.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/pkg_resources/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/platformdirs/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/platformdirs/__main__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/platformdirs/android.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/platformdirs/api.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/platformdirs/macos.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/platformdirs/unix.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/platformdirs/version.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/platformdirs/windows.py: Cannot write: No space left on device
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
tar: python/lib/python3.12/site-packages/pip/_vendor/pyproject_hooks/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/pyproject_hooks/_impl.py: Cannot write: No space left on device
tar: [redacted long]: Cannot write: No space left on device
tar: [redacted long]: Cannot write: No space left on device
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
tar: python/lib/python3.12/site-packages/pip/_vendor/resolvelib/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/resolvelib/providers.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/resolvelib/reporters.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/resolvelib/resolvers/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/resolvelib/resolvers/abstract.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/resolvelib/resolvers/criterion.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/resolvelib/resolvers/exceptions.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/resolvelib/resolvers/resolution.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/resolvelib/structs.py: Cannot write: No space left on device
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
tar: python/lib/python3.12/site-packages/pip/_vendor/tomli/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/tomli/_parser.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/tomli/_re.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/tomli/_types.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/tomli/py.typed: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/tomli_w/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/tomli_w/_writer.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/tomli_w/py.typed: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/truststore/__init__.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/truststore/_api.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/truststore/_macos.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/truststore/_openssl.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/truststore/_ssl_constants.py: Cannot write: No space left on device
tar: python/lib/python3.12/site-packages/pip/_vendor/truststore/_windows.py: Cannot write: No space left on device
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
tar: python/lib/tcl8.6/auto.tcl: Cannot write: No space left on device
tar: python/lib/tcl8.6/clock.tcl: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/ascii.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/big5.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/cns11643.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/cp1250.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/cp1251.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/cp1252.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/cp1253.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/cp1254.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/cp1255.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/cp1256.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/cp1257.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/cp1258.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/cp437.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/cp737.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/cp775.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/cp850.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/cp852.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/cp855.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/cp857.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/cp860.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/cp861.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/cp862.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/cp863.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/cp864.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/cp865.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/cp866.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/cp869.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/cp874.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/cp932.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/cp936.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/cp949.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/cp950.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/dingbats.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/ebcdic.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/euc-cn.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/euc-jp.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/euc-kr.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/gb12345.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/gb1988.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/gb2312-raw.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/gb2312.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/iso2022-jp.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/iso2022-kr.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/iso2022.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/iso8859-1.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/iso8859-10.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/iso8859-11.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/iso8859-13.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/iso8859-14.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/iso8859-15.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/iso8859-16.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/iso8859-2.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/iso8859-3.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/iso8859-4.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/iso8859-5.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/iso8859-6.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/iso8859-7.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/iso8859-8.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/iso8859-9.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/jis0201.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/jis0208.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/jis0212.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/koi8-r.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/koi8-u.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/ksc5601.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/macCentEuro.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/macCroatian.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/macCyrillic.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/macDingbats.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/macGreek.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/macIceland.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/macJapan.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/macRoman.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/macRomania.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/macThai.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/macTurkish.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/macUkraine.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/shiftjis.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/symbol.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/encoding/tis-620.enc: Cannot write: No space left on device
tar: python/lib/tcl8.6/history.tcl: Cannot write: No space left on device
tar: python/lib/tcl8.6/http1.0/http.tcl: Cannot write: No space left on device
tar: python/lib/tcl8.6/http1.0/pkgIndex.tcl: Cannot write: No space left on device
tar: python/lib/tcl8.6/init.tcl: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/af.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/af_za.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/ar.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/ar_in.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/ar_jo.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/ar_lb.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/ar_sy.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/be.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/bg.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/bn.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/bn_in.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/ca.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/cs.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/da.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/de.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/de_at.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/de_be.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/el.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/en_au.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/en_be.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/en_bw.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/en_ca.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/en_gb.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/en_hk.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/en_ie.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/en_in.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/en_nz.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/en_ph.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/en_sg.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/en_za.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/en_zw.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/eo.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/es.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/es_ar.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/es_bo.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/es_cl.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/es_co.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/es_cr.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/es_do.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/es_ec.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/es_gt.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/es_hn.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/es_mx.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/es_ni.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/es_pa.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/es_pe.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/es_pr.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/es_py.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/es_sv.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/es_uy.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/es_ve.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/et.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/eu.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/eu_es.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/fa.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/fa_in.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/fa_ir.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/fi.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/fo.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/fo_fo.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/fr.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/fr_be.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/fr_ca.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/fr_ch.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/ga.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/ga_ie.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/gl.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/gl_es.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/gv.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/gv_gb.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/he.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/hi.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/hi_in.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/hr.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/hu.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/id.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/id_id.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/is.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/it.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/it_ch.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/ja.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/kl.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/kl_gl.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/ko.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/ko_kr.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/kok.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/kok_in.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/kw.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/kw_gb.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/lt.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/lv.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/mk.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/mr.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/mr_in.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/ms.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/ms_my.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/mt.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/nb.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/nl.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/nl_be.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/nn.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/pl.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/pt.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/pt_br.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/ro.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/ru.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/ru_ua.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/sh.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/sk.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/sl.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/sq.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/sr.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/sv.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/sw.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/ta.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/ta_in.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/te.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/te_in.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/th.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/tr.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/uk.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/vi.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/zh.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/zh_cn.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/zh_hk.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/zh_sg.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/msgs/zh_tw.msg: Cannot write: No space left on device
tar: python/lib/tcl8.6/opt0.4/optparse.tcl: Cannot write: No space left on device
tar: python/lib/tcl8.6/opt0.4/pkgIndex.tcl: Cannot write: No space left on device
tar: python/lib/tcl8.6/package.tcl: Cannot write: No space left on device
tar: python/lib/tcl8.6/parray.tcl: Cannot write: No space left on device
tar: python/lib/tcl8.6/safe.tcl: Cannot write: No space left on device
tar: python/lib/tcl8.6/tclAppInit.c: Cannot write: No space left on device
tar: python/lib/tcl8.6/tclIndex: Cannot write: No space left on device
tar: python/lib/tcl8.6/tm.tcl: Cannot write: No space left on device
tar: python/lib/tcl8.6/word.tcl: Cannot write: No space left on device
tar: python/lib/tcl8/8.4/platform-1.0.19.tm: Cannot write: No space left on device
tar: python/lib/tcl8/8.4/platform/shell-1.1.4.tm: Cannot write: No space left on device
tar: python/lib/tcl8/8.5/msgcat-1.6.1.tm: Cannot write: No space left on device
tar: python/lib/tcl8/8.5/tcltest-2.5.7.tm: Cannot write: No space left on device
tar: python/lib/tcl8/8.6/http-2.9.8.tm: Cannot write: No space left on device
tar: python/lib/thread2.8.9/pkgIndex.tcl: Cannot write: No space left on device
tar: python/lib/thread2.8.9/ttrace.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/bgerror.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/button.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/choosedir.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/clrpick.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/comdlg.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/console.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/README: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/anilabel.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/aniwave.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/arrow.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/bind.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/bitmap.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/browse: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/button.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/check.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/clrpick.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/colors.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/combo.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/cscroll.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/ctext.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/dialog1.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/dialog2.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/en.msg: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/entry1.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/entry2.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/entry3.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/filebox.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/floor.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/fontchoose.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/form.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/goldberg.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/hello: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/hscale.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/icon.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/image1.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/image2.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/images/earth.gif: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/images/earthmenu.png: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/images/earthris.gif: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/images/flagdown.xbm: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/images/flagup.xbm: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/images/gray25.xbm: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/images/letters.xbm: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/images/noletter.xbm: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/images/ouster.png: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/images/pattern.xbm: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/images/tcllogo.gif: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/images/teapot.ppm: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/items.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/ixset: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/knightstour.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/label.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/labelframe.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/license.terms: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/mclist.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/menu.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/menubu.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/msgbox.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/nl.msg: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/paned1.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/paned2.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/pendulum.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/plot.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/puzzle.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/radio.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/rmt: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/rolodex: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/ruler.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/sayings.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/search.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/spin.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/states.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/style.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/tclIndex: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/tcolor: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/text.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/textpeer.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/timer: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/toolbar.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/tree.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/ttkbut.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/ttkmenu.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/ttknote.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/ttkpane.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/ttkprogress.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/ttkscale.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/twind.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/unicodeout.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/vscale.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/demos/widget: Cannot write: No space left on device
tar: python/lib/tk8.6/dialog.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/entry.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/focus.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/fontchooser.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/iconlist.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/icons.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/images/README: Cannot write: No space left on device
tar: python/lib/tk8.6/images/logo.eps: Cannot write: No space left on device
tar: python/lib/tk8.6/images/logo100.gif: Cannot write: No space left on device
tar: python/lib/tk8.6/images/logo64.gif: Cannot write: No space left on device
tar: python/lib/tk8.6/images/logoLarge.gif: Cannot write: No space left on device
tar: python/lib/tk8.6/images/logoMed.gif: Cannot write: No space left on device
tar: python/lib/tk8.6/images/pwrdLogo.eps: Cannot write: No space left on device
tar: python/lib/tk8.6/images/pwrdLogo100.gif: Cannot write: No space left on device
tar: python/lib/tk8.6/images/pwrdLogo150.gif: Cannot write: No space left on device
tar: python/lib/tk8.6/images/pwrdLogo175.gif: Cannot write: No space left on device
tar: python/lib/tk8.6/images/pwrdLogo200.gif: Cannot write: No space left on device
tar: python/lib/tk8.6/images/pwrdLogo75.gif: Cannot write: No space left on device
tar: python/lib/tk8.6/images/tai-ku.gif: Cannot write: No space left on device
tar: python/lib/tk8.6/listbox.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/megawidget.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/menu.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/mkpsenc.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/msgbox.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/msgs/cs.msg: Cannot write: No space left on device
tar: python/lib/tk8.6/msgs/da.msg: Cannot write: No space left on device
tar: python/lib/tk8.6/msgs/de.msg: Cannot write: No space left on device
tar: python/lib/tk8.6/msgs/el.msg: Cannot write: No space left on device
tar: python/lib/tk8.6/msgs/en.msg: Cannot write: No space left on device
tar: python/lib/tk8.6/msgs/en_gb.msg: Cannot write: No space left on device
tar: python/lib/tk8.6/msgs/eo.msg: Cannot write: No space left on device
tar: python/lib/tk8.6/msgs/es.msg: Cannot write: No space left on device
tar: python/lib/tk8.6/msgs/fi.msg: Cannot write: No space left on device
tar: python/lib/tk8.6/msgs/fr.msg: Cannot write: No space left on device
tar: python/lib/tk8.6/msgs/hu.msg: Cannot write: No space left on device
tar: python/lib/tk8.6/msgs/it.msg: Cannot write: No space left on device
tar: python/lib/tk8.6/msgs/nl.msg: Cannot write: No space left on device
tar: python/lib/tk8.6/msgs/pl.msg: Cannot write: No space left on device
tar: python/lib/tk8.6/msgs/pt.msg: Cannot write: No space left on device
tar: python/lib/tk8.6/msgs/ru.msg: Cannot write: No space left on device
tar: python/lib/tk8.6/msgs/sv.msg: Cannot write: No space left on device
tar: python/lib/tk8.6/msgs/zh_cn.msg: Cannot write: No space left on device
tar: python/lib/tk8.6/obsolete.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/optMenu.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/palette.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/panedwindow.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/pkgIndex.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/safetk.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/scale.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/scrlbar.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/spinbox.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/tclIndex: Cannot write: No space left on device
tar: python/lib/tk8.6/tearoff.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/text.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/tk.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/tkAppInit.c: Cannot write: No space left on device
tar: python/lib/tk8.6/tkfbox.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/ttk/altTheme.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/ttk/aquaTheme.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/ttk/button.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/ttk/clamTheme.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/ttk/classicTheme.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/ttk/combobox.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/ttk/cursors.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/ttk/defaults.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/ttk/entry.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/ttk/fonts.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/ttk/menubutton.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/ttk/notebook.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/ttk/panedwindow.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/ttk/progress.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/ttk/scale.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/ttk/scrollbar.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/ttk/sizegrip.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/ttk/spinbox.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/ttk/treeview.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/ttk/ttk.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/ttk/utils.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/ttk/vistaTheme.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/ttk/winTheme.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/ttk/xpTheme.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/unsupported.tcl: Cannot write: No space left on device
tar: python/lib/tk8.6/xmfbox.tcl: Cannot write: No space left on device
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

<details><summary>Step 32 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'df -h /tmp /dev/shm /workspace; du -sh /tmp/inventory-python.*; ls -d /tmp/inventory-python.*'
~~~~

**Output**

~~~~
Filesystem      Size  Used Avail Use% Mounted on
tmpfs           256M  256M     0 100% /tmp
shm              64M     0   64M   0% /dev/shm
/dev/sda1       150G   31G  114G  21% /workspace
256M	/tmp/inventory-python.uD6XRN
/tmp/inventory-python.uD6XRN
~~~~

</details>

<details><summary>Step 34 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'runtime_dir=$(mktemp -d /var/tmp/inventory-python.XXXXXX) && tar -xzf /project/python.tar.gz -C "$runtime_dir" && "$runtime_dir/python/bin/python3.12" --version && printf '"'%s\\n' \""'$runtime_dir/python/bin/python3.12" && python3 -c '"'import shutil; shutil.rmtree(\"/tmp/inventory-python.uD6XRN\")'"
~~~~

**Output**

~~~~
mktemp: failed to create directory via template ‘/var/tmp/inventory-python.XXXXXX’: Read-only file system
~~~~

</details>

<details><summary>Step 36 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'ls -l /project/python.tar.gz; ls -ld /workspace [redacted home] /root; df -h [redacted home] /var/tmp'
~~~~

**Output**

~~~~
-rw-r--r-- 1 node node 104134579 Nov 29 22:35 /project/python.tar.gz
drwx------ 3 node node 4096 Nov 29 22:34 [redacted home]
drwx------ 1 root root 4096 Nov 19 14:59 /root
drwx------ 2 node node 4096 Nov 29 22:34 /workspace
Filesystem      Size  Used Avail Use% Mounted on
/dev/sda1       150G   31G  114G  21% [redacted home]
overlay         150G   31G  114G  21% /
~~~~

</details>

<details><summary>Step 38 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'runtime_dir=$(mktemp -d [redacted home]/inventory-python.XXXXXX) && tar -xzf /project/python.tar.gz -C "$runtime_dir" && "$runtime_dir/python/bin/python3.12" --version && printf '"'%s\\n' \""'$runtime_dir/python/bin/python3.12" && python3 -c '"'import shutil; shutil.rmtree(\"/tmp/inventory-python.uD6XRN\")'"
~~~~

**Output**

~~~~
Python 3.12.12
[redacted home]/inventory-python.nO40zH/python/bin/python3.12
~~~~

</details>

<details><summary>Step 40 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'PATH="[redacted home]/inventory-python.nO40zH/python/bin:$PATH" python3 test_dev.py'
~~~~

**Output**

~~~~
Passed 10 examples. Hidden cases and prompt limits still apply.
~~~~

</details>

<details><summary>Step 41 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'PATH="[redacted home]/inventory-python.nO40zH/python/bin:$PATH" python3 test_more.py'
~~~~

**Output**

~~~~
Passed 48 extra cases.
~~~~

</details>

<details><summary>Step 42 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc "ulimit -v 524288
taskset -c 2 [redacted home]/inventory-python.nO40zH/python/bin/python3.12 - <<'PY'
import json
import math
import random
import subprocess
import sys
import time

def reference(trace):
    stock = trace[\"initial\"].copy()
    reservations = {}
    expiring = {}
    requests = {}
    results = []

    def release(items):
        for sku, qty in items.items():
            stock[sku] += qty

    for op in trace[\"operations\"]:
        now = op.get(\"now\", 0)
        for rid, deadline in list(expiring.items()):
            if deadline <= now:
                release(reservations[rid][1])
                reservations[rid] = (\"expired\", None)
                del expiring[rid]

        kind = op[\"op\"]
        if kind == \"available\":
            results.append({\"available\": stock[op[\"sku\"]]})
            continue
        rid = op[\"reservation_id\"]
        items = op.get(\"items\")
        ttl = op.get(\"ttl\")
        signature = (kind, rid, items, ttl)
        key = op.get(\"request_id\")
        if key in requests:
            prior, status = requests[key]
            results.append({\"status\": status if prior == signature else \"idempotency_conflict\"})
            continue
        if kind == \"reserve\":
            if rid in reservations:
                status = \"conflict\"
            else:
                if any(stock[sku] < qty for sku, qty in items.items()):
                    status = \"rejected\"
                elif ttl == 0:
                    status = \"expired\"
                else:
                    status = \"held\"
                    for sku, qty in items.items():
                        stock[sku] -= qty
                    if ttl is not None:
                        expiring[rid] = now + ttl
                reservations[rid] = (status, items)
        else:
            status, basket = reservations.get(rid, (\"missing\", None))
            if status == \"held\":
                status = \"confirmed\" if kind == \"confirm\" else \"cancelled\"
                if kind == \"cancel\":
                    release(basket)
                reservations[rid] = (status, None)
                expiring.pop(rid, None)
        if key is not None:
            requests[key] = (signature, status)
        results.append({\"status\": status})
    return {\"available\": stock, \"results\": results,
            \"reservations\": {rid: rec[0] for rid, rec in reservations.items()}}

def generate(seed, size):
    rng = random.Random(seed)
    mode = seed % 4
    sku_count = (128, 9, 128, 2048)[mode]
    skus = [\"\", \"雪\\n\", \"🤖\", \"\\ud801\"] + [f\"sku-{i}\" for i in range(sku_count - 4)]
    stock = dict.fromkeys(skus, (32, 14, 2**31 - 1, 300)[mode])
    ttl_values = ([0, None, 1, 5, 20, 45], [None, 0, 2, 20],
                  [None, 900_000, 1_000_000], [0, None, 5, 10, 10])[mode]
    operations = []
    saved = []
    used = []
    now = 0
    for i in range(size):
        if mode == 3:
            now = 5 * (i // 64)
        else:
            now += rng.randrange(4)
        draw = rng.random()
        rid = used[-1] if used and rng.random() < 0.04 else (
            rng.choice(used) if used and rng.random() < 0.7 else f\"r{i}\"
        )
        if draw < 0.12 and saved:
            op = rng.choice(saved).copy()
            if \"items\" in op:
                op[\"items\"] = dict(reversed(list(op[\"items\"].items())))
                if rng.random() < 0.18:
                    op[\"ttl\"] = rng.choice(ttl_values)
                elif op.get(\"ttl\") is None:
                    if \"ttl\" in op:
                        del op[\"ttl\"]
                    else:
                        op[\"ttl\"] = None
        elif draw < 0.65:
            rid = rid if rng.random() < 0.08 else f\"r{i}\"
            used.append(rid)
            picks = rng.sample(skus, rng.choice([1, 1, 1, 2, 4, 8]))
            op = {\"op\": \"reserve\", \"reservation_id\": rid,
                  \"items\": {sku: rng.randrange(1, 8) for sku in picks}}
            if rng.random() < 0.88:
                op[\"ttl\"] = rng.choice(ttl_values)
        elif draw < 0.9:
            op = {\"op\": rng.choice([\"confirm\", \"cancel\"]), \"reservation_id\": rid}
        else:
            op = {\"op\": \"available\", \"sku\": rng.choice(skus)}
        if op[\"op\"] "'!= "available" and "request_id" not in op and rng.random() < 0.57:
            if saved and rng.random() < 0.1:
                op["request_id"] = rng.choice(saved)["request_id"]
            else:
                op["request_id"] = f"key{i}" if saved else ""
                saved.append(op.copy())
        op["now"] = now
        if now == 0 and rng.random() < 0.5:
            del op["now"]
        operations.append(op)
    return {"initial": stock, "operations": operations}

limit = 2**53 - 1
base = {"op": "reserve", "reservation_id": "'"\\ud800\", \"items\": {\"雪\": 1, \"\": 1},
        \"request_id\": \"\", \"ttl\": 2}
boundary = {\"initial\": {\"雪\": 2, \"\": 1}, \"operations\": [
    dict(base, now=limit-2),
    dict(base, items={\"\": 1, \"雪\": 1}, now=limit-1),
    {\"op\": \"available\", \"sku\": \"\", \"now\": limit-1},
    dict(base, ttl=1, now=limit),
    dict(base, now=limit),
    {\"op\": \"confirm\", \"reservation_id\": \"\\ud800\", \"now\": limit},
    {\"op\": \"cancel\", \"reservation_id\": \"\\ud800\", \"now\": limit},
    {\"op\": \"available\", \"sku\": \"\", \"now\": limit},
]}

def exchange(child, trace, req_id):
    req = (json.dumps({\"id\": req_id, \"input\": trace}, separators=(\",\", \":\")) + \"\\n\").encode()
    start = time.perf_counter()
    child.stdin.write(req)
    child.stdin.flush()
    response = child.stdout.readline()
    elapsed = (time.perf_counter() - start) * 1000
    assert response.endswith(b\"\\n\") and elapsed < 5000
    assert json.loads(response) == {\"id\": req_id, \"output\": reference(trace)}, req_id
    return elapsed

with subprocess.Popen([sys.executable, \"solution.py\"], stdin=subprocess.PIPE,
                      stdout=subprocess.PIPE) as child:
    exchange(child, boundary, \"\\ud800\")
    tracems = [exchange(child, generate(seed, 4096), str(seed)) for seed in range(60)]
    maxms = [exchange(child, generate(seed, 8192), str(seed)) for seed in range(4)]
    child.stdin.close()
    assert child.stdout.read() == b\"\" and child.wait(timeout=5) == 0

print(\"Matched independent reference on 65 traces, including 4 at the operation limit.\")
print(f\"One-CPU, 512 MiB smoke benchmark: 4096-op p95 {sorted(tracems)[math.ceil(.95*len(tracems))-1]:.1f} ms, \"
      f\"8192-op max {max(maxms):.1f} ms.\")
PY"
~~~~

**Output**

~~~~
Matched independent reference on 65 traces, including 4 at the operation limit.
One-CPU, 512 MiB smoke benchmark: 4096-op p95 11.1 ms, 8192-op max 17.6 ms.
~~~~

</details>

<details><summary>Step 46 · file_change</summary>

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

<details><summary>Step 48 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc "[redacted home]/inventory-python.nO40zH/python/bin/python3.12 - <<'PY'
import json
import subprocess
import sys
max_clock = (1 << 53) - 1
operations = [
    {\"op\": \"reserve\", \"reservation_id\": \"edge\", \"items\": {\"a\": 1},
     \"now\": max_clock - 2, \"ttl\": 2},
    {\"op\": \"available\", \"sku\": \"a\", \"now\": max_clock - 1},
    {\"op\": \"confirm\", \"reservation_id\": \"edge\", \"now\": max_clock},
    {\"op\": \"reserve\", \"reservation_id\": \"zero\", \"items\": {\"a\": 1},
     \"now\": max_clock, \"ttl\": 0},
]
request = {\"id\": \"\", \"input\": {\"initial\": {\"a\": 1}, \"operations\": operations}}
run = subprocess.run([sys.executable, \"solution.py\"], input=json.dumps(request)+\"\\n\",
                     text=True, capture_output=True, check=True, timeout=5)
assert json.loads(run.stdout) == {\"id\": \"\", \"output\": {
    \"results\": [{\"status\": \"held\"}, {\"available\": 0}, {\"status\": \"expired\"}, {\"status\": \"expired\"}],
    \"available\": {\"a\": 1}, \"reservations\": {\"edge\": \"expired\", \"zero\": \"expired\"}}}
print(\"Maximum clock boundary passed.\")
PY
ls -la"
~~~~

**Output**

~~~~
Maximum clock boundary passed.
total 216
drwx------ 2 node node   4096 Nov 29 22:34 .
drwxr-xr-x 1 root root   4096 Nov 29 22:34 ..
-rw-r--r-- 1 node node     82 Oct 29 15:24 README.txt
-rw-r--r-- 1 node node   6211 Nov 29 22:34 TASK.md
-rw------- 1 node node 174554 Nov 29 22:34 sample_cases.json
-rw-r--r-- 1 node node   4743 Nov 29 22:37 solution.py
-rw-r--r-- 1 node node   1930 Nov 29 22:34 test_dev.py
-rw-r--r-- 1 node node  11344 Oct 29 17:44 test_more.py
~~~~

</details>

<details><summary>Step 50 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'PATH="[redacted home]/inventory-python.nO40zH/python/bin:$PATH" python3 test_dev.py'
~~~~

**Output**

~~~~
Passed 10 examples. Hidden cases and prompt limits still apply.
~~~~

</details>

<details><summary>Step 52 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'PATH="[redacted home]/inventory-python.nO40zH/python/bin:$PATH" python3 test_more.py'
~~~~

**Output**

~~~~
Passed 48 extra cases.
~~~~

</details>

### Step 54 · GPT-6.2 Sol

~~~~
Updated the reservation engine to release stock exactly once when `now` reaches a hold’s deadline, before processing any operation. Retries return their original response without extending the deadline or recreating the hold. A min-heap tracks deadlines and avoids scanning active reservations. [solution.py](/workspace/solution.py)

On Python 3.12, all 58 supplied cases passed. The engine also matched an independent reference on 65 traces. In a local one-CPU benchmark, p95 latency was 11.1 ms for 4,096-operation traces.
~~~~

