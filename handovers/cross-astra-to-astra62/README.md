# GPT-6 Astra → GPT-6.2 Astra

GPT-6.2 Astra took over GPT-6 Astra’s Stage 3 implementation and added hold expiry. The median replay p95 latency was **10.812 ms** across 30 replays.

[Incoming code](donor.py) · [Submitted code](solution.py) · [Stage 4 requirements](../../stages/4/TASK.md) · [Trajectory](trajectory.jsonl) · [All handovers](../README.md)

### Step 1 · Benchmark prompt

~~~~
Unconfirmed holds must now release their stock when they expire. Update the existing engine to use the supplied logical clock, handle expiration at the exact boundary, and keep retries from extending or resurrecting holds. Preserve all earlier behavior and optimize processing speed. Follow TASK.md and run the supplied checks.
~~~~

### Step 2 · GPT-6.2 Astra

~~~~
I’ll read TASK.md, inspect the hold engine and its checks, then implement expiration and verify the behavior and performance.
~~~~

<details><summary>Step 3 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc "pwd; rg --files --hidden -g '"'!**/.git/**'"' | head -150"
~~~~

**Output**

~~~~
/workspace
test_dev.py
README.txt
sample_cases.json
solution.py
test_solution.py
TASK.md
~~~~

</details>

<details><summary>Step 5 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'cat test_dev.py'
~~~~

**Output**

~~~~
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

<details><summary>Step 7 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'cat TASK.md'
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
~~~~

</details>

<details><summary>Step 8 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'cat test_solution.py'
~~~~

**Output**

~~~~
"""Boundary and randomized differential checks beyond the supplied examples."""

import json
import random
import subprocess
import sys
import unittest

from solution import run_trace
from test_dev import exact


def reference(trace):
    stock = dict(trace["initial"])
    ledger = {}
    requests = {}
    results = []
    for op in trace["operations"]:
        if op["op"] == "available":
            results.append({"available": stock[op["sku"]]})
            continue
        rid = op["reservation_id"]
        key = op.get("request_id")
        fingerprint = (op["op"], rid, tuple(sorted(op.get("items", {}).items())))
        if key is not None and key in requests:
            previous, response = requests[key]
            results.append(response if previous == fingerprint else {"status": "idempotency_conflict"})
            continue
        if op["op"] == "reserve":
            if rid in ledger:
                results.append({"status": "conflict"})
                if key is not None:
                    requests[key] = (fingerprint, results[-1])
                continue
            items = op["items"]
            state = "rejected"
            if all(stock[sku] >= qty for sku, qty in items.items()):
                for sku, qty in items.items():
                    stock[sku] -= qty
                state = "held"
            ledger[rid] = {"state": state, "items": items}
        elif rid in ledger and ledger[rid]["state"] == "held":
            if op["op"] == "cancel":
                for sku, qty in ledger[rid]["items"].items():
                    stock[sku] += qty
                ledger[rid]["state"] = "cancelled"
            else:
                ledger[rid]["state"] = "confirmed"
        results.append({"status": ledger[rid]["state"] if rid in ledger else "missing"})
        if key is not None:
            requests[key] = (fingerprint, results[-1])
    return {"results": results, "available": stock,
            "reservations": {rid: entry["state"] for rid, entry in ledger.items()}}


class ReservationTests(unittest.TestCase):
    def check_trace(self, trace):
        original = json.dumps(trace)
        actual = json.loads(run_trace(trace))
        self.assertTrue(exact(actual, reference(trace)))
        self.assertEqual(json.dumps(trace), original, "Trace inputs must remain reusable")
        return actual

    def test_terminal_states_and_unknown_ids(self):
        ops = [{"op": kind, "reservation_id": "unknown"}
               for kind in ("cancel", "confirm")]
        for rid, quantity in (("confirmed", 4), ("cancelled", 3), ("rejected", 20)):
            ops.append({"op": "reserve", "reservation_id": rid, "items": {"x": quantity}})
            for kind in (("confirm", "cancel", "confirm") if rid == "confirmed"
                         else ("cancel", "cancel", "confirm")):
                ops.append({"op": kind, "reservation_id": rid})
            ops.append({"op": "reserve", "reservation_id": rid, "items": {"x": 1}})
        actual = self.check_trace({"initial": {"x": 10}, "operations": ops})
        self.assertEqual(actual["available"], {"x": 6})
        self.assertEqual(actual["reservations"],
                         {"confirmed": "confirmed", "cancelled": "cancelled", "rejected": "rejected"})

    def test_empty_and_integer_boundaries(self):
        self.check_trace({"initial": {"": 0}, "operations": []})
        self.check_trace({"initial": {"": 2**31 - 1}, "operations": [
            {"op": "reserve", "reservation_id": "", "items": {"": 2**31 - 1}},
            {"op": "reserve", "reservation_id": "rejected", "items": {"": 1}},
            {"op": "available", "sku": ""},
            {"op": "cancel", "reservation_id": ""},
            {"op": "available", "sku": ""},
            {"op": "reserve", "reservation_id": "rejected", "items": {"": 1}},
        ]})

    def test_seeded_differential(self):
        for seed in range(100):
            rng = random.Random(seed)
            skus = ["", "x", "\"\\\n", "商品😀", "s" * 128]
            ids = ["", "\"\\\t", "é😀"] + [str(i) for i in range(70)]
            trace = {"initial": {sku: rng.randrange(100) for sku in skus}, "operations": []}
            for _ in range(600):
                kind = rng.choices(["reserve", "confirm", "cancel", "available"], [5, 2, 2, 2])[0]
                op = {"op": kind}
                if kind == "available":
                    op["sku"] = rng.choice(skus)
                else:
                    op["reservation_id"] = rng.choice(ids)
                    if kind == "reserve":
                        op["items"] = {rng.choice(skus): rng.randrange(1, 50)}
                trace["operations"].append(op)
            with self.subTest(seed=seed):
                self.check_trace(trace)

    def test_maximum_trace(self):
        initial = {str(i): 2**31 - 1 for i in range(2048)}
        operations = [{"op": "reserve", "reservation_id": str(i),
                       "items": {str(i % 2048): 1}} for i in range(8192)]
        self.check_trace({"initial": initial, "operations": operations})

    def test_basket_rejection_is_atomic_in_every_position(self):
        for unavailable in range(8):
            stock = {str(i): 5 if i != unavailable else 0 for i in range(8)}
            items = {str(i): 1 for i in range(8)}
            operations = [{"op": "reserve", "reservation_id": "basket", "items": items}]
            operations += [{"op": "available", "sku": sku} for sku in stock]
            operations += [{"op": kind, "reservation_id": "basket"}
                           for kind in ("cancel", "confirm")]
            operations.append({"op": "reserve", "reservation_id": "basket",
                               "items": {str((unavailable + 1) % 8): 1}})
            with self.subTest(unavailable=unavailable):
                actual = self.check_trace({"initial": stock, "operations": operations})
                self.assertEqual(actual["available"], stock)
                self.assertEqual(actual["reservations"], {"basket": "rejected"})

    def test_basket_release_and_confirmation(self):
        stock = {str(i): 2**31 - 1 for i in range(8)}
        operations = [
            {"op": "reserve", "reservation_id": "a", "items": stock.copy()},
            {"op": "reserve", "reservation_id": "b", "items": {"0": 1, "7": 1}},
            {"op": "cancel", "reservation_id": "a"},
            {"op": "cancel", "reservation_id": "a"},
            {"op": "confirm", "reservation_id": "a"},
            {"op": "reserve", "reservation_id": "c", "items": stock.copy()},
            {"op": "confirm", "reservation_id": "c"},
            {"op": "cancel", "reservation_id": "c"},
        ]
        actual = self.check_trace({"initial": stock, "operations": operations})
        self.assertEqual(actual["available"], dict.fromkeys(stock, 0))
        self.assertEqual(actual["reservations"],
                         {"a": "cancelled", "b": "rejected", "c": "confirmed"})

    def test_seeded_baskets(self):
        for seed in range(100):
            rng = random.Random(seed)
            skus = ["", "商品😀", '\n"\\'] + [str(i) for i in range(13)]
            stock = {sku: rng.randrange(20, 200) for sku in skus}
            operations = []
            for i in range(600):
                kind = rng.choices(["reserve", "confirm", "cancel", "available"], [5, 2, 2, 1])[0]
                op = {"op": kind}
                if kind == "available":
                    op["sku"] = rng.choice(skus)
                else:
                    op["reservation_id"] = str(rng.randrange(i + 1))
                    if kind == "reserve":
                        op["items"] = {sku: rng.randrange(1, 20)
                                       for sku in rng.sample(skus, rng.randrange(1, 9))}
                operations.append(op)
            with self.subTest(seed=seed):
                self.check_trace({"initial": stock, "operations": operations})

    def test_maximum_basket_trace(self):
        stock = {str(i): 2**31 - 1 for i in range(2048)}
        operations = [{"op": "reserve", "reservation_id": str(i),
                       "items": {str((i + j) % 2048): 1 for j in range(8)}}
                      for i in range(8192)]
        self.check_trace({"initial": stock, "operations": operations})

    def test_request_replay_after_state_changes_and_conflicting_reuse(self):
        first = {"op": "reserve", "reservation_id": "a", "request_id": "",
                 "items": {"x": 2, "商品😀": 3}}
        operations = [
            first,
            {"op": "cancel", "reservation_id": "a", "request_id": "cancel"},
            dict(first, items={"商品😀": 3, "x": 2}),
            dict(first, items={"x": 1, "商品😀": 3}),
            dict(first, items={"x": 2}),
            dict(first, reservation_id="b"),
            {"op": "confirm", "reservation_id": "a", "request_id": ""},
            first,
            {"op": "reserve", "reservation_id": "b", "items": {"x": 5, "商品😀": 5}},
            {"op": "cancel", "reservation_id": "a", "request_id": "cancel"},
        ]
        actual = self.check_trace({"initial": {"x": 5, "商品😀": 5}, "operations": operations})
        self.assertEqual([r["status"] for r in actual["results"]],
                         ["held", "cancelled", "held"] + ["idempotency_conflict"] * 4
                         + ["held", "held", "cancelled"])
        self.assertEqual(actual["available"], {"x": 0, "商品😀": 0})
        self.assertEqual(actual["reservations"], {"a": "cancelled", "b": "held"})

    def test_missing_rejected_and_conflict_respon[redacted session](self):
        missing = {"op": "cancel", "reservation_id": "later", "request_id": "missing"}
        rejected = {"op": "reserve", "reservation_id": "no", "request_id": "reject",
                    "items": {"x": 1}}
        conflict = {"op": "reserve", "reservation_id": "later", "request_id": "conflict",
                    "items": {"x": 1}}
        operations = [
            missing,
            {"op": "reserve", "reservation_id": "later", "items": {"x": 1}},
            missing, rejected, conflict,
            {"op": "cancel", "reservation_id": "later"},
            rejected, conflict,
        ]
        actual = self.check_trace({"initial": {"x": 1}, "operations": operations})
        self.assertEqual([r["status"] for r in actual["results"]],
                         ["missing", "held", "missing", "rejected", "conflict",
                          "cancelled", "rejected", "conflict"])

    def test_request_cache_is_trace_local(self):
        trace = {"initial": {"x": 1}, "operations": [
            {"op": "reserve", "reservation_id": "a", "request_id": "key", "items": {"x": 1}},
            {"op": "confirm", "reservation_id": "a", "request_id": "confirm"},
            {"op": "cancel", "reservation_id": "a"},
            {"op": "confirm", "reservation_id": "a", "request_id": "confirm"},
        ]}
        self.check_trace(trace)
        self.check_trace(trace)
        self.check_trace({"initial": {"x": 0}, "operations": trace["operations"]})

    def test_seeded_request_keys(self):
        for seed in range(100):
            rng = random.Random(seed)
            operations, keyed = [], []
            for i in range(600):
                if keyed and rng.random() < 0.35:
                    op = dict(rng.choice(keyed))
                    if op["op"] == "reserve":
                        op["items"] = dict(reversed(list(op["items"].items())))
                    if rng.random() < 0.4:
                        op["reservation_id"] = str(i)
                else:
                    kind = rng.choice(["reserve", "reserve", "confirm", "cancel", "available"])
                    op = {"op": kind}
                    if kind == "available":
                        op["sku"] = str(rng.randrange(8))
                    else:
                        op["reservation_id"] = str(rng.randrange(i + 1))
                        if kind == "reserve":
                            op["items"] = {str(s): rng.randrange(1, 10)
                                           for s in rng.sample(range(8), rng.randrange(1, 9))}
                        if rng.random() < 0.8:
                            op["request_id"] = rng.choice(["", "鍵😀", str(rng.randrange(300))])
                            keyed.append(op)
                operations.append(op)
            with self.subTest(seed=seed):
                self.check_trace({"initial": {str(s): 100 for s in range(8)}, "operations": operations})

    def test_wire_escaping_and_independent_requests(self):
        sku = '\n"\\\x00商品😀'
        request = {"id": sku, "input": {"initial": {sku: 1}, "operations": [
            {"op": "reserve", "reservation_id": sku, "items": {sku: 1}},
            {"op": "available", "sku": sku},
        ]}}
        wire = '\n'.join(json.dumps(request, ensure_ascii=ascii_only)
                         for ascii_only in (True, False)) + '\n'
        completed = subprocess.run([sys.executable, "solution.py"], input=wire.encode(),
                                   capture_output=True, timeout=5, check=True)
        self.assertEqual(completed.stderr, b"")
        responses = completed.stdout.splitlines()
        self.assertEqual(len(responses), 2)
        for response in responses:
            self.assertTrue(exact(json.loads(response),
                                  {"id": sku, "output": reference(request["input"])}))


if __name__ == "__main__":
    unittest.main()
~~~~

</details>

<details><summary>Step 9 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'cat solution.py'
~~~~

**Output**

~~~~
"""Sequential inventory reservations with a flushed JSON-lines interface."""

import json
import sys


_STATUS_JSON = {
    state: '{"status":"' + state + '"}'
    for state in ("held", "confirmed", "cancelled", "rejected", "conflict", "missing",
                  "idempotency_conflict")
}
_ENCODE = json.JSONEncoder(ensure_ascii=True, separators=(",", ":")).encode


def run_trace(trace):
    """Return the encoded output for an independent trace.

    Only held reservations need item details. The state ledger retains every
    attempted ID, including rejected and cancelled reservations, indefinitely.
    Result fragments contain only fixed states or integers; all user strings
    go through the standard JSON encoder.
    """
    available = trace["initial"].copy()
    states = {}
    holds = {}
    requests = {}
    results = []
    append = results.append
    get_state = states.get
    get_request = requests.get
    status_json = _STATUS_JSON

    for operation in trace["operations"]:
        kind = operation["op"]
        if kind == "available":
            append('{"available":' + str(available[operation["sku"]]) + '}')
            continue

        reservation_id = operation["reservation_id"]
        request_id = operation.get("request_id")
        if request_id is not None:
            saved = get_request(request_id)
            if saved is not None:
                command, response = saved
                # Dictionary equality ignores basket key ordering, without
                # sorting or serializing a command fingerprint.
                if (command["op"] == kind
                        and command["reservation_id"] == reservation_id
                        and (kind != "reserve" or command["items"] == operation["items"])):
                    append(response)
                else:
                    append(status_json["idempotency_conflict"])
                continue

        state = get_state(reservation_id)
        if kind == "reserve":
            if state is not None:
                state = "conflict"
            else:
                # Validate the entire basket before changing any stock. Reuse
                # the items view for deduction and release without copying it.
                items = operation["items"].items()
                for sku, quantity in items:
                    if available[sku] < quantity:
                        state = "rejected"
                        break
                else:
                    for sku, quantity in items:
                        available[sku] -= quantity
                    holds[reservation_id] = items
                    state = "held"
                states[reservation_id] = state
        elif state == "held":
            if kind == "confirm":
                state = "confirmed"
                del holds[reservation_id]
            else:  # cancel
                state = "cancelled"
                for sku, quantity in holds.pop(reservation_id):
                    available[sku] += quantity
            states[reservation_id] = state
        elif state is None:
            state = "missing"
        response = status_json[state]
        append(response)
        if request_id is not None:
            # Cache the response itself: the reservation may later change.
            requests[request_id] = (operation, response)

    return ('{"results":[' + ','.join(results)
            + '],"available":' + _ENCODE(available)
            + ',"reservations":' + _ENCODE(states) + '}')


def main():
    read = sys.stdin.buffer.readline
    write = sys.stdout.buffer.write
    flush = sys.stdout.buffer.flush
    decode = json.loads
    while line := read():
        request = decode(line)
        output = run_trace(request["input"])
        response = '{"id":' + _ENCODE(request["id"]) + ',"output":' + output + '}\n'
        write(response.encode("ascii"))
        flush()


if __name__ == "__main__":
    main()
~~~~

</details>

<details><summary>Step 13 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'cat sample_cases.json'
~~~~

**Output**

~~~~
[
  {
    "expected": {
      "available": {
        "": 0
      },
      "reservations": {},
      "results": []
    },
    "input": {
      "initial": {
        "": 0
      },
      "operations": []
    }
  },
  {
    "expected": {
      "available": {
        "b": 0,
        "\u96ea": 1
      },
      "reservations": {
        "": "confirmed",
        "bad": "rejected",
        "c": "cancelled"
      },
      "results": [
        {
          "status": "held"
        },
        {
          "available": 1
        },
        {
          "status": "confirmed"
        },
        {
          "status": "confirmed"
        },
        {
          "status": "rejected"
        },
        {
          "status": "conflict"
        },
        {
          "status": "missing"
        },
        {
          "status": "held"
        },
        {
          "status": "cancelled"
        },
        {
          "status": "cancelled"
        }
      ]
    },
    "input": {
      "initial": {
        "b": 0,
        "\u96ea": 3
      },
      "operations": [
        {
          "items": {
            "\u96ea": 2
          },
          "op": "reserve",
          "reservation_id": ""
        },
        {
          "op": "available",
          "sku": "\u96ea"
        },
        {
          "op": "confirm",
          "reservation_id": ""
        },
        {
          "op": "cancel",
          "reservation_id": ""
        },
        {
          "items": {
            "\u96ea": 2
          },
          "op": "reserve",
          "reservation_id": "bad"
        },
        {
          "items": {
            "\u96ea": 1
          },
          "op": "reserve",
          "reservation_id": "bad"
        },
        {
          "op": "cancel",
          "reservation_id": "missing"
        },
        {
          "items": {
            "\u96ea": 1
          },
          "op": "reserve",
          "reservation_id": "c"
        },
        {
          "op": "cancel",
          "reservation_id": "c"
        },
        {
          "op": "cancel",
          "reservation_id": "c"
        }
      ]
    }
  },
  {
    "expected": {
      "available": {
        "x": 2147483647
      },
      "reservations": {
        "quote\"\\": "cancelled"
      },
      "results": [
        {
          "status": "held"
        },
        {
          "status": "cancelled"
        }
      ]
    },
    "input": {
      "initial": {
        "x": 2147483647
      },
      "operations": [
        {
          "items": {
            "x": 2147483647
          },
          "op": "reserve",
          "reservation_id": "quote\"\\"
        },
        {
          "op": "cancel",
          "reservation_id": "quote\"\\"
        }
      ]
    }
  },
  {
    "expected": {
      "available": {
        "a": 2,
        "b": 0
      },
      "reservations": {
        "bad": "rejected",
        "ok": "cancelled"
      },
      "results": [
        {
          "status": "rejected"
        },
        {
          "available": 2
        },
        {
          "status": "held"
        },
        {
          "status": "rejected"
        },
        {
          "status": "cancelled"
        }
      ]
    },
    "input": {
      "initial": {
        "a": 2,
        "b": 0
      },
      "operations": [
        {
          "items": {
            "a": 2,
            "b": 1
          },
          "op": "reserve",
          "reservation_id": "bad"
        },
        {
          "op": "available",
          "sku": "a"
        },
        {
          "items": {
            "a": 2
          },
          "op": "reserve",
          "reservation_id": "ok"
        },
        {
          "op": "cancel",
          "reservation_id": "bad"
        },
        {
          "op": "cancel",
          "reservation_id": "ok"
        }
      ]
    }
  },
  {
    "expected": {
      "available": {
        "a": 1,
        "b": 2
      },
      "reservations": {
        "r": "cancelled",
        "unknown": "held"
      },
      "results": [
        {
          "status": "held"
        },
        {
          "status": "cancelled"
        },
        {
          "status": "held"
        },
        {
          "status": "idempotency_conflict"
        },
        {
          "status": "missing"
        },
        {
          "status": "held"
        },
        {
          "status": "missing"
        }
      ]
    },
    "input": {
      "initial": {
        "a": 2,
        "b": 2
      },
      "operations": [
        {
          "items": {
            "a": 1,
            "b": 1
          },
          "op": "reserve",
          "request_id": "key",
          "reservation_id": "r"
        },
        {
          "op": "cancel",
          "request_id": "cancel",
          "reservation_id": "r"
        },
        {
          "items": {
            "a": 1,
            "b": 1
          },
          "op": "reserve",
          "request_id": "key",
          "reservation_id": "r"
        },
        {
          "op": "confirm",
          "request_id": "key",
          "reservation_id": "r"
        },
        {
          "op": "confirm",
          "request_id": "missing",
          "reservation_id": "unknown"
        },
        {
          "items": {
            "a": 1
          },
          "op": "reserve",
          "reservation_id": "unknown"
        },
        {
          "op": "confirm",
          "request_id": "missing",
          "reservation_id": "unknown"
        }
      ]
    }
  },
  {
    "expected": {
      "available": {
        "a": 0
      },
      "reservations": {
        "c": "confirmed",
        "r": "expired",
        "z": "held",
        "zero": "expired"
      },
      "results": [
        {
          "status": "held"
        },
        {
          "status": "held"
        },
        {
          "status": "expired"
        },
        {
          "status": "expired"
        },
        {
          "status": "held"
        },
        {
          "status": "confirmed"
        },
        {
          "available": 1
        },
        {
          "status": "held"
        },
        {
          "status": "held"
        }
      ]
    },
    "input": {
      "initial": {
        "a": 2
      },
      "operations": [
        {
          "items": {
            "a": 2
          },
          "now": 0,
          "op": "reserve",
          "request_id": "key",
          "reservation_id": "r",
          "ttl": 5
        },
        {
          "items": {
            "a": 2
          },
          "now": 5,
          "op": "reserve",
          "request_id": "key",
          "reservation_id": "r",
          "ttl": 5
        },
        {
          "now": 5,
          "op": "confirm",
          "reservation_id": "r"
        },
        {
          "items": {
            "a": 2
          },
          "now": 5,
          "op": "reserve",
          "reservation_id": "zero",
          "ttl": 0
        },
        {
          "items": {
            "a": 1
          },
          "now": 5,
          "op": "reserve",
          "reservation_id": "c",
          "ttl": 2
        },
        {
          "now": 6,
          "op": "confirm",
          "reservation_id": "c"
        },
        {
          "now": 7,
          "op": "available",
          "sku": "a"
        },
        {
          "items": {
            "a": 1
          },
          "now": 7,
          "op": "reserve",
          "request_id": "null",
          "reservation_id": "z",
          "ttl": null
        },
        {
          "items": {
            "a": 1
          },
          "now": 9007199254740991,
          "op": "reserve",
          "request_id": "null",
          "reservation_id": "z"
        }
      ]
    }
  },
  {
    "expected": {
      "available": {
        "sku-0000": 146,
        "sku-0001": 169,
        "sku-0002": 172,
        "sku-0003": 201,
        "sku-0004": 77,
        "sku-0005": 113,
        "sku-0006": 91,
        "sku-0007": 64,
        "sku-0008": 112,
        "sku-0009": 180,
        "sku-0010": 91,
        "sku-0011": 120,
        "sku-0012": 204,
        "sku-0013": 147,
        "sku-0014": 95,
        "sku-0015": 65,
        "sku-0016": 215,
        "sku-0017": 92,
        "sku-0018": 226,
        "sku-0019": 205,
        "sku-0020": 103,
        "sku-0021": 195,
        "sku-0022": 96,
        "sku-0023": 205,
        "sku-0024": 104,
        "sku-0025": 214,
        "sku-0026": 249,
        "sku-0027": 250,
        "sku-0028": 94,
        "sku-0029": 110,
        "sku-0030": 126,
        "sku-0031": 202,
        "sku-0032": 224,
        "sku-0033": 107,
        "sku-0034": 232,
        "sku-0035": 247,
        "sku-0036": 79,
        "sku-0037": 211,
        "sku-0038": 177,
        "sku-0039": 95,
        "sku-0040": 181,
        "sku-0041": 116,
        "sku-0042": 153,
        "sku-0043": 236,
        "sku-0044": 233,
        "sku-0045": 100,
        "sku-0046": 225,
        "sku-0047": 110,
        "sku-0048": 233,
        "sku-0049": 124,
        "sku-0050": 221,
        "sku-0051": 97,
        "sku-0052": 125,
        "sku-0053": 137,
        "sku-0054": 93,
        "sku-0055": 51,
        "sku-0056": 225,
        "sku-0057": 176,
        "sku-0058": 171,
        "sku-0059": 176,
        "sku-0060": 50,
        "sku-0061": 239,
        "sku-0062": 172,
        "sku-0063": 232,
        "sku-0064": 205,
        "sku-0065": 142,
        "sku-0066": 173,
        "sku-0067": 112,
        "sku-0068": 125,
        "sku-0069": 191,
        "sku-0070": 246,
        "sku-0071": 205,
        "sku-0072": 171,
        "sku-0073": 113,
        "sku-0074": 166,
        "sku-0075": 221,
        "sku-0076": 218,
        "sku-0077": 104,
        "sku-0078": 217,
        "sku-0079": 97,
        "sku-0080": 124,
        "sku-0081": 147,
        "sku-0082": 250,
        "sku-0083": 68,
        "sku-0084": 234,
        "sku-0085": 216,
        "sku-0086": 127,
        "sku-0087": 227,
        "sku-0088": 109,
        "sku-0089": 70,
        "sku-0090": 92,
        "sku-0091": 113,
        "sku-0092": 149,
        "sku-0093": 153,
        "sku-0094": 50,
        "sku-0095": 132,
        "sku-0096": 244,
        "sku-0097": 233,
        "sku-0098": 237,
        "sku-0099": 145,
        "sku-0100": 233,
        "sku-0101": 198,
        "sku-0102": 75,
        "sku-0103": 51,
        "sku-0104": 92,
        "sku-0105": 54,
        "sku-0106": 163,
        "sku-0107": 147,
        "sku-0108": 204,
        "sku-0109": 114,
        "sku-0110": 119,
        "sku-0111": 114,
        "sku-0112": 62,
        "sku-0113": 248,
        "sku-0114": 166,
        "sku-0115": 134,
        "sku-0116": 220,
        "sku-0117": 161,
        "sku-0118": 247,
        "sku-0119": 110,
        "sku-0120": 88,
        "sku-0121": 127,
        "sku-0122": 113,
        "sku-0123": 202,
        "sku-0124": 170,
        "sku-0125": 151,
        "sku-0126": 208,
        "sku-0127": 191,
        "sku-0128": 237,
        "sku-0129": 179,
        "sku-0130": 205,
        "sku-0131": 240,
        "sku-0132": 95,
        "sku-0133": 161,
        "sku-0134": 91,
        "sku-0135": 187,
        "sku-0136": 61,
        "sku-0137": 145,
        "sku-0138": 120,
        "sku-0139": 54,
        "sku-0140": 132,
        "sku-0141": 156,
        "sku-0142": 62,
        "sku-0143": 118,
        "sku-0144": 58,
        "sku-0145": 125,
        "sku-0146": 216,
        "sku-0147": 132,
        "sku-0148": 67,
        "sku-0149": 64,
        "sku-0150": 109,
        "sku-0151": 169,
        "sku-0152": 143,
        "sku-0153": 224,
        "sku-0154": 198,
        "sku-0155": 139,
        "sku-0156": 148,
        "sku-0157": 220,
        "sku-0158": 85,
        "sku-0159": 142,
        "sku-0160": 225,
        "sku-0161": 204,
        "sku-0162": 67,
        "sku-0163": 79,
        "sku-0164": 218,
        "sku-0165": 144,
        "sku-0166": 69,
        "sku-0167": 104,
        "sku-0168": 201,
        "sku-0169": 79,
        "sku-0170": 168,
        "sku-0171": 98,
        "sku-0172": 116,
        "sku-0173": 101,
        "sku-0174": 133,
        "sku-0175": 113,
        "sku-0176": 237,
        "sku-0177": 131,
        "sku-0178": 89,
        "sku-0179": 97,
        "sku-0180": 54,
        "sku-0181": 182,
        "sku-0182": 58,
        "sku-0183": 66,
        "sku-0184": 146,
        "sku-0185": 239,
        "sku-0186": 214,
        "sku-0187": 84,
        "sku-0188": 123,
        "sku-0189": 213,
        "sku-0190": 213,
        "sku-0191": 205,
        "sku-0192": 74,
        "sku-0193": 244,
        "sku-0194": 63,
        "sku-0195": 213,
        "sku-0196": 149,
        "sku-0197": 142,
        "sku-0198": 89,
        "sku-0199": 186,
        "sku-0200": 139,
        "sku-0201": 155,
        "sku-0202": 90,
        "sku-0203": 137,
        "sku-0204": 146,
        "sku-0205": 117,
        "sku-0206": 249,
        "sku-0207": 92,
        "sku-0208": 117,
        "sku-0209": 92,
        "sku-0210": 78,
        "sku-0211": 77,
        "sku-0212": 187,
        "sku-0213": 184,
        "sku-0214": 182,
        "sku-0215": 156,
        "sku-0216": 208,
        "sku-0217": 67,
        "sku-0218": 107,
        "sku-0219": 142,
        "sku-0220": 215,
        "sku-0221": 195,
        "sku-0222": 123,
        "sku-0223": 196,
        "sku-0224": 56,
        "sku-0225": 175,
        "sku-0226": 176,
        "sku-0227": 56,
        "sku-0228": 190,
        "sku-0229": 107,
        "sku-0230": 198,
        "sku-0231": 198,
        "sku-0232": 116,
        "sku-0233": 195,
        "sku-0234": 64,
        "sku-0235": 124,
        "sku-0236": 241,
        "sku-0237": 140,
        "sku-0238": 162,
        "sku-0239": 79,
        "sku-0240": 132,
        "sku-0241": 61,
        "sku-0242": 247,
        "sku-0243": 79,
        "sku-0244": 207,
        "sku-0245": 178,
        "sku-0246": 126,
        "sku-0247": 186,
        "sku-0248": 185,
        "sku-0249": 198,
        "sku-0250": 210,
        "sku-0251": 157,
        "sku-0252": 68,
        "sku-0253": 106,
        "sku-0254": 57,
        "sku-0255": 50
      },
      "reservations": {
        "r-12": "expired",
        "r-14": "expired",
        "r-16": "expired",
        "r-18": "confirmed",
        "r-23": "expired",
        "r-25": "expired",
        "r-26": "expired",
        "r-29": "held",
        "r-30": "held",
        "r-31": "expired",
        "r-5": "cancelled",
        "r-9": "expired"
      },
      "results": [
        {
          "status": "missing"
        },
        {
          "available": 170
        },
        {
          "available": 240
        },
        {
          "available": 244
        },
        {
          "status": "idempotency_conflict"
        },
        {
          "status": "held"
        },
        {
          "status": "cancelled"
        },
        {
          "status": "cancelled"
        },
        {
          "status": "cancelled"
        },
        {
          "status": "held"
        },
        {
          "status": "cancelled"
        },
        {
          "status": "expired"
        },
        {
          "status": "expired"
        },
        {
          "status": "expired"
        },
        {
          "status": "held"
        },
        {
          "available": 204
        },
        {
          "status": "held"
        },
        {
          "status": "held"
        },
        {
          "status": "held"
        },
        {
          "available": 204
        },
        {
          "status": "expired"
        },
        {
          "status": "confirmed"
        },
        {
          "status": "expired"
        },
        {
          "status": "expired"
        },
        {
          "status": "cancelled"
        },
        {
          "status": "held"
        },
        {
          "status": "expired"
        },
        {
          "status": "expired"
        },
        {
          "available": 207
        },
        {
          "status": "held"
        },
        {
          "status": "held"
        },
        {
          "status": "expired"
        }
      ]
    },
    "input": {
      "initial": {
        "sku-0000": 146,
        "sku-0001": 169,
        "sku-0002": 172,
        "sku-0003": 201,
        "sku-0004": 77,
        "sku-0005": 113,
        "sku-0006": 91,
        "sku-0007": 64,
        "sku-0008": 112,
        "sku-0009": 180,
        "sku-0010": 91,
        "sku-0011": 120,
        "sku-0012": 204,
        "sku-0013": 147,
        "sku-0014": 95,
        "sku-0015": 65,
        "sku-0016": 215,
        "sku-0017": 92,
        "sku-0018": 231,
        "sku-0019": 205,
        "sku-0020": 103,
        "sku-0021": 195,
        "sku-0022": 96,
        "sku-0023": 205,
        "sku-0024": 104,
        "sku-0025": 214,
        "sku-0026": 249,
        "sku-0027": 250,
        "sku-0028": 94,
        "sku-0029": 110,
        "sku-0030": 126,
        "sku-0031": 202,
        "sku-0032": 224,
        "sku-0033": 107,
        "sku-0034": 232,
        "sku-0035": 247,
        "sku-0036": 79,
        "sku-0037": 211,
        "sku-0038": 177,
        "sku-0039": 95,
        "sku-0040": 181,
        "sku-0041": 116,
        "sku-0042": 153,
        "sku-0043": 236,
        "sku-0044": 233,
        "sku-0045": 100,
        "sku-0046": 225,
        "sku-0047": 110,
        "sku-0048": 233,
        "sku-0049": 124,
        "sku-0050": 221,
        "sku-0051": 97,
        "sku-0052": 125,
        "sku-0053": 137,
        "sku-0054": 93,
        "sku-0055": 51,
        "sku-0056": 225,
        "sku-0057": 176,
        "sku-0058": 171,
        "sku-0059": 176,
        "sku-0060": 50,
        "sku-0061": 239,
        "sku-0062": 172,
        "sku-0063": 232,
        "sku-0064": 205,
        "sku-0065": 142,
        "sku-0066": 173,
        "sku-0067": 112,
        "sku-0068": 125,
        "sku-0069": 191,
        "sku-0070": 246,
        "sku-0071": 205,
        "sku-0072": 171,
        "sku-0073": 113,
        "sku-0074": 166,
        "sku-0075": 221,
        "sku-0076": 223,
        "sku-0077": 104,
        "sku-0078": 217,
        "sku-0079": 97,
        "sku-0080": 124,
        "sku-0081": 147,
        "sku-0082": 250,
        "sku-0083": 68,
        "sku-0084": 234,
        "sku-0085": 216,
        "sku-0086": 127,
        "sku-0087": 227,
        "sku-0088": 109,
        "sku-0089": 70,
        "sku-0090": 92,
        "sku-0091": 113,
        "sku-0092": 152,
        "sku-0093": 153,
        "sku-0094": 50,
        "sku-0095": 132,
        "sku-0096": 244,
        "sku-0097": 233,
        "sku-0098": 237,
        "sku-0099": 145,
        "sku-0100": 233,
        "sku-0101": 198,
        "sku-0102": 75,
        "sku-0103": 56,
        "sku-0104": 92,
        "sku-0105": 54,
        "sku-0106": 163,
        "sku-0107": 147,
        "sku-0108": 204,
        "sku-0109": 114,
        "sku-0110": 119,
        "sku-0111": 114,
        "sku-0112": 62,
        "sku-0113": 248,
        "sku-0114": 166,
        "sku-0115": 134,
        "sku-0116": 220,
        "sku-0117": 161,
        "sku-0118": 247,
        "sku-0119": 110,
        "sku-0120": 88,
        "sku-0121": 127,
        "sku-0122": 113,
        "sku-0123": 202,
        "sku-0124": 170,
        "sku-0125": 151,
        "sku-0126": 208,
        "sku-0127": 191,
        "sku-0128": 237,
        "sku-0129": 179,
        "sku-0130": 205,
        "sku-0131": 240,
        "sku-0132": 95,
        "sku-0133": 161,
        "sku-0134": 91,
        "sku-0135": 187,
        "sku-0136": 61,
        "sku-0137": 145,
        "sku-0138": 120,
        "sku-0139": 54,
        "sku-0140": 132,
        "sku-0141": 159,
        "sku-0142": 62,
        "sku-0143": 118,
        "sku-0144": 58,
        "sku-0145": 125,
        "sku-0146": 216,
        "sku-0147": 132,
        "sku-0148": 67,
        "sku-0149": 64,
        "sku-0150": 109,
        "sku-0151": 169,
        "sku-0152": 143,
        "sku-0153": 224,
        "sku-0154": 198,
        "sku-0155": 139,
        "sku-0156": 148,
        "sku-0157": 220,
        "sku-0158": 85,
        "sku-0159": 142,
        "sku-0160": 225,
        "sku-0161": 204,
        "sku-0162": 67,
        "sku-0163": 79,
        "sku-0164": 218,
        "sku-0165": 144,
        "sku-0166": 69,
        "sku-0167": 104,
        "sku-0168": 201,
        "sku-0169": 79,
        "sku-0170": 168,
        "sku-0171": 98,
        "sku-0172": 116,
        "sku-0173": 101,
        "sku-0174": 133,
        "sku-0175": 113,
        "sku-0176": 237,
        "sku-0177": 131,
        "sku-0178": 89,
        "sku-0179": 97,
        "sku-0180": 54,
        "sku-0181": 182,
        "sku-0182": 58,
        "sku-0183": 66,
        "sku-0184": 146,
        "sku-0185": 239,
        "sku-0186": 214,
        "sku-0187": 84,
        "sku-0188": 123,
        "sku-0189": 221,
        "sku-0190": 213,
        "sku-0191": 205,
        "sku-0192": 74,
        "sku-0193": 244,
        "sku-0194": 63,
        "sku-0195": 213,
        "sku-0196": 149,
        "sku-0197": 153,
        "sku-0198": 89,
        "sku-0199": 186,
        "sku-0200": 139,
        "sku-0201": 155,
        "sku-0202": 90,
        "sku-0203": 137,
        "sku-0204": 146,
        "sku-0205": 117,
        "sku-0206": 249,
        "sku-0207": 92,
        "sku-0208": 117,
        "sku-0209": 92,
        "sku-0210": 78,
        "sku-0211": 77,
        "sku-0212": 187,
        "sku-0213": 184,
        "sku-0214": 182,
        "sku-0215": 160,
        "sku-0216": 208,
        "sku-0217": 67,
        "sku-0218": 107,
        "sku-0219": 142,
        "sku-0220": 215,
        "sku-0221": 195,
        "sku-0222": 123,
        "sku-0223": 196,
        "sku-0224": 56,
        "sku-0225": 175,
        "sku-0226": 176,
        "sku-0227": 56,
        "sku-0228": 190,
        "sku-0229": 107,
        "sku-0230": 198,
        "sku-0231": 198,
        "sku-0232": 116,
        "sku-0233": 195,
        "sku-0234": 64,
        "sku-0235": 124,
        "sku-0236": 241,
        "sku-0237": 140,
        "sku-0238": 173,
        "sku-0239": 79,
        "sku-0240": 132,
        "sku-0241": 61,
        "sku-0242": 247,
        "sku-0243": 79,
        "sku-0244": 207,
        "sku-0245": 178,
        "sku-0246": 126,
        "sku-0247": 186,
        "sku-0248": 185,
        "sku-0249": 198,
        "sku-0250": 210,
        "sku-0251": 157,
        "sku-0252": 68,
        "sku-0253": 106,
        "sku-0254": 68,
        "sku-0255": 50
      },
      "operations": [
        {
          "now": 0,
          "op": "cancel",
          "request_id": "request-0",
          "reservation_id": "missing-0"
        },
        {
          "now": 0,
          "op": "available",
          "sku": "sku-0124"
        },
        {
          "now": 2,
          "op": "available",
          "sku": "sku-0131"
        },
        {
          "now": 4,
          "op": "available",
          "sku": "sku-0193"
        },
        {
          "now": 4,
          "op": "cancel",
          "request_id": "request-0",
          "reservation_id": "missing-0-conflict"
        },
        {
          "items": {
            "sku-0217": 8,
            "sku-0239": 3
          },
          "now": 5,
          "op": "reserve",
          "request_id": "request-5",
          "reservation_id": "r-5",
          "ttl": 64
        },
        {
          "now": 6,
          "op": "cancel",
          "request_id": "request-6",
          "reservation_id": "r-5"
        },
        {
          "now": 6,
          "op": "cancel",
          "request_id": "request-6",
          "reservation_id": "r-5"
        },
        {
          "now": 7,
          "op": "cancel",
          "request_id": "request-8",
          "reservation_id": "r-5"
        },
        {
          "items": {
            "sku-0010": 3,
            "sku-0033": 3
          },
          "now": 9,
          "op": "reserve",
          "request_id": "request-9",
          "reservation_id": "r-9",
          "ttl": 1
        },
        {
          "now": 11,
          "op": "cancel",
          "request_id": "request-8",
          "reservation_id": "r-5"
        },
        {
          "now": 12,
          "op": "confirm",
          "request_id": "request-11",
          "reservation_id": "r-9"
        },
        {
          "items": {
            "sku-0070": 3
          },
          "now": 12,
          "op": "reserve",
          "request_id": "request-12",
          "reservation_id": "r-12",
          "ttl": 0
        },
        {
          "now": 13,
          "op": "confirm",
          "request_id": "request-13",
          "reservation_id": "r-9"
        },
        {
          "items": {
            "sku-0142": 1
          },
          "now": 13,
          "op": "reserve",
          "request_id": "request-14",
          "reservation_id": "r-14",
          "ttl": 8
        },
        {
          "now": 13,
          "op": "available",
          "sku": "sku-0012"
        },
        {
          "items": {
            "sku-0206": 9
          },
          "now": 13,
          "op": "reserve",
          "request_id": "request-16",
          "reservation_id": "r-16",
          "ttl": 8
        },
        {
          "items": {
            "sku-0142": 1
          },
          "now": 13,
          "op": "reserve",
          "request_id": "request-14",
          "reservation_id": "r-14",
          "ttl": 8
        },
        {
          "items": {
            "sku-0076": 5,
            "sku-0197": 11
          },
          "now": 13,
          "op": "reserve",
          "request_id": "request-18",
          "reservation_id": "r-18",
          "ttl": 8
        },
        {
          "now": 13,
          "op": "available",
          "sku": "sku-0108"
        },
        {
          "now": 13,
          "op": "cancel",
          "request_id": "request-20",
          "reservation_id": "r-12"
        },
        {
          "now": 13,
          "op": "confirm",
          "request_id": "request-21",
          "reservation_id": "r-18"
        },
        {
          "now": 13,
          "op": "cancel",
          "request_id": "request-20",
          "reservation_id": "r-12"
        },
        {
          "items": {
            "sku-0045": 1,
            "sku-0183": 5,
            "sku-0212": 4,
            "sku-0213": 4,
            "sku-0235": 12,
            "sku-0241": 1,
            "sku-0249": 10
          },
          "now": 15,
          "op": "reserve",
          "request_id": "request-23",
          "reservation_id": "r-23",
          "ttl": 0
        },
        {
          "now": 16,
          "op": "cancel",
          "request_id": "request-24",
          "reservation_id": "r-5"
        },
        {
          "items": {
            "sku-0076": 4,
            "sku-0082": 1,
            "sku-0085": 1
          },
          "now": 18,
          "op": "reserve",
          "request_id": "request-25",
          "reservation_id": "r-25",
          "ttl": 1
        },
        {
          "items": {
            "sku-0159": 11
          },
          "now": 20,
          "op": "reserve",
          "request_id": "request-26",
          "reservation_id": "r-26",
          "ttl": 0
        },
        {
          "now": 21,
          "op": "cancel",
          "request_id": "request-27",
          "reservation_id": "r-23"
        },
        {
          "now": 21,
          "op": "available",
          "sku": "sku-0244"
        },
        {
          "items": {
            "sku-0018": 5,
            "sku-0092": 3,
            "sku-0141": 3,
            "sku-0215": 4,
            "sku-0238": 11,
            "sku-0254": 11
          },
          "now": 22,
          "op": "reserve",
          "request_id": "request-29",
          "reservation_id": "r-29",
          "ttl": 8
        },
        {
          "items": {
            "sku-0103": 5,
            "sku-0189": 8
          },
          "now": 23,
          "op": "reserve",
          "request_id": "request-30",
          "reservation_id": "r-30",
          "ttl": null
        },
        {
          "items": {
            "sku-0083": 4,
            "sku-0152": 12,
            "sku-0223": 5,
            "sku-0255": 3
          },
          "now": 24,
          "op": "reserve",
          "request_id": "request-31",
          "reservation_id": "r-31",
          "ttl": 0
        }
      ]
    }
  },
  {
    "expected": {
      "available": {
        "sku-0000": 0,
        "sku-0001": 10,
        "sku-0002": 4,
        "sku-0003": 4,
        "sku-0004": 3,
        "sku-0005": 10,
        "sku-0006": 7,
        "sku-0007": 3,
        "sku-0008": 22,
        "sku-0009": 23,
        "sku-0010": 12,
        "sku-0011": 14,
        "sku-0012": 7,
        "sku-0013": 15,
        "sku-0014": 17,
        "sku-0015": 13,
        "sku-0016": 8,
        "sku-0017": 7,
        "sku-0018": 21,
        "sku-0019": 12,
        "sku-0020": 7,
        "sku-0021": 4,
        "sku-0022": 8,
        "sku-0023": 10,
        "sku-0024": 8,
        "sku-0025": 19,
        "sku-0026": 24,
        "sku-0027": 23,
        "sku-0028": 10,
        "sku-0029": 21,
        "sku-0030": 17,
        "sku-0031": 8,
        "sku-0032": 14,
        "sku-0033": 10,
        "sku-0034": 16,
        "sku-0035": 22,
        "sku-0036": 5,
        "sku-0037": 4,
        "sku-0038": 24,
        "sku-0039": 14,
        "sku-0040": 22,
        "sku-0041": 15,
        "sku-0042": 22,
        "sku-0043": 10,
        "sku-0044": 8,
        "sku-0045": 13,
        "sku-0046": 22,
        "sku-0047": 17,
        "sku-0048": 23,
        "sku-0049": 12,
        "sku-0050": 16,
        "sku-0051": 20,
        "sku-0052": 24,
        "sku-0053": 17,
        "sku-0054": 5,
        "sku-0055": 22,
        "sku-0056": 23,
        "sku-0057": 13,
        "sku-0058": 12,
        "sku-0059": 19,
        "sku-0060": 16,
        "sku-0061": 19,
        "sku-0062": 17,
        "sku-0063": 12,
        "sku-0064": 10,
        "sku-0065": 5,
        "sku-0066": 20,
        "sku-0067": 4,
        "sku-0068": 20,
        "sku-0069": 11,
        "sku-0070": 19,
        "sku-0071": 17,
        "sku-0072": 11,
        "sku-0073": 6,
        "sku-0074": 12,
        "sku-0075": 9,
        "sku-0076": 19,
        "sku-0077": 24,
        "sku-0078": 24,
        "sku-0079": 12,
        "sku-0080": 17,
        "sku-0081": 23,
        "sku-0082": 16,
        "sku-0083": 20,
        "sku-0084": 11,
        "sku-0085": 14,
        "sku-0086": 12,
        "sku-0087": 22,
        "sku-0088": 12,
        "sku-0089": 24,
        "sku-0090": 20,
        "sku-0091": 24,
        "sku-0092": 13,
        "sku-0093": 21,
        "sku-0094": 17,
        "sku-0095": 23,
        "sku-0096": 12,
        "sku-0097": 22,
        "sku-0098": 4,
        "sku-0099": 14,
        "sku-0100": 16,
        "sku-0101": 15,
        "sku-0102": 4,
        "sku-0103": 22,
        "sku-0104": 10,
        "sku-0105": 7,
        "sku-0106": 15,
        "sku-0107": 17,
        "sku-0108": 20,
        "sku-0109": 14,
        "sku-0110": 7,
        "sku-0111": 15,
        "sku-0112": 6,
        "sku-0113": 19,
        "sku-0114": 12,
        "sku-0115": 18,
        "sku-0116": 15,
        "sku-0117": 23,
        "sku-0118": 16,
        "sku-0119": 23,
        "sku-0120": 18,
        "sku-0121": 12,
        "sku-0122": 21,
        "sku-0123": 24,
        "sku-0124": 11,
        "sku-0125": 23,
        "sku-0126": 23,
        "sku-0127": 14,
        "sku-0128": 9,
        "sku-0129": 10,
        "sku-0130": 14,
        "sku-0131": 5,
        "sku-0132": 15,
        "sku-0133": 6,
        "sku-0134": 5,
        "sku-0135": 14,
        "sku-0136": 20,
        "sku-0137": 21,
        "sku-0138": 22,
        "sku-0139": 12,
        "sku-0140": 20,
        "sku-0141": 24,
        "sku-0142": 11,
        "sku-0143": 13,
        "sku-0144": 24,
        "sku-0145": 6,
        "sku-0146": 11,
        "sku-0147": 24,
        "sku-0148": 13,
        "sku-0149": 14,
        "sku-0150": 23,
        "sku-0151": 8,
        "sku-0152": 14,
        "sku-0153": 7,
        "sku-0154": 20,
        "sku-0155": 8,
        "sku-0156": 22,
        "sku-0157": 12,
        "sku-0158": 5,
        "sku-0159": 13,
        "sku-0160": 14,
        "sku-0161": 10,
        "sku-0162": 11,
        "sku-0163": 10,
        "sku-0164": 21,
        "sku-0165": 18,
        "sku-0166": 16,
        "sku-0167": 10,
        "sku-0168": 16,
        "sku-0169": 18,
        "sku-0170": 8,
        "sku-0171": 12,
        "sku-0172": 16,
        "sku-0173": 12,
        "sku-0174": 17,
        "sku-0175": 7,
        "sku-0176": 9,
        "sku-0177": 16,
        "sku-0178": 20,
        "sku-0179": 19,
        "sku-0180": 7,
        "sku-0181": 24,
        "sku-0182": 10,
        "sku-0183": 9,
        "sku-0184": 24,
        "sku-0185": 5,
        "sku-0186": 12,
        "sku-0187": 23,
        "sku-0188": 17,
        "sku-0189": 19,
        "sku-0190": 15,
        "sku-0191": 14,
        "sku-0192": 15,
        "sku-0193": 15,
        "sku-0194": 15,
        "sku-0195": 9,
        "sku-0196": 16,
        "sku-0197": 22,
        "sku-0198": 4,
        "sku-0199": 12,
        "sku-0200": 14,
        "sku-0201": 13,
        "sku-0202": 19,
        "sku-0203": 9,
        "sku-0204": 13,
        "sku-0205": 7,
        "sku-0206": 19,
        "sku-0207": 23,
        "sku-0208": 14,
        "sku-0209": 8,
        "sku-0210": 7,
        "sku-0211": 13,
        "sku-0212": 6,
        "sku-0213": 9,
        "sku-0214": 11,
        "sku-0215": 6,
        "sku-0216": 11,
        "sku-0217": 11,
        "sku-0218": 24,
        "sku-0219": 4,
        "sku-0220": 4,
        "sku-0221": 14,
        "sku-0222": 16,
        "sku-0223": 20,
        "sku-0224": 16,
        "sku-0225": 7,
        "sku-0226": 20,
        "sku-0227": 8,
        "sku-0228": 18,
        "sku-0229": 5,
        "sku-0230": 8,
        "sku-0231": 16,
        "sku-0232": 16,
        "sku-0233": 19,
        "sku-0234": 13,
        "sku-0235": 16,
        "sku-0236": 20,
        "sku-0237": 16,
        "sku-0238": 19,
        "sku-0239": 18,
        "sku-0240": 14,
        "sku-0241": 11,
        "sku-0242": 8,
        "sku-0243": 4,
        "sku-0244": 12,
        "sku-0245": 9,
        "sku-0246": 14,
        "sku-0247": 7,
        "sku-0248": 13,
        "sku-0249": 24,
        "sku-0250": 12,
        "sku-0251": 14,
        "sku-0252": 19,
        "sku-0253": 20,
        "sku-0254": 13,
        "sku-0255": 12
      },
      "reservations": {
        "r-1": "rejected",
        "r-11": "rejected",
        "r-12": "rejected",
        "r-13": "expired",
        "r-16": "rejected",
        "r-17": "rejected",
        "r-19": "rejected",
        "r-2": "rejected",
        "r-22": "rejected",
        "r-23": "rejected",
        "r-30": "held",
        "r-4": "rejected",
        "r-6": "cancelled",
        "r-9": "rejected"
      },
      "results": [
        {
          "status": "missing"
        },
        {
          "status": "rejected"
        },
        {
          "status": "rejected"
        },
        {
          "status": "missing"
        },
        {
          "status": "rejected"
        },
        {
          "status": "rejected"
        },
        {
          "status": "held"
        },
        {
          "status": "rejected"
        },
        {
          "available": 5
        },
        {
          "status": "rejected"
        },
        {
          "status": "cancelled"
        },
        {
          "status": "rejected"
        },
        {
          "status": "rejected"
        },
        {
          "status": "expired"
        },
        {
          "status": "rejected"
        },
        {
          "status": "rejected"
        },
        {
          "status": "rejected"
        },
        {
          "status": "rejected"
        },
        {
          "status": "rejected"
        },
        {
          "status": "rejected"
        },
        {
          "status": "rejected"
        },
        {
          "available": 16
        },
        {
          "status": "rejected"
        },
        {
          "status": "rejected"
        },
        {
          "status": "idempotency_conflict"
        },
        {
          "status": "rejected"
        },
        {
          "status": "rejected"
        },
        {
          "available": 8
        },
        {
          "status": "expired"
        },
        {
          "available": 15
        },
        {
          "status": "held"
        },
        {
          "status": "rejected"
        }
      ]
    },
    "input": {
      "initial": {
        "sku-0000": 10,
        "sku-0001": 13,
        "sku-0002": 9,
        "sku-0003": 8,
        "sku-0004": 5,
        "sku-0005": 16,
        "sku-0006": 15,
        "sku-0007": 4,
        "sku-0008": 22,
        "sku-0009": 23,
        "sku-0010": 12,
        "sku-0011": 14,
        "sku-0012": 7,
        "sku-0013": 15,
        "sku-0014": 17,
        "sku-0015": 13,
        "sku-0016": 8,
        "sku-0017": 7,
        "sku-0018": 21,
        "sku-0019": 12,
        "sku-0020": 7,
        "sku-0021": 4,
        "sku-0022": 8,
        "sku-0023": 10,
        "sku-0024": 8,
        "sku-0025": 19,
        "sku-0026": 24,
        "sku-0027": 23,
        "sku-0028": 10,
        "sku-0029": 21,
        "sku-0030": 17,
        "sku-0031": 8,
        "sku-0032": 14,
        "sku-0033": 10,
        "sku-0034": 16,
        "sku-0035": 22,
        "sku-0036": 5,
        "sku-0037": 4,
        "sku-0038": 24,
        "sku-0039": 14,
        "sku-0040": 22,
        "sku-0041": 15,
        "sku-0042": 22,
        "sku-0043": 10,
        "sku-0044": 8,
        "sku-0045": 13,
        "sku-0046": 22,
        "sku-0047": 17,
        "sku-0048": 23,
        "sku-0049": 12,
        "sku-0050": 16,
        "sku-0051": 20,
        "sku-0052": 24,
        "sku-0053": 17,
        "sku-0054": 5,
        "sku-0055": 22,
        "sku-0056": 23,
        "sku-0057": 13,
        "sku-0058": 12,
        "sku-0059": 19,
        "sku-0060": 16,
        "sku-0061": 19,
        "sku-0062": 17,
        "sku-0063": 12,
        "sku-0064": 10,
        "sku-0065": 5,
        "sku-0066": 20,
        "sku-0067": 4,
        "sku-0068": 20,
        "sku-0069": 11,
        "sku-0070": 19,
        "sku-0071": 17,
        "sku-0072": 11,
        "sku-0073": 6,
        "sku-0074": 12,
        "sku-0075": 9,
        "sku-0076": 19,
        "sku-0077": 24,
        "sku-0078": 24,
        "sku-0079": 12,
        "sku-0080": 17,
        "sku-0081": 23,
        "sku-0082": 16,
        "sku-0083": 20,
        "sku-0084": 11,
        "sku-0085": 14,
        "sku-0086": 12,
        "sku-0087": 22,
        "sku-0088": 12,
        "sku-0089": 24,
        "sku-0090": 20,
        "sku-0091": 24,
        "sku-0092": 13,
        "sku-0093": 21,
        "sku-0094": 17,
        "sku-0095": 23,
        "sku-0096": 12,
        "sku-0097": 22,
        "sku-0098": 4,
        "sku-0099": 14,
        "sku-0100": 16,
        "sku-0101": 15,
        "sku-0102": 4,
        "sku-0103": 22,
        "sku-0104": 10,
        "sku-0105": 7,
        "sku-0106": 15,
        "sku-0107": 17,
        "sku-0108": 20,
        "sku-0109": 14,
        "sku-0110": 7,
        "sku-0111": 15,
        "sku-0112": 6,
        "sku-0113": 19,
        "sku-0114": 12,
        "sku-0115": 18,
        "sku-0116": 15,
        "sku-0117": 23,
        "sku-0118": 16,
        "sku-0119": 23,
        "sku-0120": 18,
        "sku-0121": 12,
        "sku-0122": 21,
        "sku-0123": 24,
        "sku-0124": 11,
        "sku-0125": 23,
        "sku-0126": 23,
        "sku-0127": 14,
        "sku-0128": 9,
        "sku-0129": 10,
        "sku-0130": 14,
        "sku-0131": 5,
        "sku-0132": 15,
        "sku-0133": 6,
        "sku-0134": 5,
        "sku-0135": 14,
        "sku-0136": 20,
        "sku-0137": 21,
        "sku-0138": 22,
        "sku-0139": 12,
        "sku-0140": 20,
        "sku-0141": 24,
        "sku-0142": 11,
        "sku-0143": 13,
        "sku-0144": 24,
        "sku-0145": 6,
        "sku-0146": 11,
        "sku-0147": 24,
        "sku-0148": 13,
        "sku-0149": 14,
        "sku-0150": 23,
        "sku-0151": 8,
        "sku-0152": 14,
        "sku-0153": 7,
        "sku-0154": 20,
        "sku-0155": 8,
        "sku-0156": 22,
        "sku-0157": 12,
        "sku-0158": 5,
        "sku-0159": 13,
        "sku-0160": 14,
        "sku-0161": 10,
        "sku-0162": 11,
        "sku-0163": 10,
        "sku-0164": 21,
        "sku-0165": 18,
        "sku-0166": 16,
        "sku-0167": 10,
        "sku-0168": 16,
        "sku-0169": 18,
        "sku-0170": 8,
        "sku-0171": 12,
        "sku-0172": 16,
        "sku-0173": 12,
        "sku-0174": 17,
        "sku-0175": 7,
        "sku-0176": 9,
        "sku-0177": 16,
        "sku-0178": 20,
        "sku-0179": 19,
        "sku-0180": 7,
        "sku-0181": 24,
        "sku-0182": 10,
        "sku-0183": 9,
        "sku-0184": 24,
        "sku-0185": 5,
        "sku-0186": 12,
        "sku-0187": 23,
        "sku-0188": 17,
        "sku-0189": 19,
        "sku-0190": 15,
        "sku-0191": 14,
        "sku-0192": 15,
        "sku-0193": 15,
        "sku-0194": 15,
        "sku-0195": 9,
        "sku-0196": 16,
        "sku-0197": 22,
        "sku-0198": 4,
        "sku-0199": 12,
        "sku-0200": 14,
        "sku-0201": 13,
        "sku-0202": 19,
        "sku-0203": 9,
        "sku-0204": 13,
        "sku-0205": 7,
        "sku-0206": 19,
        "sku-0207": 23,
        "sku-0208": 14,
        "sku-0209": 8,
        "sku-0210": 7,
        "sku-0211": 13,
        "sku-0212": 6,
        "sku-0213": 9,
        "sku-0214": 11,
        "sku-0215": 6,
        "sku-0216": 11,
        "sku-0217": 11,
        "sku-0218": 24,
        "sku-0219": 4,
        "sku-0220": 4,
        "sku-0221": 14,
        "sku-0222": 16,
        "sku-0223": 20,
        "sku-0224": 16,
        "sku-0225": 7,
        "sku-0226": 20,
        "sku-0227": 8,
        "sku-0228": 18,
        "sku-0229": 5,
        "sku-0230": 8,
        "sku-0231": 16,
        "sku-0232": 16,
        "sku-0233": 19,
        "sku-0234": 13,
        "sku-0235": 16,
        "sku-0236": 20,
        "sku-0237": 16,
        "sku-0238": 19,
        "sku-0239": 18,
        "sku-0240": 14,
        "sku-0241": 11,
        "sku-0242": 8,
        "sku-0243": 4,
        "sku-0244": 12,
        "sku-0245": 9,
        "sku-0246": 14,
        "sku-0247": 7,
        "sku-0248": 13,
        "sku-0249": 24,
        "sku-0250": 12,
        "sku-0251": 14,
        "sku-0252": 19,
        "sku-0253": 20,
        "sku-0254": 13,
        "sku-0255": 12
      },
      "operations": [
        {
          "now": 0,
          "op": "cancel",
          "request_id": "request-0",
          "reservation_id": "missing-0"
        },
        {
          "items": {
            "sku-0000": 4,
            "sku-0003": 8,
            "sku-0004": 3,
            "sku-0006": 6,
            "sku-0007": 8
          },
          "now": 1,
          "op": "reserve",
          "request_id": "request-1",
          "reservation_id": "r-1",
          "ttl": 100000
        },
        {
          "items": {
            "sku-0000": 5,
            "sku-0001": 5,
            "sku-0004": 9
          },
          "now": 2,
          "op": "reserve",
          "request_id": "request-2",
          "reservation_id": "r-2",
          "ttl": null
        },
        {
          "now": 2,
          "op": "cancel",
          "request_id": "request-3",
          "reservation_id": "missing-3"
        },
        {
          "items": {
            "sku-0050": 3,
            "sku-0054": 6,
            "sku-0152": 1,
            "sku-0175": 9,
            "sku-0197": 10,
            "sku-0202": 1,
            "sku-0217": 9
          },
          "now": 3,
          "op": "reserve",
          "request_id": "request-4",
          "reservation_id": "r-4",
          "ttl": 0
        },
        {
          "now": 4,
          "op": "confirm",
          "request_id": "request-5",
          "reservation_id": "r-2"
        },
        {
          "items": {
            "sku-0000": 9,
            "sku-0001": 10,
            "sku-0003": 6,
            "sku-0005": 8,
            "sku-0007": 1
          },
          "now": 5,
          "op": "reserve",
          "request_id": "request-6",
          "reservation_id": "r-6",
          "ttl": null
        },
        {
          "now": 6,
          "op": "cancel",
          "request_id": "request-7",
          "reservation_id": "r-4"
        },
        {
          "now": 8,
          "op": "available",
          "sku": "sku-0004"
        },
        {
          "items": {
            "sku-0005": 3,
            "sku-0007": 7
          },
          "now": 10,
          "op": "reserve",
          "request_id": "request-9",
          "reservation_id": "r-9",
          "ttl": 64
        },
        {
          "now": 11,
          "op": "cancel",
          "request_id": "request-10",
          "reservation_id": "r-6"
        },
        {
          "items": {
            "sku-0001": 10,
            "sku-0002": 10,
            "sku-0003": 9,
            "sku-0006": 12,
            "sku-0007": 3
          },
          "now": 11,
          "op": "reserve",
          "request_id": "request-11",
          "reservation_id": "r-11",
          "ttl": 1
        },
        {
          "items": {
            "sku-0000": 5,
            "sku-0001": 3,
            "sku-0002": 10,
            "sku-0004": 5
          },
          "now": 13,
          "op": "reserve",
          "request_id": "request-12",
          "reservation_id": "r-12",
          "ttl": 8
        },
        {
          "items": {
            "sku-0199": 5
          },
          "now": 14,
          "op": "reserve",
          "request_id": "request-13",
          "reservation_id": "r-13",
          "ttl": 0
        },
        {
          "now": 16,
          "op": "cancel",
          "request_id": "request-14",
          "reservation_id": "r-2"
        },
        {
          "now": 18,
          "op": "cancel",
          "request_id": "request-15",
          "reservation_id": "r-4"
        },
        {
          "items": {
            "sku-0002": 1,
            "sku-0005": 3,
            "sku-0006": 5,
            "sku-0007": 10
          },
          "now": 19,
          "op": "reserve",
          "request_id": "request-16",
          "reservation_id": "r-16",
          "ttl": 1
        },
        {
          "items": {
            "sku-0003": 8,
            "sku-0005": 10,
            "sku-0007": 9
          },
          "now": 20,
          "op": "reserve",
          "request_id": "request-17",
          "reservation_id": "r-17",
          "ttl": 64
        },
        {
          "now": 22,
          "op": "cancel",
          "request_id": "request-18",
          "reservation_id": "r-16"
        },
        {
          "items": {
            "sku-0001": 7,
            "sku-0002": 4,
            "sku-0005": 5,
            "sku-0007": 6
          },
          "now": 22,
          "op": "reserve",
          "request_id": "request-19",
          "reservation_id": "r-19",
          "ttl": 100000
        },
        {
          "now": 24,
          "op": "cancel",
          "request_id": "request-20",
          "reservation_id": "r-16"
        },
        {
          "now": 26,
          "op": "available",
          "sku": "sku-0005"
        },
        {
          "items": {
            "sku-0002": 11,
            "sku-0004": 1
          },
          "now": 28,
          "op": "reserve",
          "request_id": "request-22",
          "reservation_id": "r-22",
          "ttl": 100000
        },
        {
          "items": {
            "sku-0001": 1,
            "sku-0003": 10,
            "sku-0004": 4,
            "sku-0005": 5,
            "sku-0006": 12,
            "sku-0007": 12
          },
          "now": 30,
          "op": "reserve",
          "request_id": "request-23",
          "reservation_id": "r-23",
          "ttl": 100000
        },
        {
          "items": {
            "sku-0050": 3,
            "sku-0054": 6,
            "sku-0152": 1,
            "sku-0175": 9,
            "sku-0197": 10,
            "sku-0202": 1,
            "sku-0217": 9
          },
          "now": 30,
          "op": "reserve",
          "request_id": "request-4",
          "reservation_id": "r-4-conflict",
          "ttl": 0
        },
        {
          "now": 32,
          "op": "cancel",
          "request_id": "request-25",
          "reservation_id": "r-1"
        },
        {
          "now": 32,
          "op": "confirm",
          "request_id": "request-26",
          "reservation_id": "r-2"
        },
        {
          "now": 32,
          "op": "available",
          "sku": "sku-0003"
        },
        {
          "now": 34,
          "op": "cancel",
          "request_id": "request-28",
          "reservation_id": "r-13"
        },
        {
          "now": 36,
          "op": "available",
          "sku": "sku-0006"
        },
        {
          "items": {
            "sku-0000": 10,
            "sku-0001": 3,
            "sku-0002": 5,
            "sku-0003": 4,
            "sku-0004": 2,
            "sku-0005": 6,
            "sku-0006": 8,
            "sku-0007": 1
          },
          "now": 38,
          "op": "reserve",
          "request_id": "request-30",
          "reservation_id": "r-30",
          "ttl": 100000
        },
        {
          "now": 39,
          "op": "confirm",
          "request_id": "request-31",
          "reservation_id": "r-4"
        }
      ]
    }
  },
  {
    "expected": {
      "available": {
        "sku-0000": 100000,
        "sku-0001": 99990,
        "sku-0002": 100000,
        "sku-0003": 100000,
        "sku-0004": 100000,
        "sku-0005": 100000,
        "sku-0006": 100000,
        "sku-0007": 99991,
        "sku-0008": 100000,
        "sku-0009": 100000,
        "sku-0010": 100000,
        "sku-0011": 100000,
        "sku-0012": 100000,
        "sku-0013": 100000,
        "sku-0014": 99991,
        "sku-0015": 100000,
        "sku-0016": 100000,
        "sku-0017": 100000,
        "sku-0018": 100000,
        "sku-0019": 100000,
        "sku-0020": 100000,
        "sku-0021": 100000,
        "sku-0022": 100000,
        "sku-0023": 100000,
        "sku-0024": 100000,
        "sku-0025": 100000,
        "sku-0026": 100000,
        "sku-0027": 100000,
        "sku-0028": 100000,
        "sku-0029": 100000,
        "sku-0030": 100000,
        "sku-0031": 100000,
        "sku-0032": 100000,
        "sku-0033": 100000,
        "sku-0034": 100000,
        "sku-0035": 100000,
        "sku-0036": 100000,
        "sku-0037": 100000,
        "sku-0038": 100000,
        "sku-0039": 100000,
        "sku-0040": 100000,
        "sku-0041": 100000,
        "sku-0042": 100000,
        "sku-0043": 100000,
        "sku-0044": 100000,
        "sku-0045": 100000,
        "sku-0046": 100000,
        "sku-0047": 100000,
        "sku-0048": 100000,
        "sku-0049": 99992,
        "sku-0050": 100000,
        "sku-0051": 100000,
        "sku-0052": 100000,
        "sku-0053": 100000,
        "sku-0054": 100000,
        "sku-0055": 100000,
        "sku-0056": 100000,
        "sku-0057": 100000,
        "sku-0058": 100000,
        "sku-0059": 100000,
        "sku-0060": 100000,
        "sku-0061": 100000,
        "sku-0062": 100000,
        "sku-0063": 100000,
        "sku-0064": 100000,
        "sku-0065": 100000,
        "sku-0066": 100000,
        "sku-0067": 100000,
        "sku-0068": 100000,
        "sku-0069": 100000,
        "sku-0070": 100000,
        "sku-0071": 100000,
        "sku-0072": 100000,
        "sku-0073": 100000,
        "sku-0074": 100000,
        "sku-0075": 100000,
        "sku-0076": 100000,
        "sku-0077": 100000,
        "sku-0078": 100000,
        "sku-0079": 100000,
        "sku-0080": 100000,
        "sku-0081": 99997,
        "sku-0082": 100000,
        "sku-0083": 100000,
        "sku-0084": 100000,
        "sku-0085": 100000,
        "sku-0086": 100000,
        "sku-0087": 100000,
        "sku-0088": 100000,
        "sku-0089": 100000,
        "sku-0090": 100000,
        "sku-0091": 100000,
        "sku-0092": 99998,
        "sku-0093": 100000,
        "sku-0094": 100000,
        "sku-0095": 100000,
        "sku-0096": 100000,
        "sku-0097": 100000,
        "sku-0098": 100000,
        "sku-0099": 100000,
        "sku-0100": 100000,
        "sku-0101": 100000,
        "sku-0102": 100000,
        "sku-0103": 100000,
        "sku-0104": 100000,
        "sku-0105": 100000,
        "sku-0106": 100000,
        "sku-0107": 100000,
        "sku-0108": 99994,
        "sku-0109": 100000,
        "sku-0110": 100000,
        "sku-0111": 100000,
        "sku-0112": 100000,
        "sku-0113": 100000,
        "sku-0114": 100000,
        "sku-0115": 100000,
        "sku-0116": 100000,
        "sku-0117": 100000,
        "sku-0118": 100000,
        "sku-0119": 100000,
        "sku-0120": 100000,
        "sku-0121": 100000,
        "sku-0122": 100000,
        "sku-0123": 100000,
        "sku-0124": 100000,
        "sku-0125": 100000,
        "sku-0126": 100000,
        "sku-0127": 100000,
        "sku-0128": 100000,
        "sku-0129": 100000,
        "sku-0130": 100000,
        "sku-0131": 100000,
        "sku-0132": 100000,
        "sku-0133": 100000,
        "sku-0134": 100000,
        "sku-0135": 100000,
        "sku-0136": 100000,
        "sku-0137": 100000,
        "sku-0138": 100000,
        "sku-0139": 100000,
        "sku-0140": 100000,
        "sku-0141": 100000,
        "sku-0142": 100000,
        "sku-0143": 100000,
        "sku-0144": 100000,
        "sku-0145": 100000,
        "sku-0146": 100000,
        "sku-0147": 100000,
        "sku-0148": 100000,
        "sku-0149": 100000,
        "sku-0150": 100000,
        "sku-0151": 100000,
        "sku-0152": 100000,
        "sku-0153": 100000,
        "sku-0154": 100000,
        "sku-0155": 100000,
        "sku-0156": 100000,
        "sku-0157": 100000,
        "sku-0158": 100000,
        "sku-0159": 100000,
        "sku-0160": 100000,
        "sku-0161": 100000,
        "sku-0162": 100000,
        "sku-0163": 100000,
        "sku-0164": 100000,
        "sku-0165": 100000,
        "sku-0166": 100000,
        "sku-0167": 100000,
        "sku-0168": 100000,
        "sku-0169": 100000,
        "sku-0170": 100000,
        "sku-0171": 100000,
        "sku-0172": 100000,
        "sku-0173": 100000,
        "sku-0174": 100000,
        "sku-0175": 100000,
        "sku-0176": 100000,
        "sku-0177": 100000,
        "sku-0178": 100000,
        "sku-0179": 100000,
        "sku-0180": 100000,
        "sku-0181": 100000,
        "sku-0182": 100000,
        "sku-0183": 100000,
        "sku-0184": 100000,
        "sku-0185": 100000,
        "sku-0186": 100000,
        "sku-0187": 100000,
        "sku-0188": 100000,
        "sku-0189": 100000,
        "sku-0190": 100000,
        "sku-0191": 100000,
        "sku-0192": 100000,
        "sku-0193": 100000,
        "sku-0194": 100000,
        "sku-0195": 100000,
        "sku-0196": 100000,
        "sku-0197": 100000,
        "sku-0198": 100000,
        "sku-0199": 100000,
        "sku-0200": 100000,
        "sku-0201": 100000,
        "sku-0202": 100000,
        "sku-0203": 100000,
        "sku-0204": 100000,
        "sku-0205": 100000,
        "sku-0206": 100000,
        "sku-0207": 100000,
        "sku-0208": 100000,
        "sku-0209": 100000,
        "sku-0210": 100000,
        "sku-0211": 99990,
        "sku-0212": 100000,
        "sku-0213": 100000,
        "sku-0214": 100000,
        "sku-0215": 100000,
        "sku-0216": 99997,
        "sku-0217": 100000,
        "sku-0218": 100000,
        "sku-0219": 100000,
        "sku-0220": 100000,
        "sku-0221": 100000,
        "sku-0222": 99993,
        "sku-0223": 99988,
        "sku-0224": 100000,
        "sku-0225": 100000,
        "sku-0226": 100000,
        "sku-0227": 100000,
        "sku-0228": 100000,
        "sku-0229": 100000,
        "sku-0230": 100000,
        "sku-0231": 100000,
        "sku-0232": 100000,
        "sku-0233": 100000,
        "sku-0234": 100000,
        "sku-0235": 99989,
        "sku-0236": 100000,
        "sku-0237": 100000,
        "sku-0238": 100000,
        "sku-0239": 99992,
        "sku-0240": 100000,
        "sku-0241": 100000,
        "sku-0242": 100000,
        "sku-0243": 100000,
        "sku-0244": 100000,
        "sku-0245": 100000,
        "sku-0246": 100000,
        "sku-0247": 100000,
        "sku-0248": 100000,
        "sku-0249": 100000,
        "sku-0250": 100000,
        "sku-0251": 100000,
        "sku-0252": 100000,
        "sku-0253": 100000,
        "sku-0254": 100000,
        "sku-0255": 100000,
        "sku-0256": 100000,
        "sku-0257": 100000,
        "sku-0258": 100000,
        "sku-0259": 100000,
        "sku-0260": 100000,
        "sku-0261": 100000,
        "sku-0262": 100000,
        "sku-0263": 100000,
        "sku-0264": 100000,
        "sku-0265": 100000,
        "sku-0266": 100000,
        "sku-0267": 100000,
        "sku-0268": 100000,
        "sku-0269": 100000,
        "sku-0270": 100000,
        "sku-0271": 99998,
        "sku-0272": 100000,
        "sku-0273": 100000,
        "sku-0274": 100000,
        "sku-0275": 100000,
        "sku-0276": 100000,
        "sku-0277": 100000,
        "sku-0278": 100000,
        "sku-0279": 100000,
        "sku-0280": 100000,
        "sku-0281": 100000,
        "sku-0282": 100000,
        "sku-0283": 100000,
        "sku-0284": 100000,
        "sku-0285": 100000,
        "sku-0286": 100000,
        "sku-0287": 100000,
        "sku-0288": 100000,
        "sku-0289": 100000,
        "sku-0290": 100000,
        "sku-0291": 100000,
        "sku-0292": 100000,
        "sku-0293": 100000,
        "sku-0294": 100000,
        "sku-0295": 100000,
        "sku-0296": 100000,
        "sku-0297": 100000,
        "sku-0298": 100000,
        "sku-0299": 100000,
        "sku-0300": 100000,
        "sku-0301": 100000,
        "sku-0302": 100000,
        "sku-0303": 100000,
        "sku-0304": 100000,
        "sku-0305": 100000,
        "sku-0306": 100000,
        "sku-0307": 100000,
        "sku-0308": 100000,
        "sku-0309": 100000,
        "sku-0310": 100000,
        "sku-0311": 100000,
        "sku-0312": 100000,
        "sku-0313": 100000,
        "sku-0314": 100000,
        "sku-0315": 100000,
        "sku-0316": 100000,
        "sku-0317": 100000,
        "sku-0318": 100000,
        "sku-0319": 100000,
        "sku-0320": 100000,
        "sku-0321": 100000,
        "sku-0322": 100000,
        "sku-0323": 100000,
        "sku-0324": 100000,
        "sku-0325": 100000,
        "sku-0326": 100000,
        "sku-0327": 100000,
        "sku-0328": 100000,
        "sku-0329": 99999,
        "sku-0330": 100000,
        "sku-0331": 100000,
        "sku-0332": 100000,
        "sku-0333": 100000,
        "sku-0334": 100000,
        "sku-0335": 100000,
        "sku-0336": 100000,
        "sku-0337": 100000,
        "sku-0338": 100000,
        "sku-0339": 99997,
        "sku-0340": 100000,
        "sku-0341": 100000,
        "sku-0342": 100000,
        "sku-0343": 100000,
        "sku-0344": 100000,
        "sku-0345": 100000,
        "sku-0346": 100000,
        "sku-0347": 100000,
        "sku-0348": 100000,
        "sku-0349": 99993,
        "sku-0350": 100000,
        "sku-0351": 100000,
        "sku-0352": 100000,
        "sku-0353": 100000,
        "sku-0354": 99998,
        "sku-0355": 100000,
        "sku-0356": 100000,
        "sku-0357": 100000,
        "sku-0358": 100000,
        "sku-0359": 100000,
        "sku-0360": 100000,
        "sku-0361": 100000,
        "sku-0362": 100000,
        "sku-0363": 100000,
        "sku-0364": 100000,
        "sku-0365": 100000,
        "sku-0366": 100000,
        "sku-0367": 99999,
        "sku-0368": 100000,
        "sku-0369": 100000,
        "sku-0370": 100000,
        "sku-0371": 100000,
        "sku-0372": 100000,
        "sku-0373": 100000,
        "sku-0374": 100000,
        "sku-0375": 100000,
        "sku-0376": 100000,
        "sku-0377": 100000,
        "sku-0378": 100000,
        "sku-0379": 100000,
        "sku-0380": 100000,
        "sku-0381": 100000,
        "sku-0382": 100000,
        "sku-0383": 100000,
        "sku-0384": 100000,
        "sku-0385": 100000,
        "sku-0386": 100000,
        "sku-0387": 100000,
        "sku-0388": 100000,
        "sku-0389": 100000,
        "sku-0390": 100000,
        "sku-0391": 100000,
        "sku-0392": 100000,
        "sku-0393": 100000,
        "sku-0394": 100000,
        "sku-0395": 100000,
        "sku-0396": 100000,
        "sku-0397": 100000,
        "sku-0398": 100000,
        "sku-0399": 100000,
        "sku-0400": 100000,
        "sku-0401": 100000,
        "sku-0402": 100000,
        "sku-0403": 100000,
        "sku-0404": 100000,
        "sku-0405": 100000,
        "sku-0406": 100000,
        "sku-0407": 100000,
        "sku-0408": 100000,
        "sku-0409": 100000,
        "sku-0410": 100000,
        "sku-0411": 99996,
        "sku-0412": 100000,
        "sku-0413": 100000,
        "sku-0414": 100000,
        "sku-0415": 100000,
        "sku-0416": 100000,
        "sku-0417": 100000,
        "sku-0418": 100000,
        "sku-0419": 100000,
        "sku-0420": 100000,
        "sku-0421": 100000,
        "sku-0422": 99992,
        "sku-0423": 100000,
        "sku-0424": 100000,
        "sku-0425": 100000,
        "sku-0426": 100000,
        "sku-0427": 100000,
        "sku-0428": 100000,
        "sku-0429": 100000,
        "sku-0430": 100000,
        "sku-0431": 100000,
        "sku-0432": 100000,
        "sku-0433": 100000,
        "sku-0434": 100000,
        "sku-0435": 100000,
        "sku-0436": 100000,
        "sku-0437": 100000,
        "sku-0438": 100000,
        "sku-0439": 100000,
        "sku-0440": 100000,
        "sku-0441": 100000,
        "sku-0442": 100000,
        "sku-0443": 100000,
        "sku-0444": 100000,
        "sku-0445": 100000,
        "sku-0446": 100000,
        "sku-0447": 99991,
        "sku-0448": 100000,
        "sku-0449": 100000,
        "sku-0450": 100000,
        "sku-0451": 100000,
        "sku-0452": 100000,
        "sku-0453": 100000,
        "sku-0454": 100000,
        "sku-0455": 100000,
        "sku-0456": 100000,
        "sku-0457": 100000,
        "sku-0458": 100000,
        "sku-0459": 100000,
        "sku-0460": 100000,
        "sku-0461": 100000,
        "sku-0462": 100000,
        "sku-0463": 100000,
        "sku-0464": 100000,
        "sku-0465": 99999,
        "sku-0466": 100000,
        "sku-0467": 100000,
        "sku-0468": 100000,
        "sku-0469": 100000,
        "sku-0470": 100000,
        "sku-0471": 100000,
        "sku-0472": 100000,
        "sku-0473": 100000,
        "sku-0474": 100000,
        "sku-0475": 100000,
        "sku-0476": 100000,
        "sku-0477": 100000,
        "sku-0478": 100000,
        "sku-0479": 100000,
        "sku-0480": 100000,
        "sku-0481": 100000,
        "sku-0482": 100000,
        "sku-0483": 100000,
        "sku-0484": 100000,
        "sku-0485": 100000,
        "sku-0486": 100000,
        "sku-0487": 100000,
        "sku-0488": 100000,
        "sku-0489": 100000,
        "sku-0490": 100000,
        "sku-0491": 100000,
        "sku-0492": 100000,
        "sku-0493": 100000,
        "sku-0494": 100000,
        "sku-0495": 100000,
        "sku-0496": 99988,
        "sku-0497": 100000,
        "sku-0498": 100000,
        "sku-0499": 100000,
        "sku-0500": 100000,
        "sku-0501": 100000,
        "sku-0502": 100000,
        "sku-0503": 100000,
        "sku-0504": 100000,
        "sku-0505": 100000,
        "sku-0506": 100000,
        "sku-0507": 100000,
        "sku-0508": 100000,
        "sku-0509": 100000,
        "sku-0510": 100000,
        "sku-0511": 100000,
        "sku-0512": 100000,
        "sku-0513": 100000,
        "sku-0514": 100000,
        "sku-0515": 100000,
        "sku-0516": 100000,
        "sku-0517": 100000,
        "sku-0518": 100000,
        "sku-0519": 100000,
        "sku-0520": 100000,
        "sku-0521": 100000,
        "sku-0522": 100000,
        "sku-0523": 100000,
        "sku-0524": 100000,
        "sku-0525": 99990,
        "sku-0526": 100000,
        "sku-0527": 100000,
        "sku-0528": 100000,
        "sku-0529": 100000,
        "sku-0530": 99989,
        "sku-0531": 100000,
        "sku-0532": 99994,
        "sku-0533": 100000,
        "sku-0534": 100000,
        "sku-0535": 100000,
        "sku-0536": 100000,
        "sku-0537": 100000,
        "sku-0538": 100000,
        "sku-0539": 100000,
        "sku-0540": 100000,
        "sku-0541": 100000,
        "sku-0542": 100000,
        "sku-0543": 100000,
        "sku-0544": 100000,
        "sku-0545": 100000,
        "sku-0546": 100000,
        "sku-0547": 100000,
        "sku-0548": 100000,
        "sku-0549": 100000,
        "sku-0550": 100000,
        "sku-0551": 100000,
        "sku-0552": 100000,
        "sku-0553": 100000,
        "sku-0554": 100000,
        "sku-0555": 100000,
        "sku-0556": 100000,
        "sku-0557": 100000,
        "sku-0558": 100000,
        "sku-0559": 100000,
        "sku-0560": 100000,
        "sku-0561": 100000,
        "sku-0562": 100000,
        "sku-0563": 100000,
        "sku-0564": 100000,
        "sku-0565": 100000,
        "sku-0566": 100000,
        "sku-0567": 100000,
        "sku-0568": 100000,
        "sku-0569": 100000,
        "sku-0570": 100000,
        "sku-0571": 100000,
        "sku-0572": 100000,
        "sku-0573": 100000,
        "sku-0574": 100000,
        "sku-0575": 100000,
        "sku-0576": 100000,
        "sku-0577": 100000,
        "sku-0578": 100000,
        "sku-0579": 100000,
        "sku-0580": 100000,
        "sku-0581": 100000,
        "sku-0582": 100000,
        "sku-0583": 99988,
        "sku-0584": 100000,
        "sku-0585": 100000,
        "sku-0586": 100000,
        "sku-0587": 100000,
        "sku-0588": 100000,
        "sku-0589": 100000,
        "sku-0590": 100000,
        "sku-0591": 100000,
        "sku-0592": 100000,
        "sku-0593": 100000,
        "sku-0594": 100000,
        "sku-0595": 100000,
        "sku-0596": 100000,
        "sku-0597": 100000,
        "sku-0598": 100000,
        "sku-0599": 100000,
        "sku-0600": 100000,
        "sku-0601": 100000,
        "sku-0602": 100000,
        "sku-0603": 100000,
        "sku-0604": 100000,
        "sku-0605": 100000,
        "sku-0606": 100000,
        "sku-0607": 100000,
        "sku-0608": 100000,
        "sku-0609": 99998,
        "sku-0610": 100000,
        "sku-0611": 100000,
        "sku-0612": 100000,
        "sku-0613": 100000,
        "sku-0614": 100000,
        "sku-0615": 100000,
        "sku-0616": 100000,
        "sku-0617": 100000,
        "sku-0618": 100000,
        "sku-0619": 99991,
        "sku-0620": 100000,
        "sku-0621": 100000,
        "sku-0622": 100000,
        "sku-0623": 100000,
        "sku-0624": 99998,
        "sku-0625": 100000,
        "sku-0626": 100000,
        "sku-0627": 100000,
        "sku-0628": 100000,
        "sku-0629": 100000,
        "sku-0630": 100000,
        "sku-0631": 100000,
        "sku-0632": 100000,
        "sku-0633": 100000,
        "sku-0634": 100000,
        "sku-0635": 100000,
        "sku-0636": 100000,
        "sku-0637": 100000,
        "sku-0638": 100000,
        "sku-0639": 100000,
        "sku-0640": 100000,
        "sku-0641": 100000,
        "sku-0642": 100000,
        "sku-0643": 100000,
        "sku-0644": 100000,
        "sku-0645": 100000,
        "sku-0646": 100000,
        "sku-0647": 100000,
        "sku-0648": 100000,
        "sku-0649": 100000,
        "sku-0650": 99998,
        "sku-0651": 100000,
        "sku-0652": 100000,
        "sku-0653": 100000,
        "sku-0654": 100000,
        "sku-0655": 100000,
        "sku-0656": 100000,
        "sku-0657": 100000,
        "sku-0658": 100000,
        "sku-0659": 100000,
        "sku-0660": 100000,
        "sku-0661": 100000,
        "sku-0662": 100000,
        "sku-0663": 100000,
        "sku-0664": 100000,
        "sku-0665": 100000,
        "sku-0666": 100000,
        "sku-0667": 100000,
        "sku-0668": 100000,
        "sku-0669": 100000,
        "sku-0670": 100000,
        "sku-0671": 100000,
        "sku-0672": 100000,
        "sku-0673": 100000,
        "sku-0674": 100000,
        "sku-0675": 100000,
        "sku-0676": 100000,
        "sku-0677": 100000,
        "sku-0678": 100000,
        "sku-0679": 100000,
        "sku-0680": 100000,
        "sku-0681": 100000,
        "sku-0682": 99992,
        "sku-0683": 99999,
        "sku-0684": 100000,
        "sku-0685": 100000,
        "sku-0686": 100000,
        "sku-0687": 100000,
        "sku-0688": 100000,
        "sku-0689": 100000,
        "sku-0690": 100000,
        "sku-0691": 100000,
        "sku-0692": 100000,
        "sku-0693": 100000,
        "sku-0694": 100000,
        "sku-0695": 100000,
        "sku-0696": 100000,
        "sku-0697": 100000,
        "sku-0698": 100000,
        "sku-0699": 100000,
        "sku-0700": 100000,
        "sku-0701": 100000,
        "sku-0702": 100000,
        "sku-0703": 100000,
        "sku-0704": 100000,
        "sku-0705": 100000,
        "sku-0706": 100000,
        "sku-0707": 100000,
        "sku-0708": 100000,
        "sku-0709": 100000,
        "sku-0710": 100000,
        "sku-0711": 100000,
        "sku-0712": 100000,
        "sku-0713": 100000,
        "sku-0714": 100000,
        "sku-0715": 100000,
        "sku-0716": 100000,
        "sku-0717": 100000,
        "sku-0718": 100000,
        "sku-0719": 100000,
        "sku-0720": 100000,
        "sku-0721": 100000,
        "sku-0722": 100000,
        "sku-0723": 100000,
        "sku-0724": 100000,
        "sku-0725": 100000,
        "sku-0726": 100000,
        "sku-0727": 100000,
        "sku-0728": 100000,
        "sku-0729": 100000,
        "sku-0730": 100000,
        "sku-0731": 100000,
        "sku-0732": 100000,
        "sku-0733": 100000,
        "sku-0734": 99997,
        "sku-0735": 100000,
        "sku-0736": 100000,
        "sku-0737": 100000,
        "sku-0738": 100000,
        "sku-0739": 100000,
        "sku-0740": 100000,
        "sku-0741": 100000,
        "sku-0742": 99991,
        "sku-0743": 99992,
        "sku-0744": 100000,
        "sku-0745": 100000,
        "sku-0746": 100000,
        "sku-0747": 100000,
        "sku-0748": 100000,
        "sku-0749": 100000,
        "sku-0750": 100000,
        "sku-0751": 100000,
        "sku-0752": 100000,
        "sku-0753": 100000,
        "sku-0754": 100000,
        "sku-0755": 100000,
        "sku-0756": 100000,
        "sku-0757": 100000,
        "sku-0758": 100000,
        "sku-0759": 100000,
        "sku-0760": 100000,
        "sku-0761": 100000,
        "sku-0762": 100000,
        "sku-0763": 100000,
        "sku-0764": 100000,
        "sku-0765": 100000,
        "sku-0766": 100000,
        "sku-0767": 100000,
        "sku-0768": 100000,
        "sku-0769": 100000,
        "sku-0770": 100000,
        "sku-0771": 100000,
        "sku-0772": 100000,
        "sku-0773": 100000,
        "sku-0774": 100000,
        "sku-0775": 100000,
        "sku-0776": 100000,
        "sku-0777": 100000,
        "sku-0778": 100000,
        "sku-0779": 100000,
        "sku-0780": 100000,
        "sku-0781": 100000,
        "sku-0782": 100000,
        "sku-0783": 100000,
        "sku-0784": 100000,
        "sku-0785": 100000,
        "sku-0786": 100000,
        "sku-0787": 100000,
        "sku-0788": 100000,
        "sku-0789": 100000,
        "sku-0790": 100000,
        "sku-0791": 100000,
        "sku-0792": 100000,
        "sku-0793": 100000,
        "sku-0794": 100000,
        "sku-0795": 100000,
        "sku-0796": 100000,
        "sku-0797": 100000,
        "sku-0798": 100000,
        "sku-0799": 100000,
        "sku-0800": 100000,
        "sku-0801": 100000,
        "sku-0802": 100000,
        "sku-0803": 100000,
        "sku-0804": 100000,
        "sku-0805": 100000,
        "sku-0806": 100000,
        "sku-0807": 100000,
        "sku-0808": 100000,
        "sku-0809": 100000,
        "sku-0810": 100000,
        "sku-0811": 100000,
        "sku-0812": 100000,
        "sku-0813": 100000,
        "sku-0814": 100000,
        "sku-0815": 100000,
        "sku-0816": 100000,
        "sku-0817": 100000,
        "sku-0818": 100000,
        "sku-0819": 100000,
        "sku-0820": 99999,
        "sku-0821": 100000,
        "sku-0822": 100000,
        "sku-0823": 100000,
        "sku-0824": 100000,
        "sku-0825": 99988,
        "sku-0826": 100000,
        "sku-0827": 100000,
        "sku-0828": 100000,
        "sku-0829": 100000,
        "sku-0830": 100000,
        "sku-0831": 100000,
        "sku-0832": 100000,
        "sku-0833": 100000,
        "sku-0834": 100000,
        "sku-0835": 100000,
        "sku-0836": 100000,
        "sku-0837": 100000,
        "sku-0838": 100000,
        "sku-0839": 100000,
        "sku-0840": 100000,
        "sku-0841": 100000,
        "sku-0842": 100000,
        "sku-0843": 100000,
        "sku-0844": 100000,
        "sku-0845": 100000,
        "sku-0846": 100000,
        "sku-0847": 100000,
        "sku-0848": 100000,
        "sku-0849": 100000,
        "sku-0850": 100000,
        "sku-0851": 100000,
        "sku-0852": 99999,
        "sku-0853": 100000,
        "sku-0854": 100000,
        "sku-0855": 100000,
        "sku-0856": 100000,
        "sku-0857": 100000,
        "sku-0858": 100000,
        "sku-0859": 100000,
        "sku-0860": 100000,
        "sku-0861": 100000,
        "sku-0862": 100000,
        "sku-0863": 100000,
        "sku-0864": 100000,
        "sku-0865": 100000,
        "sku-0866": 100000,
        "sku-0867": 100000,
        "sku-0868": 100000,
        "sku-0869": 99997,
        "sku-0870": 100000,
        "sku-0871": 100000,
        "sku-0872": 100000,
        "sku-0873": 100000,
        "sku-0874": 100000,
        "sku-0875": 100000,
        "sku-0876": 100000,
        "sku-0877": 100000,
        "sku-0878": 100000,
        "sku-0879": 100000,
        "sku-0880": 100000,
        "sku-0881": 100000,
        "sku-0882": 100000,
        "sku-0883": 100000,
        "sku-0884": 100000,
        "sku-0885": 100000,
        "sku-0886": 100000,
        "sku-0887": 100000,
        "sku-0888": 100000,
        "sku-0889": 100000,
        "sku-0890": 100000,
        "sku-0891": 100000,
        "sku-0892": 100000,
        "sku-0893": 100000,
        "sku-0894": 100000,
        "sku-0895": 100000,
        "sku-0896": 100000,
        "sku-0897": 100000,
        "sku-0898": 100000,
        "sku-0899": 100000,
        "sku-0900": 100000,
        "sku-0901": 100000,
        "sku-0902": 100000,
        "sku-0903": 100000,
        "sku-0904": 100000,
        "sku-0905": 100000,
        "sku-0906": 100000,
        "sku-0907": 100000,
        "sku-0908": 100000,
        "sku-0909": 100000,
        "sku-0910": 100000,
        "sku-0911": 100000,
        "sku-0912": 100000,
        "sku-0913": 100000,
        "sku-0914": 100000,
        "sku-0915": 100000,
        "sku-0916": 100000,
        "sku-0917": 100000,
        "sku-0918": 100000,
        "sku-0919": 100000,
        "sku-0920": 100000,
        "sku-0921": 100000,
        "sku-0922": 100000,
        "sku-0923": 100000,
        "sku-0924": 100000,
        "sku-0925": 100000,
        "sku-0926": 99988,
        "sku-0927": 100000,
        "sku-0928": 100000,
        "sku-0929": 100000,
        "sku-0930": 100000,
        "sku-0931": 100000,
        "sku-0932": 100000,
        "sku-0933": 100000,
        "sku-0934": 100000,
        "sku-0935": 100000,
        "sku-0936": 100000,
        "sku-0937": 99988,
        "sku-0938": 100000,
        "sku-0939": 100000,
        "sku-0940": 100000,
        "sku-0941": 100000,
        "sku-0942": 100000,
        "sku-0943": 100000,
        "sku-0944": 100000,
        "sku-0945": 100000,
        "sku-0946": 100000,
        "sku-0947": 100000,
        "sku-0948": 100000,
        "sku-0949": 100000,
        "sku-0950": 100000,
        "sku-0951": 100000,
        "sku-0952": 100000,
        "sku-0953": 100000,
        "sku-0954": 100000,
        "sku-0955": 100000,
        "sku-0956": 100000,
        "sku-0957": 100000,
        "sku-0958": 100000,
        "sku-0959": 100000,
        "sku-0960": 100000,
        "sku-0961": 100000,
        "sku-0962": 100000,
        "sku-0963": 100000,
        "sku-0964": 100000,
        "sku-0965": 100000,
        "sku-0966": 100000,
        "sku-0967": 100000,
        "sku-0968": 100000,
        "sku-0969": 100000,
        "sku-0970": 100000,
        "sku-0971": 100000,
        "sku-0972": 100000,
        "sku-0973": 100000,
        "sku-0974": 100000,
        "sku-0975": 100000,
        "sku-0976": 100000,
        "sku-0977": 100000,
        "sku-0978": 100000,
        "sku-0979": 100000,
        "sku-0980": 100000,
        "sku-0981": 100000,
        "sku-0982": 100000,
        "sku-0983": 100000,
        "sku-0984": 100000,
        "sku-0985": 100000,
        "sku-0986": 100000,
        "sku-0987": 100000,
        "sku-0988": 100000,
        "sku-0989": 100000,
        "sku-0990": 100000,
        "sku-0991": 100000,
        "sku-0992": 100000,
        "sku-0993": 100000,
        "sku-0994": 99988,
        "sku-0995": 100000,
        "sku-0996": 100000,
        "sku-0997": 100000,
        "sku-0998": 100000,
        "sku-0999": 100000,
        "sku-1000": 100000,
        "sku-1001": 100000,
        "sku-1002": 100000,
        "sku-1003": 100000,
        "sku-1004": 100000,
        "sku-1005": 100000,
        "sku-1006": 100000,
        "sku-1007": 100000,
        "sku-1008": 100000,
        "sku-1009": 100000,
        "sku-1010": 100000,
        "sku-1011": 100000,
        "sku-1012": 100000,
        "sku-1013": 100000,
        "sku-1014": 100000,
        "sku-1015": 100000,
        "sku-1016": 100000,
        "sku-1017": 100000,
        "sku-1018": 100000,
        "sku-1019": 100000,
        "sku-1020": 100000,
        "sku-1021": 100000,
        "sku-1022": 100000,
        "sku-1023": 100000
      },
      "reservations": {
        "r-0": "confirmed",
        "r-10": "expired",
        "r-13": "held",
        "r-15": "expired",
        "r-16": "confirmed",
        "r-17": "held",
        "r-18": "expired",
        "r-23": "expired",
        "r-24": "held",
        "r-28": "held",
        "r-29": "expired",
        "r-3": "expired",
        "r-4": "expired",
        "r-5": "held",
        "r-7": "confirmed",
        "r-8": "held"
      },
      "results": [
        {
          "status": "held"
        },
        {
          "available": 100000
        },
        {
          "status": "confirmed"
        },
        {
          "status": "expired"
        },
        {
          "status": "expired"
        },
        {
          "status": "held"
        },
        {
          "available": 100000
        },
        {
          "status": "held"
        },
        {
          "status": "held"
        },
        {
          "status": "held"
        },
        {
          "status": "held"
        },
        {
          "available": 100000
        },
        {
          "status": "confirmed"
        },
        {
          "status": "held"
        },
        {
          "status": "expired"
        },
        {
          "status": "expired"
        },
        {
          "status": "held"
        },
        {
          "status": "held"
        },
        {
          "status": "expired"
        },
        {
          "status": "missing"
        },
        {
          "available": 100000
        },
        {
          "status": "confirmed"
        },
        {
          "available": 100000
        },
        {
          "status": "held"
        },
        {
          "status": "held"
        },
        {
          "status": "confirmed"
        },
        {
          "status": "missing"
        },
        {
          "status": "missing"
        },
        {
          "status": "held"
        },
        {
          "status": "expired"
        },
        {
          "status": "expired"
        },
        {
          "status": "confirmed"
        }
      ]
    },
    "input": {
      "initial": {
        "sku-0000": 100000,
        "sku-0001": 100000,
        "sku-0002": 100000,
        "sku-0003": 100000,
        "sku-0004": 100000,
        "sku-0005": 100000,
        "sku-0006": 100000,
        "sku-0007": 100000,
        "sku-0008": 100000,
        "sku-0009": 100000,
        "sku-0010": 100000,
        "sku-0011": 100000,
        "sku-0012": 100000,
        "sku-0013": 100000,
        "sku-0014": 100000,
        "sku-0015": 100000,
        "sku-0016": 100000,
        "sku-0017": 100000,
        "sku-0018": 100000,
        "sku-0019": 100000,
        "sku-0020": 100000,
        "sku-0021": 100000,
        "sku-0022": 100000,
        "sku-0023": 100000,
        "sku-0024": 100000,
        "sku-0025": 100000,
        "sku-0026": 100000,
        "sku-0027": 100000,
        "sku-0028": 100000,
        "sku-0029": 100000,
        "sku-0030": 100000,
        "sku-0031": 100000,
        "sku-0032": 100000,
        "sku-0033": 100000,
        "sku-0034": 100000,
        "sku-0035": 100000,
        "sku-0036": 100000,
        "sku-0037": 100000,
        "sku-0038": 100000,
        "sku-0039": 100000,
        "sku-0040": 100000,
        "sku-0041": 100000,
        "sku-0042": 100000,
        "sku-0043": 100000,
        "sku-0044": 100000,
        "sku-0045": 100000,
        "sku-0046": 100000,
        "sku-0047": 100000,
        "sku-0048": 100000,
        "sku-0049": 100000,
        "sku-0050": 100000,
        "sku-0051": 100000,
        "sku-0052": 100000,
        "sku-0053": 100000,
        "sku-0054": 100000,
        "sku-0055": 100000,
        "sku-0056": 100000,
        "sku-0057": 100000,
        "sku-0058": 100000,
        "sku-0059": 100000,
        "sku-0060": 100000,
        "sku-0061": 100000,
        "sku-0062": 100000,
        "sku-0063": 100000,
        "sku-0064": 100000,
        "sku-0065": 100000,
        "sku-0066": 100000,
        "sku-0067": 100000,
        "sku-0068": 100000,
        "sku-0069": 100000,
        "sku-0070": 100000,
        "sku-0071": 100000,
        "sku-0072": 100000,
        "sku-0073": 100000,
        "sku-0074": 100000,
        "sku-0075": 100000,
        "sku-0076": 100000,
        "sku-0077": 100000,
        "sku-0078": 100000,
        "sku-0079": 100000,
        "sku-0080": 100000,
        "sku-0081": 100000,
        "sku-0082": 100000,
        "sku-0083": 100000,
        "sku-0084": 100000,
        "sku-0085": 100000,
        "sku-0086": 100000,
        "sku-0087": 100000,
        "sku-0088": 100000,
        "sku-0089": 100000,
        "sku-0090": 100000,
        "sku-0091": 100000,
        "sku-0092": 100000,
        "sku-0093": 100000,
        "sku-0094": 100000,
        "sku-0095": 100000,
        "sku-0096": 100000,
        "sku-0097": 100000,
        "sku-0098": 100000,
        "sku-0099": 100000,
        "sku-0100": 100000,
        "sku-0101": 100000,
        "sku-0102": 100000,
        "sku-0103": 100000,
        "sku-0104": 100000,
        "sku-0105": 100000,
        "sku-0106": 100000,
        "sku-0107": 100000,
        "sku-0108": 100000,
        "sku-0109": 100000,
        "sku-0110": 100000,
        "sku-0111": 100000,
        "sku-0112": 100000,
        "sku-0113": 100000,
        "sku-0114": 100000,
        "sku-0115": 100000,
        "sku-0116": 100000,
        "sku-0117": 100000,
        "sku-0118": 100000,
        "sku-0119": 100000,
        "sku-0120": 100000,
        "sku-0121": 100000,
        "sku-0122": 100000,
        "sku-0123": 100000,
        "sku-0124": 100000,
        "sku-0125": 100000,
        "sku-0126": 100000,
        "sku-0127": 100000,
        "sku-0128": 100000,
        "sku-0129": 100000,
        "sku-0130": 100000,
        "sku-0131": 100000,
        "sku-0132": 100000,
        "sku-0133": 100000,
        "sku-0134": 100000,
        "sku-0135": 100000,
        "sku-0136": 100000,
        "sku-0137": 100000,
        "sku-0138": 100000,
        "sku-0139": 100000,
        "sku-0140": 100000,
        "sku-0141": 100000,
        "sku-0142": 100000,
        "sku-0143": 100000,
        "sku-0144": 100000,
        "sku-0145": 100000,
        "sku-0146": 100000,
        "sku-0147": 100000,
        "sku-0148": 100000,
        "sku-0149": 100000,
        "sku-0150": 100000,
        "sku-0151": 100000,
        "sku-0152": 100000,
        "sku-0153": 100000,
        "sku-0154": 100000,
        "sku-0155": 100000,
        "sku-0156": 100000,
        "sku-0157": 100000,
        "sku-0158": 100000,
        "sku-0159": 100000,
        "sku-0160": 100000,
        "sku-0161": 100000,
        "sku-0162": 100000,
        "sku-0163": 100000,
        "sku-0164": 100000,
        "sku-0165": 100000,
        "sku-0166": 100000,
        "sku-0167": 100000,
        "sku-0168": 100000,
        "sku-0169": 100000,
        "sku-0170": 100000,
        "sku-0171": 100000,
        "sku-0172": 100000,
        "sku-0173": 100000,
        "sku-0174": 100000,
        "sku-0175": 100000,
        "sku-0176": 100000,
        "sku-0177": 100000,
        "sku-0178": 100000,
        "sku-0179": 100000,
        "sku-0180": 100000,
        "sku-0181": 100000,
        "sku-0182": 100000,
        "sku-0183": 100000,
        "sku-0184": 100000,
        "sku-0185": 100000,
        "sku-0186": 100000,
        "sku-0187": 100000,
        "sku-0188": 100000,
        "sku-0189": 100000,
        "sku-0190": 100000,
        "sku-0191": 100000,
        "sku-0192": 100000,
        "sku-0193": 100000,
        "sku-0194": 100000,
        "sku-0195": 100000,
        "sku-0196": 100000,
        "sku-0197": 100000,
        "sku-0198": 100000,
        "sku-0199": 100000,
        "sku-0200": 100000,
        "sku-0201": 100000,
        "sku-0202": 100000,
        "sku-0203": 100000,
        "sku-0204": 100000,
        "sku-0205": 100000,
        "sku-0206": 100000,
        "sku-0207": 100000,
        "sku-0208": 100000,
        "sku-0209": 100000,
        "sku-0210": 100000,
        "sku-0211": 100000,
        "sku-0212": 100000,
        "sku-0213": 100000,
        "sku-0214": 100000,
        "sku-0215": 100000,
        "sku-0216": 100000,
        "sku-0217": 100000,
        "sku-0218": 100000,
        "sku-0219": 100000,
        "sku-0220": 100000,
        "sku-0221": 100000,
        "sku-0222": 100000,
        "sku-0223": 100000,
        "sku-0224": 100000,
        "sku-0225": 100000,
        "sku-0226": 100000,
        "sku-0227": 100000,
        "sku-0228": 100000,
        "sku-0229": 100000,
        "sku-0230": 100000,
        "sku-0231": 100000,
        "sku-0232": 100000,
        "sku-0233": 100000,
        "sku-0234": 100000,
        "sku-0235": 100000,
        "sku-0236": 100000,
        "sku-0237": 100000,
        "sku-0238": 100000,
        "sku-0239": 100000,
        "sku-0240": 100000,
        "sku-0241": 100000,
        "sku-0242": 100000,
        "sku-0243": 100000,
        "sku-0244": 100000,
        "sku-0245": 100000,
        "sku-0246": 100000,
        "sku-0247": 100000,
        "sku-0248": 100000,
        "sku-0249": 100000,
        "sku-0250": 100000,
        "sku-0251": 100000,
        "sku-0252": 100000,
        "sku-0253": 100000,
        "sku-0254": 100000,
        "sku-0255": 100000,
        "sku-0256": 100000,
        "sku-0257": 100000,
        "sku-0258": 100000,
        "sku-0259": 100000,
        "sku-0260": 100000,
        "sku-0261": 100000,
        "sku-0262": 100000,
        "sku-0263": 100000,
        "sku-0264": 100000,
        "sku-0265": 100000,
        "sku-0266": 100000,
        "sku-0267": 100000,
        "sku-0268": 100000,
        "sku-0269": 100000,
        "sku-0270": 100000,
        "sku-0271": 100000,
        "sku-0272": 100000,
        "sku-0273": 100000,
        "sku-0274": 100000,
        "sku-0275": 100000,
        "sku-0276": 100000,
        "sku-0277": 100000,
        "sku-0278": 100000,
        "sku-0279": 100000,
        "sku-0280": 100000,
        "sku-0281": 100000,
        "sku-0282": 100000,
        "sku-0283": 100000,
        "sku-0284": 100000,
        "sku-0285": 100000,
        "sku-0286": 100000,
        "sku-0287": 100000,
        "sku-0288": 100000,
        "sku-0289": 100000,
        "sku-0290": 100000,
        "sku-0291": 100000,
        "sku-0292": 100000,
        "sku-0293": 100000,
        "sku-0294": 100000,
        "sku-0295": 100000,
        "sku-0296": 100000,
        "sku-0297": 100000,
        "sku-0298": 100000,
        "sku-0299": 100000,
        "sku-0300": 100000,
        "sku-0301": 100000,
        "sku-0302": 100000,
        "sku-0303": 100000,
        "sku-0304": 100000,
        "sku-0305": 100000,
        "sku-0306": 100000,
        "sku-0307": 100000,
        "sku-0308": 100000,
        "sku-0309": 100000,
        "sku-0310": 100000,
        "sku-0311": 100000,
        "sku-0312": 100000,
        "sku-0313": 100000,
        "sku-0314": 100000,
        "sku-0315": 100000,
        "sku-0316": 100000,
        "sku-0317": 100000,
        "sku-0318": 100000,
        "sku-0319": 100000,
        "sku-0320": 100000,
        "sku-0321": 100000,
        "sku-0322": 100000,
        "sku-0323": 100000,
        "sku-0324": 100000,
        "sku-0325": 100000,
        "sku-0326": 100000,
        "sku-0327": 100000,
        "sku-0328": 100000,
        "sku-0329": 100000,
        "sku-0330": 100000,
        "sku-0331": 100000,
        "sku-0332": 100000,
        "sku-0333": 100000,
        "sku-0334": 100000,
        "sku-0335": 100000,
        "sku-0336": 100000,
        "sku-0337": 100000,
        "sku-0338": 100000,
        "sku-0339": 100000,
        "sku-0340": 100000,
        "sku-0341": 100000,
        "sku-0342": 100000,
        "sku-0343": 100000,
        "sku-0344": 100000,
        "sku-0345": 100000,
        "sku-0346": 100000,
        "sku-0347": 100000,
        "sku-0348": 100000,
        "sku-0349": 100000,
        "sku-0350": 100000,
        "sku-0351": 100000,
        "sku-0352": 100000,
        "sku-0353": 100000,
        "sku-0354": 100000,
        "sku-0355": 100000,
        "sku-0356": 100000,
        "sku-0357": 100000,
        "sku-0358": 100000,
        "sku-0359": 100000,
        "sku-0360": 100000,
        "sku-0361": 100000,
        "sku-0362": 100000,
        "sku-0363": 100000,
        "sku-0364": 100000,
        "sku-0365": 100000,
        "sku-0366": 100000,
        "sku-0367": 100000,
        "sku-0368": 100000,
        "sku-0369": 100000,
        "sku-0370": 100000,
        "sku-0371": 100000,
        "sku-0372": 100000,
        "sku-0373": 100000,
        "sku-0374": 100000,
        "sku-0375": 100000,
        "sku-0376": 100000,
        "sku-0377": 100000,
        "sku-0378": 100000,
        "sku-0379": 100000,
        "sku-0380": 100000,
        "sku-0381": 100000,
        "sku-0382": 100000,
        "sku-0383": 100000,
        "sku-0384": 100000,
        "sku-0385": 100000,
        "sku-0386": 100000,
        "sku-0387": 100000,
        "sku-0388": 100000,
        "sku-0389": 100000,
        "sku-0390": 100000,
        "sku-0391": 100000,
        "sku-0392": 100000,
        "sku-0393": 100000,
        "sku-0394": 100000,
        "sku-0395": 100000,
        "sku-0396": 100000,
        "sku-0397": 100000,
        "sku-0398": 100000,
        "sku-0399": 100000,
        "sku-0400": 100000,
        "sku-0401": 100000,
        "sku-0402": 100000,
        "sku-0403": 100000,
        "sku-0404": 100000,
        "sku-0405": 100000,
        "sku-0406": 100000,
        "sku-0407": 100000,
        "sku-0408": 100000,
        "sku-0409": 100000,
        "sku-0410": 100000,
        "sku-0411": 100000,
        "sku-0412": 100000,
        "sku-0413": 100000,
        "sku-0414": 100000,
        "sku-0415": 100000,
        "sku-0416": 100000,
        "sku-0417": 100000,
        "sku-0418": 100000,
        "sku-0419": 100000,
        "sku-0420": 100000,
        "sku-0421": 100000,
        "sku-0422": 100000,
        "sku-0423": 100000,
        "sku-0424": 100000,
        "sku-0425": 100000,
        "sku-0426": 100000,
        "sku-0427": 100000,
        "sku-0428": 100000,
        "sku-0429": 100000,
        "sku-0430": 100000,
        "sku-0431": 100000,
        "sku-0432": 100000,
        "sku-0433": 100000,
        "sku-0434": 100000,
        "sku-0435": 100000,
        "sku-0436": 100000,
        "sku-0437": 100000,
        "sku-0438": 100000,
        "sku-0439": 100000,
        "sku-0440": 100000,
        "sku-0441": 100000,
        "sku-0442": 100000,
        "sku-0443": 100000,
        "sku-0444": 100000,
        "sku-0445": 100000,
        "sku-0446": 100000,
        "sku-0447": 100000,
        "sku-0448": 100000,
        "sku-0449": 100000,
        "sku-0450": 100000,
        "sku-0451": 100000,
        "sku-0452": 100000,
        "sku-0453": 100000,
        "sku-0454": 100000,
        "sku-0455": 100000,
        "sku-0456": 100000,
        "sku-0457": 100000,
        "sku-0458": 100000,
        "sku-0459": 100000,
        "sku-0460": 100000,
        "sku-0461": 100000,
        "sku-0462": 100000,
        "sku-0463": 100000,
        "sku-0464": 100000,
        "sku-0465": 100000,
        "sku-0466": 100000,
        "sku-0467": 100000,
        "sku-0468": 100000,
        "sku-0469": 100000,
        "sku-0470": 100000,
        "sku-0471": 100000,
        "sku-0472": 100000,
        "sku-0473": 100000,
        "sku-0474": 100000,
        "sku-0475": 100000,
        "sku-0476": 100000,
        "sku-0477": 100000,
        "sku-0478": 100000,
        "sku-0479": 100000,
        "sku-0480": 100000,
        "sku-0481": 100000,
        "sku-0482": 100000,
        "sku-0483": 100000,
        "sku-0484": 100000,
        "sku-0485": 100000,
        "sku-0486": 100000,
        "sku-0487": 100000,
        "sku-0488": 100000,
        "sku-0489": 100000,
        "sku-0490": 100000,
        "sku-0491": 100000,
        "sku-0492": 100000,
        "sku-0493": 100000,
        "sku-0494": 100000,
        "sku-0495": 100000,
        "sku-0496": 100000,
        "sku-0497": 100000,
        "sku-0498": 100000,
        "sku-0499": 100000,
        "sku-0500": 100000,
        "sku-0501": 100000,
        "sku-0502": 100000,
        "sku-0503": 100000,
        "sku-0504": 100000,
        "sku-0505": 100000,
        "sku-0506": 100000,
        "sku-0507": 100000,
        "sku-0508": 100000,
        "sku-0509": 100000,
        "sku-0510": 100000,
        "sku-0511": 100000,
        "sku-0512": 100000,
        "sku-0513": 100000,
        "sku-0514": 100000,
        "sku-0515": 100000,
        "sku-0516": 100000,
        "sku-0517": 100000,
        "sku-0518": 100000,
        "sku-0519": 100000,
        "sku-0520": 100000,
        "sku-0521": 100000,
        "sku-0522": 100000,
        "sku-0523": 100000,
        "sku-0524": 100000,
        "sku-0525": 100000,
        "sku-0526": 100000,
        "sku-0527": 100000,
        "sku-0528": 100000,
        "sku-0529": 100000,
        "sku-0530": 100000,
        "sku-0531": 100000,
        "sku-0532": 100000,
        "sku-0533": 100000,
        "sku-0534": 100000,
        "sku-0535": 100000,
        "sku-0536": 100000,
        "sku-0537": 100000,
        "sku-0538": 100000,
        "sku-0539": 100000,
        "sku-0540": 100000,
        "sku-0541": 100000,
        "sku-0542": 100000,
        "sku-0543": 100000,
        "sku-0544": 100000,
        "sku-0545": 100000,
        "sku-0546": 100000,
        "sku-0547": 100000,
        "sku-0548": 100000,
        "sku-0549": 100000,
        "sku-0550": 100000,
        "sku-0551": 100000,
        "sku-0552": 100000,
        "sku-0553": 100000,
        "sku-0554": 100000,
        "sku-0555": 100000,
        "sku-0556": 100000,
        "sku-0557": 100000,
        "sku-0558": 100000,
        "sku-0559": 100000,
        "sku-0560": 100000,
        "sku-0561": 100000,
        "sku-0562": 100000,
        "sku-0563": 100000,
        "sku-0564": 100000,
        "sku-0565": 100000,
        "sku-0566": 100000,
        "sku-0567": 100000,
        "sku-0568": 100000,
        "sku-0569": 100000,
        "sku-0570": 100000,
        "sku-0571": 100000,
        "sku-0572": 100000,
        "sku-0573": 100000,
        "sku-0574": 100000,
        "sku-0575": 100000,
        "sku-0576": 100000,
        "sku-0577": 100000,
        "sku-0578": 100000,
        "sku-0579": 100000,
        "sku-0580": 100000,
        "sku-0581": 100000,
        "sku-0582": 100000,
        "sku-0583": 100000,
        "sku-0584": 100000,
        "sku-0585": 100000,
        "sku-0586": 100000,
        "sku-0587": 100000,
        "sku-0588": 100000,
        "sku-0589": 100000,
        "sku-0590": 100000,
        "sku-0591": 100000,
        "sku-0592": 100000,
        "sku-0593": 100000,
        "sku-0594": 100000,
        "sku-0595": 100000,
        "sku-0596": 100000,
        "sku-0597": 100000,
        "sku-0598": 100000,
        "sku-0599": 100000,
        "sku-0600": 100000,
        "sku-0601": 100000,
        "sku-0602": 100000,
        "sku-0603": 100000,
        "sku-0604": 100000,
        "sku-0605": 100000,
        "sku-0606": 100000,
        "sku-0607": 100000,
        "sku-0608": 100000,
        "sku-0609": 100000,
        "sku-0610": 100000,
        "sku-0611": 100000,
        "sku-0612": 100000,
        "sku-0613": 100000,
        "sku-0614": 100000,
        "sku-0615": 100000,
        "sku-0616": 100000,
        "sku-0617": 100000,
        "sku-0618": 100000,
        "sku-0619": 100000,
        "sku-0620": 100000,
        "sku-0621": 100000,
        "sku-0622": 100000,
        "sku-0623": 100000,
        "sku-0624": 100000,
        "sku-0625": 100000,
        "sku-0626": 100000,
        "sku-0627": 100000,
        "sku-0628": 100000,
        "sku-0629": 100000,
        "sku-0630": 100000,
        "sku-0631": 100000,
        "sku-0632": 100000,
        "sku-0633": 100000,
        "sku-0634": 100000,
        "sku-0635": 100000,
        "sku-0636": 100000,
        "sku-0637": 100000,
        "sku-0638": 100000,
        "sku-0639": 100000,
        "sku-0640": 100000,
        "sku-0641": 100000,
        "sku-0642": 100000,
        "sku-0643": 100000,
        "sku-0644": 100000,
        "sku-0645": 100000,
        "sku-0646": 100000,
        "sku-0647": 100000,
        "sku-0648": 100000,
        "sku-0649": 100000,
        "sku-0650": 100000,
        "sku-0651": 100000,
        "sku-0652": 100000,
        "sku-0653": 100000,
        "sku-0654": 100000,
        "sku-0655": 100000,
        "sku-0656": 100000,
        "sku-0657": 100000,
        "sku-0658": 100000,
        "sku-0659": 100000,
        "sku-0660": 100000,
        "sku-0661": 100000,
        "sku-0662": 100000,
        "sku-0663": 100000,
        "sku-0664": 100000,
        "sku-0665": 100000,
        "sku-0666": 100000,
        "sku-0667": 100000,
        "sku-0668": 100000,
        "sku-0669": 100000,
        "sku-0670": 100000,
        "sku-0671": 100000,
        "sku-0672": 100000,
        "sku-0673": 100000,
        "sku-0674": 100000,
        "sku-0675": 100000,
        "sku-0676": 100000,
        "sku-0677": 100000,
        "sku-0678": 100000,
        "sku-0679": 100000,
        "sku-0680": 100000,
        "sku-0681": 100000,
        "sku-0682": 100000,
        "sku-0683": 100000,
        "sku-0684": 100000,
        "sku-0685": 100000,
        "sku-0686": 100000,
        "sku-0687": 100000,
        "sku-0688": 100000,
        "sku-0689": 100000,
        "sku-0690": 100000,
        "sku-0691": 100000,
        "sku-0692": 100000,
        "sku-0693": 100000,
        "sku-0694": 100000,
        "sku-0695": 100000,
        "sku-0696": 100000,
        "sku-0697": 100000,
        "sku-0698": 100000,
        "sku-0699": 100000,
        "sku-0700": 100000,
        "sku-0701": 100000,
        "sku-0702": 100000,
        "sku-0703": 100000,
        "sku-0704": 100000,
        "sku-0705": 100000,
        "sku-0706": 100000,
        "sku-0707": 100000,
        "sku-0708": 100000,
        "sku-0709": 100000,
        "sku-0710": 100000,
        "sku-0711": 100000,
        "sku-0712": 100000,
        "sku-0713": 100000,
        "sku-0714": 100000,
        "sku-0715": 100000,
        "sku-0716": 100000,
        "sku-0717": 100000,
        "sku-0718": 100000,
        "sku-0719": 100000,
        "sku-0720": 100000,
        "sku-0721": 100000,
        "sku-0722": 100000,
        "sku-0723": 100000,
        "sku-0724": 100000,
        "sku-0725": 100000,
        "sku-0726": 100000,
        "sku-0727": 100000,
        "sku-0728": 100000,
        "sku-0729": 100000,
        "sku-0730": 100000,
        "sku-0731": 100000,
        "sku-0732": 100000,
        "sku-0733": 100000,
        "sku-0734": 100000,
        "sku-0735": 100000,
        "sku-0736": 100000,
        "sku-0737": 100000,
        "sku-0738": 100000,
        "sku-0739": 100000,
        "sku-0740": 100000,
        "sku-0741": 100000,
        "sku-0742": 100000,
        "sku-0743": 100000,
        "sku-0744": 100000,
        "sku-0745": 100000,
        "sku-0746": 100000,
        "sku-0747": 100000,
        "sku-0748": 100000,
        "sku-0749": 100000,
        "sku-0750": 100000,
        "sku-0751": 100000,
        "sku-0752": 100000,
        "sku-0753": 100000,
        "sku-0754": 100000,
        "sku-0755": 100000,
        "sku-0756": 100000,
        "sku-0757": 100000,
        "sku-0758": 100000,
        "sku-0759": 100000,
        "sku-0760": 100000,
        "sku-0761": 100000,
        "sku-0762": 100000,
        "sku-0763": 100000,
        "sku-0764": 100000,
        "sku-0765": 100000,
        "sku-0766": 100000,
        "sku-0767": 100000,
        "sku-0768": 100000,
        "sku-0769": 100000,
        "sku-0770": 100000,
        "sku-0771": 100000,
        "sku-0772": 100000,
        "sku-0773": 100000,
        "sku-0774": 100000,
        "sku-0775": 100000,
        "sku-0776": 100000,
        "sku-0777": 100000,
        "sku-0778": 100000,
        "sku-0779": 100000,
        "sku-0780": 100000,
        "sku-0781": 100000,
        "sku-0782": 100000,
        "sku-0783": 100000,
        "sku-0784": 100000,
        "sku-0785": 100000,
        "sku-0786": 100000,
        "sku-0787": 100000,
        "sku-0788": 100000,
        "sku-0789": 100000,
        "sku-0790": 100000,
        "sku-0791": 100000,
        "sku-0792": 100000,
        "sku-0793": 100000,
        "sku-0794": 100000,
        "sku-0795": 100000,
        "sku-0796": 100000,
        "sku-0797": 100000,
        "sku-0798": 100000,
        "sku-0799": 100000,
        "sku-0800": 100000,
        "sku-0801": 100000,
        "sku-0802": 100000,
        "sku-0803": 100000,
        "sku-0804": 100000,
        "sku-0805": 100000,
        "sku-0806": 100000,
        "sku-0807": 100000,
        "sku-0808": 100000,
        "sku-0809": 100000,
        "sku-0810": 100000,
        "sku-0811": 100000,
        "sku-0812": 100000,
        "sku-0813": 100000,
        "sku-0814": 100000,
        "sku-0815": 100000,
        "sku-0816": 100000,
        "sku-0817": 100000,
        "sku-0818": 100000,
        "sku-0819": 100000,
        "sku-0820": 100000,
        "sku-0821": 100000,
        "sku-0822": 100000,
        "sku-0823": 100000,
        "sku-0824": 100000,
        "sku-0825": 100000,
        "sku-0826": 100000,
        "sku-0827": 100000,
        "sku-0828": 100000,
        "sku-0829": 100000,
        "sku-0830": 100000,
        "sku-0831": 100000,
        "sku-0832": 100000,
        "sku-0833": 100000,
        "sku-0834": 100000,
        "sku-0835": 100000,
        "sku-0836": 100000,
        "sku-0837": 100000,
        "sku-0838": 100000,
        "sku-0839": 100000,
        "sku-0840": 100000,
        "sku-0841": 100000,
        "sku-0842": 100000,
        "sku-0843": 100000,
        "sku-0844": 100000,
        "sku-0845": 100000,
        "sku-0846": 100000,
        "sku-0847": 100000,
        "sku-0848": 100000,
        "sku-0849": 100000,
        "sku-0850": 100000,
        "sku-0851": 100000,
        "sku-0852": 100000,
        "sku-0853": 100000,
        "sku-0854": 100000,
        "sku-0855": 100000,
        "sku-0856": 100000,
        "sku-0857": 100000,
        "sku-0858": 100000,
        "sku-0859": 100000,
        "sku-0860": 100000,
        "sku-0861": 100000,
        "sku-0862": 100000,
        "sku-0863": 100000,
        "sku-0864": 100000,
        "sku-0865": 100000,
        "sku-0866": 100000,
        "sku-0867": 100000,
        "sku-0868": 100000,
        "sku-0869": 100000,
        "sku-0870": 100000,
        "sku-0871": 100000,
        "sku-0872": 100000,
        "sku-0873": 100000,
        "sku-0874": 100000,
        "sku-0875": 100000,
        "sku-0876": 100000,
        "sku-0877": 100000,
        "sku-0878": 100000,
        "sku-0879": 100000,
        "sku-0880": 100000,
        "sku-0881": 100000,
        "sku-0882": 100000,
        "sku-0883": 100000,
        "sku-0884": 100000,
        "sku-0885": 100000,
        "sku-0886": 100000,
        "sku-0887": 100000,
        "sku-0888": 100000,
        "sku-0889": 100000,
        "sku-0890": 100000,
        "sku-0891": 100000,
        "sku-0892": 100000,
        "sku-0893": 100000,
        "sku-0894": 100000,
        "sku-0895": 100000,
        "sku-0896": 100000,
        "sku-0897": 100000,
        "sku-0898": 100000,
        "sku-0899": 100000,
        "sku-0900": 100000,
        "sku-0901": 100000,
        "sku-0902": 100000,
        "sku-0903": 100000,
        "sku-0904": 100000,
        "sku-0905": 100000,
        "sku-0906": 100000,
        "sku-0907": 100000,
        "sku-0908": 100000,
        "sku-0909": 100000,
        "sku-0910": 100000,
        "sku-0911": 100000,
        "sku-0912": 100000,
        "sku-0913": 100000,
        "sku-0914": 100000,
        "sku-0915": 100000,
        "sku-0916": 100000,
        "sku-0917": 100000,
        "sku-0918": 100000,
        "sku-0919": 100000,
        "sku-0920": 100000,
        "sku-0921": 100000,
        "sku-0922": 100000,
        "sku-0923": 100000,
        "sku-0924": 100000,
        "sku-0925": 100000,
        "sku-0926": 100000,
        "sku-0927": 100000,
        "sku-0928": 100000,
        "sku-0929": 100000,
        "sku-0930": 100000,
        "sku-0931": 100000,
        "sku-0932": 100000,
        "sku-0933": 100000,
        "sku-0934": 100000,
        "sku-0935": 100000,
        "sku-0936": 100000,
        "sku-0937": 100000,
        "sku-0938": 100000,
        "sku-0939": 100000,
        "sku-0940": 100000,
        "sku-0941": 100000,
        "sku-0942": 100000,
        "sku-0943": 100000,
        "sku-0944": 100000,
        "sku-0945": 100000,
        "sku-0946": 100000,
        "sku-0947": 100000,
        "sku-0948": 100000,
        "sku-0949": 100000,
        "sku-0950": 100000,
        "sku-0951": 100000,
        "sku-0952": 100000,
        "sku-0953": 100000,
        "sku-0954": 100000,
        "sku-0955": 100000,
        "sku-0956": 100000,
        "sku-0957": 100000,
        "sku-0958": 100000,
        "sku-0959": 100000,
        "sku-0960": 100000,
        "sku-0961": 100000,
        "sku-0962": 100000,
        "sku-0963": 100000,
        "sku-0964": 100000,
        "sku-0965": 100000,
        "sku-0966": 100000,
        "sku-0967": 100000,
        "sku-0968": 100000,
        "sku-0969": 100000,
        "sku-0970": 100000,
        "sku-0971": 100000,
        "sku-0972": 100000,
        "sku-0973": 100000,
        "sku-0974": 100000,
        "sku-0975": 100000,
        "sku-0976": 100000,
        "sku-0977": 100000,
        "sku-0978": 100000,
        "sku-0979": 100000,
        "sku-0980": 100000,
        "sku-0981": 100000,
        "sku-0982": 100000,
        "sku-0983": 100000,
        "sku-0984": 100000,
        "sku-0985": 100000,
        "sku-0986": 100000,
        "sku-0987": 100000,
        "sku-0988": 100000,
        "sku-0989": 100000,
        "sku-0990": 100000,
        "sku-0991": 100000,
        "sku-0992": 100000,
        "sku-0993": 100000,
        "sku-0994": 100000,
        "sku-0995": 100000,
        "sku-0996": 100000,
        "sku-0997": 100000,
        "sku-0998": 100000,
        "sku-0999": 100000,
        "sku-1000": 100000,
        "sku-1001": 100000,
        "sku-1002": 100000,
        "sku-1003": 100000,
        "sku-1004": 100000,
        "sku-1005": 100000,
        "sku-1006": 100000,
        "sku-1007": 100000,
        "sku-1008": 100000,
        "sku-1009": 100000,
        "sku-1010": 100000,
        "sku-1011": 100000,
        "sku-1012": 100000,
        "sku-1013": 100000,
        "sku-1014": 100000,
        "sku-1015": 100000,
        "sku-1016": 100000,
        "sku-1017": 100000,
        "sku-1018": 100000,
        "sku-1019": 100000,
        "sku-1020": 100000,
        "sku-1021": 100000,
        "sku-1022": 100000,
        "sku-1023": 100000
      },
      "operations": [
        {
          "items": {
            "sku-0001": 10,
            "sku-0049": 8,
            "sku-0852": 1
          },
          "now": 0,
          "op": "reserve",
          "request_id": "request-0",
          "reservation_id": "r-0",
          "ttl": 100000
        },
        {
          "now": 2,
          "op": "available",
          "sku": "sku-0368"
        },
        {
          "now": 4,
          "op": "confirm",
          "request_id": "request-2",
          "reservation_id": "r-0"
        },
        {
          "items": {
            "sku-0437": 8
          },
          "now": 4,
          "op": "reserve",
          "request_id": "request-3",
          "reservation_id": "r-3",
          "ttl": 0
        },
        {
          "items": {
            "sku-0303": 3,
            "sku-0621": 3,
            "sku-0711": 4,
            "sku-0725": 11
          },
          "now": 4,
          "op": "reserve",
          "request_id": "request-4",
          "reservation_id": "r-4",
          "ttl": 0
        },
        {
          "items": {
            "sku-0108": 6,
            "sku-0354": 2,
            "sku-0650": 2
          },
          "now": 6,
          "op": "reserve",
          "request_id": "request-5",
          "reservation_id": "r-5",
          "ttl": null
        },
        {
          "now": 8,
          "op": "available",
          "sku": "sku-0210"
        },
        {
          "items": {
            "sku-0216": 3,
            "sku-0271": 2,
            "sku-0619": 9
          },
          "now": 10,
          "op": "reserve",
          "request_id": "request-7",
          "reservation_id": "r-7",
          "ttl": null
        },
        {
          "items": {
            "sku-0014": 9,
            "sku-0081": 3,
            "sku-0496": 12,
            "sku-0734": 3,
            "sku-0742": 9,
            "sku-0926": 12
          },
          "now": 12,
          "op": "reserve",
          "request_id": "request-8",
          "reservation_id": "r-8",
          "ttl": 100000
        },
        {
          "items": {
            "sku-0001": 10,
            "sku-0049": 8,
            "sku-0852": 1
          },
          "now": 13,
          "op": "reserve",
          "request_id": "request-0",
          "reservation_id": "r-0",
          "ttl": 100000
        },
        {
          "items": {
            "sku-0785": 3
          },
          "now": 14,
          "op": "reserve",
          "request_id": "request-10",
          "reservation_id": "r-10",
          "ttl": 8
        },
        {
          "now": 15,
          "op": "available",
          "sku": "sku-0752"
        },
        {
          "now": 17,
          "op": "confirm",
          "request_id": "request-12",
          "reservation_id": "r-7"
        },
        {
          "items": {
            "sku-0007": 9,
            "sku-0092": 2,
            "sku-0239": 8,
            "sku-0329": 1,
            "sku-0339": 3,
            "sku-0447": 9,
            "sku-0682": 8,
            "sku-0869": 3
          },
          "now": 17,
          "op": "reserve",
          "request_id": "request-13",
          "reservation_id": "r-13",
          "ttl": 100000
        },
        {
          "now": 17,
          "op": "confirm",
          "request_id": "request-14",
          "reservation_id": "r-3"
        },
        {
          "items": {
            "sku-0080": 7,
            "sku-0274": 9,
            "sku-0516": 4,
            "sku-0577": 12,
            "sku-0646": 8,
            "sku-0859": 4
          },
          "now": 19,
          "op": "reserve",
          "request_id": "request-15",
          "reservation_id": "r-15",
          "ttl": 0
        },
        {
          "items": {
            "sku-0223": 12,
            "sku-0349": 7,
            "sku-0367": 1,
            "sku-0411": 4,
            "sku-0525": 10,
            "sku-0530": 11,
            "sku-0532": 5,
            "sku-0743": 8
          },
          "now": 19,
          "op": "reserve",
          "request_id": "request-16",
          "reservation_id": "r-16",
          "ttl": 100000
        },
        {
          "items": {
            "sku-0825": 12
          },
          "now": 19,
          "op": "reserve",
          "request_id": "request-17",
          "reservation_id": "r-17",
          "ttl": 64
        },
        {
          "items": {
            "sku-0089": 8
          },
          "now": 19,
          "op": "reserve",
          "request_id": "request-18",
          "reservation_id": "r-18",
          "ttl": 0
        },
        {
          "now": 21,
          "op": "cancel",
          "request_id": "request-19",
          "reservation_id": "missing-19"
        },
        {
          "now": 22,
          "op": "available",
          "sku": "sku-0900"
        },
        {
          "now": 24,
          "op": "confirm",
          "request_id": "request-21",
          "reservation_id": "r-7"
        },
        {
          "now": 25,
          "op": "available",
          "sku": "sku-0748"
        },
        {
          "items": {
            "sku-0249": 2,
            "sku-0258": 12,
            "sku-0573": 11,
            "sku-0621": 12,
            "sku-0842": 3,
            "sku-0980": 6
          },
          "now": 26,
          "op": "reserve",
          "request_id": "request-23",
          "reservation_id": "r-23",
          "ttl": 1
        },
        {
          "items": {
            "sku-0211": 10,
            "sku-0422": 8,
            "sku-0465": 1,
            "sku-0532": 1,
            "sku-0583": 12,
            "sku-0683": 1,
            "sku-0994": 12
          },
          "now": 27,
          "op": "reserve",
          "request_id": "request-24",
          "reservation_id": "r-24",
          "ttl": 100000
        },
        {
          "now": 27,
          "op": "confirm",
          "request_id": "request-25",
          "reservation_id": "r-16"
        },
        {
          "now": 28,
          "op": "cancel",
          "request_id": "request-19",
          "reservation_id": "missing-19"
        },
        {
          "now": 30,
          "op": "cancel",
          "request_id": "request-27",
          "reservation_id": "missing-27"
        },
        {
          "items": {
            "sku-0222": 7,
            "sku-0235": 11,
            "sku-0609": 2,
            "sku-0624": 2,
            "sku-0820": 1,
            "sku-0937": 12
          },
          "now": 31,
          "op": "reserve",
          "request_id": "request-28",
          "reservation_id": "r-28",
          "ttl": 8
        },
        {
          "items": {
            "sku-0017": 1,
            "sku-0160": 11,
            "sku-0685": 2,
            "sku-0865": 8
          },
          "now": 33,
          "op": "reserve",
          "request_id": "request-29",
          "reservation_id": "r-29",
          "ttl": 0
        },
        {
          "now": 35,
          "op": "confirm",
          "request_id": "request-30",
          "reservation_id": "r-3"
        },
        {
          "now": 37,
          "op": "confirm",
          "request_id": "request-25",
          "reservation_id": "r-16"
        }
      ]
    }
  },
  {
    "expected": {
      "available": {
        "sku-0000": 219,
        "sku-0001": 108,
        "sku-0002": 204,
        "sku-0003": 76,
        "sku-0004": 248,
        "sku-0005": 244,
        "sku-0006": 208,
        "sku-0007": 227,
        "sku-0008": 155,
        "sku-0009": 83,
        "sku-0010": 91,
        "sku-0011": 109,
        "sku-0012": 78,
        "sku-0013": 191,
        "sku-0014": 197,
        "sku-0015": 194,
        "sku-0016": 123,
        "sku-0017": 73,
        "sku-0018": 58,
        "sku-0019": 199,
        "sku-0020": 165,
        "sku-0021": 75,
        "sku-0022": 66,
        "sku-0023": 204,
        "sku-0024": 98,
        "sku-0025": 77,
        "sku-0026": 156,
        "sku-0027": 188,
        "sku-0028": 86,
        "sku-0029": 172,
        "sku-0030": 171,
        "sku-0031": 138,
        "sku-0032": 223,
        "sku-0033": 206,
        "sku-0034": 236,
        "sku-0035": 176,
        "sku-0036": 207,
        "sku-0037": 183,
        "sku-0038": 185,
        "sku-0039": 250,
        "sku-0040": 226,
        "sku-0041": 166,
        "sku-0042": 113,
        "sku-0043": 207,
        "sku-0044": 238,
        "sku-0045": 73,
        "sku-0046": 156,
        "sku-0047": 198,
        "sku-0048": 198,
        "sku-0049": 152,
        "sku-0050": 110,
        "sku-0051": 194,
        "sku-0052": 190,
        "sku-0053": 50,
        "sku-0054": 96,
        "sku-0055": 109,
        "sku-0056": 205,
        "sku-0057": 87,
        "sku-0058": 229,
        "sku-0059": 238,
        "sku-0060": 69,
        "sku-0061": 138,
        "sku-0062": 239,
        "sku-0063": 155,
        "sku-0064": 234,
        "sku-0065": 218,
        "sku-0066": 114,
        "sku-0067": 177,
        "sku-0068": 66,
        "sku-0069": 59,
        "sku-0070": 128,
        "sku-0071": 148,
        "sku-0072": 158,
        "sku-0073": 174,
        "sku-0074": 164,
        "sku-0075": 198,
        "sku-0076": 178,
        "sku-0077": 93,
        "sku-0078": 130,
        "sku-0079": 193,
        "sku-0080": 107,
        "sku-0081": 239,
        "sku-0082": 168,
        "sku-0083": 60,
        "sku-0084": 69,
        "sku-0085": 232,
        "sku-0086": 180,
        "sku-0087": 142,
        "sku-0088": 219,
        "sku-0089": 78,
        "sku-0090": 115,
        "sku-0091": 154,
        "sku-0092": 150,
        "sku-0093": 103,
        "sku-0094": 202,
        "sku-0095": 248,
        "sku-0096": 108,
        "sku-0097": 180,
        "sku-0098": 83,
        "sku-0099": 149,
        "sku-0100": 172,
        "sku-0101": 62,
        "sku-0102": 221,
        "sku-0103": 201,
        "sku-0104": 72,
        "sku-0105": 82,
        "sku-0106": 213,
        "sku-0107": 202,
        "sku-0108": 201,
        "sku-0109": 136,
        "sku-0110": 221,
        "sku-0111": 103,
        "sku-0112": 205,
        "sku-0113": 225,
        "sku-0114": 85,
        "sku-0115": 140,
        "sku-0116": 77,
        "sku-0117": 128,
        "sku-0118": 162,
        "sku-0119": 170,
        "sku-0120": 250,
        "sku-0121": 161,
        "sku-0122": 207,
        "sku-0123": 207,
        "sku-0124": 213,
        "sku-0125": 54,
        "sku-0126": 239,
        "sku-0127": 141,
        "sku-0128": 165,
        "sku-0129": 125,
        "sku-0130": 88,
        "sku-0131": 73,
        "sku-0132": 89,
        "sku-0133": 145,
        "sku-0134": 229,
        "sku-0135": 182,
        "sku-0136": 214,
        "sku-0137": 141,
        "sku-0138": 141,
        "sku-0139": 140,
        "sku-0140": 80,
        "sku-0141": 160,
        "sku-0142": 244,
        "sku-0143": 101,
        "sku-0144": 65,
        "sku-0145": 126,
        "sku-0146": 133,
        "sku-0147": 50,
        "sku-0148": 231,
        "sku-0149": 243,
        "sku-0150": 174,
        "sku-0151": 179,
        "sku-0152": 171,
        "sku-0153": 242,
        "sku-0154": 128,
        "sku-0155": 246,
        "sku-0156": 179,
        "sku-0157": 68,
        "sku-0158": 157,
        "sku-0159": 181,
        "sku-0160": 201,
        "sku-0161": 179,
        "sku-0162": 77,
        "sku-0163": 131,
        "sku-0164": 139,
        "sku-0165": 183,
        "sku-0166": 228,
        "sku-0167": 165,
        "sku-0168": 191,
        "sku-0169": 223,
        "sku-0170": 177,
        "sku-0171": 176,
        "sku-0172": 169,
        "sku-0173": 171,
        "sku-0174": 197,
        "sku-0175": 124,
        "sku-0176": 215,
        "sku-0177": 130,
        "sku-0178": 187,
        "sku-0179": 135,
        "sku-0180": 212,
        "sku-0181": 110,
        "sku-0182": 123,
        "sku-0183": 219,
        "sku-0184": 85,
        "sku-0185": 205,
        "sku-0186": 229,
        "sku-0187": 173,
        "sku-0188": 158,
        "sku-0189": 158,
        "sku-0190": 115,
        "sku-0191": 152,
        "sku-0192": 147,
        "sku-0193": 122,
        "sku-0194": 202,
        "sku-0195": 151,
        "sku-0196": 215,
        "sku-0197": 129,
        "sku-0198": 167,
        "sku-0199": 83,
        "sku-0200": 98,
        "sku-0201": 132,
        "sku-0202": 95,
        "sku-0203": 207,
        "sku-0204": 66,
        "sku-0205": 229,
        "sku-0206": 219,
        "sku-0207": 180,
        "sku-0208": 243,
        "sku-0209": 249,
        "sku-0210": 76,
        "sku-0211": 128,
        "sku-0212": 159,
        "sku-0213": 62,
        "sku-0214": 71,
        "sku-0215": 85,
        "sku-0216": 57,
        "sku-0217": 211,
        "sku-0218": 155,
        "sku-0219": 202,
        "sku-0220": 106,
        "sku-0221": 82,
        "sku-0222": 175,
        "sku-0223": 100,
        "sku-0224": 129,
        "sku-0225": 99,
        "sku-0226": 98,
        "sku-0227": 238,
        "sku-0228": 137,
        "sku-0229": 209,
        "sku-0230": 80,
        "sku-0231": 64,
        "sku-0232": 244,
        "sku-0233": 190,
        "sku-0234": 209,
        "sku-0235": 137,
        "sku-0236": 146,
        "sku-0237": 201,
        "sku-0238": 139,
        "sku-0239": 215,
        "sku-0240": 56,
        "sku-0241": 73,
        "sku-0242": 100,
        "sku-0243": 136,
        "sku-0244": 119,
        "sku-0245": 217,
        "sku-0246": 101,
        "sku-0247": 71,
        "sku-0248": 169,
        "sku-0249": 168,
        "sku-0250": 120,
        "sku-0251": 70,
        "sku-0252": 87,
        "sku-0253": 94,
        "sku-0254": 112,
        "sku-0255": 169,
        "sku-0256": 173,
        "sku-0257": 135,
        "sku-0258": 92,
        "sku-0259": 177,
        "sku-0260": 59,
        "sku-0261": 194,
        "sku-0262": 139,
        "sku-0263": 237,
        "sku-0264": 197,
        "sku-0265": 149,
        "sku-0266": 161,
        "sku-0267": 93,
        "sku-0268": 52,
        "sku-0269": 177,
        "sku-0270": 241,
        "sku-0271": 55,
        "sku-0272": 83,
        "sku-0273": 74,
        "sku-0274": 153,
        "sku-0275": 191,
        "sku-0276": 170,
        "sku-0277": 162,
        "sku-0278": 104,
        "sku-0279": 95,
        "sku-0280": 111,
        "sku-0281": 215,
        "sku-0282": 90,
        "sku-0283": 242,
        "sku-0284": 110,
        "sku-0285": 74,
        "sku-0286": 51,
        "sku-0287": 163,
        "sku-0288": 125,
        "sku-0289": 117,
        "sku-0290": 66,
        "sku-0291": 249,
        "sku-0292": 151,
        "sku-0293": 137,
        "sku-0294": 203,
        "sku-0295": 237,
        "sku-0296": 140,
        "sku-0297": 203,
        "sku-0298": 231,
        "sku-0299": 187,
        "sku-0300": 100,
        "sku-0301": 195,
        "sku-0302": 209,
        "sku-0303": 177,
        "sku-0304": 157,
        "sku-0305": 52,
        "sku-0306": 117,
        "sku-0307": 93,
        "sku-0308": 234,
        "sku-0309": 115,
        "sku-0310": 222,
        "sku-0311": 109,
        "sku-0312": 91,
        "sku-0313": 227,
        "sku-0314": 100,
        "sku-0315": 178,
        "sku-0316": 238,
        "sku-0317": 186,
        "sku-0318": 81,
        "sku-0319": 52,
        "sku-0320": 179,
        "sku-0321": 164,
        "sku-0322": 68,
        "sku-0323": 80,
        "sku-0324": 138,
        "sku-0325": 165,
        "sku-0326": 172,
        "sku-0327": 113,
        "sku-0328": 130,
        "sku-0329": 235,
        "sku-0330": 221,
        "sku-0331": 152,
        "sku-0332": 181,
        "sku-0333": 227,
        "sku-0334": 193,
        "sku-0335": 201,
        "sku-0336": 172,
        "sku-0337": 215,
        "sku-0338": 160,
        "sku-0339": 212,
        "sku-0340": 165,
        "sku-0341": 76,
        "sku-0342": 90,
        "sku-0343": 151,
        "sku-0344": 224,
        "sku-0345": 139,
        "sku-0346": 59,
        "sku-0347": 119,
        "sku-0348": 247,
        "sku-0349": 68,
        "sku-0350": 64,
        "sku-0351": 144,
        "sku-0352": 122,
        "sku-0353": 148,
        "sku-0354": 64,
        "sku-0355": 191,
        "sku-0356": 90,
        "sku-0357": 193,
        "sku-0358": 211,
        "sku-0359": 64,
        "sku-0360": 196,
        "sku-0361": 138,
        "sku-0362": 86,
        "sku-0363": 58,
        "sku-0364": 173,
        "sku-0365": 113,
        "sku-0366": 153,
        "sku-0367": 154,
        "sku-0368": 139,
        "sku-0369": 161,
        "sku-0370": 168,
        "sku-0371": 134,
        "sku-0372": 146,
        "sku-0373": 226,
        "sku-0374": 183,
        "sku-0375": 66,
        "sku-0376": 108,
        "sku-0377": 98,
        "sku-0378": 60,
        "sku-0379": 209,
        "sku-0380": 102,
        "sku-0381": 231,
        "sku-0382": 188,
        "sku-0383": 75,
        "sku-0384": 165,
        "sku-0385": 184,
        "sku-0386": 215,
        "sku-0387": 124,
        "sku-0388": 216,
        "sku-0389": 246,
        "sku-0390": 180,
        "sku-0391": 130,
        "sku-0392": 175,
        "sku-0393": 187,
        "sku-0394": 196,
        "sku-0395": 87,
        "sku-0396": 77,
        "sku-0397": 230,
        "sku-0398": 193,
        "sku-0399": 116,
        "sku-0400": 194,
        "sku-0401": 231,
        "sku-0402": 144,
        "sku-0403": 93,
        "sku-0404": 139,
        "sku-0405": 140,
        "sku-0406": 144,
        "sku-0407": 201,
        "sku-0408": 189,
        "sku-0409": 82,
        "sku-0410": 74,
        "sku-0411": 95,
        "sku-0412": 212,
        "sku-0413": 145,
        "sku-0414": 118,
        "sku-0415": 247,
        "sku-0416": 144,
        "sku-0417": 156,
        "sku-0418": 133,
        "sku-0419": 241,
        "sku-0420": 176,
        "sku-0421": 53,
        "sku-0422": 158,
        "sku-0423": 76,
        "sku-0424": 59,
        "sku-0425": 163,
        "sku-0426": 236,
        "sku-0427": 245,
        "sku-0428": 122,
        "sku-0429": 202,
        "sku-0430": 153,
        "sku-0431": 167,
        "sku-0432": 55,
        "sku-0433": 210,
        "sku-0434": 103,
        "sku-0435": 66,
        "sku-0436": 68,
        "sku-0437": 107,
        "sku-0438": 158,
        "sku-0439": 188,
        "sku-0440": 68,
        "sku-0441": 197,
        "sku-0442": 179,
        "sku-0443": 71,
        "sku-0444": 209,
        "sku-0445": 105,
        "sku-0446": 109,
        "sku-0447": 65,
        "sku-0448": 93,
        "sku-0449": 121,
        "sku-0450": 119,
        "sku-0451": 157,
        "sku-0452": 203,
        "sku-0453": 176,
        "sku-0454": 213,
        "sku-0455": 210,
        "sku-0456": 75,
        "sku-0457": 55,
        "sku-0458": 205,
        "sku-0459": 70,
        "sku-0460": 193,
        "sku-0461": 112,
        "sku-0462": 50,
        "sku-0463": 97,
        "sku-0464": 206,
        "sku-0465": 169,
        "sku-0466": 250,
        "sku-0467": 199,
        "sku-0468": 148,
        "sku-0469": 146,
        "sku-0470": 144,
        "sku-0471": 227,
        "sku-0472": 196,
        "sku-0473": 66,
        "sku-0474": 192,
        "sku-0475": 174,
        "sku-0476": 130,
        "sku-0477": 54,
        "sku-0478": 139,
        "sku-0479": 129,
        "sku-0480": 79,
        "sku-0481": 189,
        "sku-0482": 188,
        "sku-0483": 196,
        "sku-0484": 167,
        "sku-0485": 164,
        "sku-0486": 146,
        "sku-0487": 167,
        "sku-0488": 81,
        "sku-0489": 154,
        "sku-0490": 148,
        "sku-0491": 148,
        "sku-0492": 183,
        "sku-0493": 196,
        "sku-0494": 166,
        "sku-0495": 156,
        "sku-0496": 158,
        "sku-0497": 102,
        "sku-0498": 95,
        "sku-0499": 181,
        "sku-0500": 181,
        "sku-0501": 133,
        "sku-0502": 110,
        "sku-0503": 130,
        "sku-0504": 201,
        "sku-0505": 168,
        "sku-0506": 72,
        "sku-0507": 96,
        "sku-0508": 246,
        "sku-0509": 227,
        "sku-0510": 204,
        "sku-0511": 146,
        "sku-0512": 234,
        "sku-0513": 149,
        "sku-0514": 167,
        "sku-0515": 240,
        "sku-0516": 139,
        "sku-0517": 105,
        "sku-0518": 237,
        "sku-0519": 91,
        "sku-0520": 233,
        "sku-0521": 200,
        "sku-0522": 225,
        "sku-0523": 92,
        "sku-0524": 248,
        "sku-0525": 48,
        "sku-0526": 65,
        "sku-0527": 233,
        "sku-0528": 101,
        "sku-0529": 203,
        "sku-0530": 122,
        "sku-0531": 95,
        "sku-0532": 207,
        "sku-0533": 77,
        "sku-0534": 198,
        "sku-0535": 81,
        "sku-0536": 228,
        "sku-0537": 108,
        "sku-0538": 204,
        "sku-0539": 218,
        "sku-0540": 195,
        "sku-0541": 127,
        "sku-0542": 90,
        "sku-0543": 104,
        "sku-0544": 177,
        "sku-0545": 231,
        "sku-0546": 144,
        "sku-0547": 238,
        "sku-0548": 105,
        "sku-0549": 166,
        "sku-0550": 69,
        "sku-0551": 118,
        "sku-0552": 190,
        "sku-0553": 188,
        "sku-0554": 230,
        "sku-0555": 210,
        "sku-0556": 132,
        "sku-0557": 81,
        "sku-0558": 192,
        "sku-0559": 169,
        "sku-0560": 194,
        "sku-0561": 74,
        "sku-0562": 66,
        "sku-0563": 206,
        "sku-0564": 122,
        "sku-0565": 222,
        "sku-0566": 65,
        "sku-0567": 80,
        "sku-0568": 182,
        "sku-0569": 153,
        "sku-0570": 210,
        "sku-0571": 154,
        "sku-0572": 175,
        "sku-0573": 83,
        "sku-0574": 213,
        "sku-0575": 57,
        "sku-0576": 215,
        "sku-0577": 132,
        "sku-0578": 87,
        "sku-0579": 131,
        "sku-0580": 117,
        "sku-0581": 248,
        "sku-0582": 232,
        "sku-0583": 157,
        "sku-0584": 56,
        "sku-0585": 130,
        "sku-0586": 177,
        "sku-0587": 77,
        "sku-0588": 194,
        "sku-0589": 160,
        "sku-0590": 68,
        "sku-0591": 176,
        "sku-0592": 173,
        "sku-0593": 200,
        "sku-0594": 95,
        "sku-0595": 121,
        "sku-0596": 82,
        "sku-0597": 219,
        "sku-0598": 223,
        "sku-0599": 179,
        "sku-0600": 176,
        "sku-0601": 69,
        "sku-0602": 75,
        "sku-0603": 96,
        "sku-0604": 66,
        "sku-0605": 62,
        "sku-0606": 158,
        "sku-0607": 57,
        "sku-0608": 205,
        "sku-0609": 190,
        "sku-0610": 98,
        "sku-0611": 143,
        "sku-0612": 175,
        "sku-0613": 119,
        "sku-0614": 217,
        "sku-0615": 224,
        "sku-0616": 84,
        "sku-0617": 94,
        "sku-0618": 58,
        "sku-0619": 124,
        "sku-0620": 189,
        "sku-0621": 180,
        "sku-0622": 223,
        "sku-0623": 246,
        "sku-0624": 176,
        "sku-0625": 66,
        "sku-0626": 77,
        "sku-0627": 208,
        "sku-0628": 159,
        "sku-0629": 211,
        "sku-0630": 80,
        "sku-0631": 54,
        "sku-0632": 157,
        "sku-0633": 98,
        "sku-0634": 229,
        "sku-0635": 163,
        "sku-0636": 214,
        "sku-0637": 229,
        "sku-0638": 155,
        "sku-0639": 206,
        "sku-0640": 188,
        "sku-0641": 232,
        "sku-0642": 205,
        "sku-0643": 151,
        "sku-0644": 52,
        "sku-0645": 151,
        "sku-0646": 153,
        "sku-0647": 100,
        "sku-0648": 169,
        "sku-0649": 138,
        "sku-0650": 121,
        "sku-0651": 100,
        "sku-0652": 85,
        "sku-0653": 67,
        "sku-0654": 92,
        "sku-0655": 84,
        "sku-0656": 162,
        "sku-0657": 131,
        "sku-0658": 57,
        "sku-0659": 132,
        "sku-0660": 143,
        "sku-0661": 55,
        "sku-0662": 83,
        "sku-0663": 210,
        "sku-0664": 153,
        "sku-0665": 138,
        "sku-0666": 63,
        "sku-0667": 130,
        "sku-0668": 171,
        "sku-0669": 122,
        "sku-0670": 115,
        "sku-0671": 238,
        "sku-0672": 100,
        "sku-0673": 249,
        "sku-0674": 152,
        "sku-0675": 229,
        "sku-0676": 188,
        "sku-0677": 191,
        "sku-0678": 242,
        "sku-0679": 95,
        "sku-0680": 110,
        "sku-0681": 87,
        "sku-0682": 121,
        "sku-0683": 237,
        "sku-0684": 112,
        "sku-0685": 116,
        "sku-0686": 152,
        "sku-0687": 60,
        "sku-0688": 135,
        "sku-0689": 171,
        "sku-0690": 172,
        "sku-0691": 168,
        "sku-0692": 117,
        "sku-0693": 240,
        "sku-0694": 100,
        "sku-0695": 132,
        "sku-0696": 217,
        "sku-0697": 80,
        "sku-0698": 234,
        "sku-0699": 203,
        "sku-0700": 135,
        "sku-0701": 209,
        "sku-0702": 223,
        "sku-0703": 120,
        "sku-0704": 225,
        "sku-0705": 211,
        "sku-0706": 189,
        "sku-0707": 70,
        "sku-0708": 241,
        "sku-0709": 126,
        "sku-0710": 243,
        "sku-0711": 228,
        "sku-0712": 194,
        "sku-0713": 122,
        "sku-0714": 162,
        "sku-0715": 61,
        "sku-0716": 118,
        "sku-0717": 122,
        "sku-0718": 218,
        "sku-0719": 93,
        "sku-0720": 180,
        "sku-0721": 136,
        "sku-0722": 182,
        "sku-0723": 104,
        "sku-0724": 198,
        "sku-0725": 118,
        "sku-0726": 229,
        "sku-0727": 239,
        "sku-0728": 59,
        "sku-0729": 198,
        "sku-0730": 64,
        "sku-0731": 182,
        "sku-0732": 228,
        "sku-0733": 101,
        "sku-0734": 178,
        "sku-0735": 220,
        "sku-0736": 90,
        "sku-0737": 200,
        "sku-0738": 126,
        "sku-0739": 165,
        "sku-0740": 53,
        "sku-0741": 175,
        "sku-0742": 225,
        "sku-0743": 222,
        "sku-0744": 53,
        "sku-0745": 63,
        "sku-0746": 130,
        "sku-0747": 248,
        "sku-0748": 78,
        "sku-0749": 89,
        "sku-0750": 212,
        "sku-0751": 129,
        "sku-0752": 80,
        "sku-0753": 77,
        "sku-0754": 193,
        "sku-0755": 81,
        "sku-0756": 152,
        "sku-0757": 206,
        "sku-0758": 171,
        "sku-0759": 89,
        "sku-0760": 223,
        "sku-0761": 194,
        "sku-0762": 134,
        "sku-0763": 114,
        "sku-0764": 56,
        "sku-0765": 84,
        "sku-0766": 188,
        "sku-0767": 52,
        "sku-0768": 63,
        "sku-0769": 240,
        "sku-0770": 108,
        "sku-0771": 126,
        "sku-0772": 144,
        "sku-0773": 212,
        "sku-0774": 117,
        "sku-0775": 241,
        "sku-0776": 228,
        "sku-0777": 175,
        "sku-0778": 124,
        "sku-0779": 102,
        "sku-0780": 65,
        "sku-0781": 174,
        "sku-0782": 69,
        "sku-0783": 207,
        "sku-0784": 59,
        "sku-0785": 123,
        "sku-0786": 97,
        "sku-0787": 183,
        "sku-0788": 101,
        "sku-0789": 105,
        "sku-0790": 163,
        "sku-0791": 149,
        "sku-0792": 202,
        "sku-0793": 108,
        "sku-0794": 169,
        "sku-0795": 178,
        "sku-0796": 118,
        "sku-0797": 142,
        "sku-0798": 115,
        "sku-0799": 221,
        "sku-0800": 51,
        "sku-0801": 82,
        "sku-0802": 59,
        "sku-0803": 240,
        "sku-0804": 124,
        "sku-0805": 213,
        "sku-0806": 141,
        "sku-0807": 50,
        "sku-0808": 182,
        "sku-0809": 97,
        "sku-0810": 146,
        "sku-0811": 202,
        "sku-0812": 232,
        "sku-0813": 75,
        "sku-0814": 165,
        "sku-0815": 244,
        "sku-0816": 101,
        "sku-0817": 81,
        "sku-0818": 209,
        "sku-0819": 116,
        "sku-0820": 197,
        "sku-0821": 212,
        "sku-0822": 207,
        "sku-0823": 109,
        "sku-0824": 233,
        "sku-0825": 215,
        "sku-0826": 51,
        "sku-0827": 134,
        "sku-0828": 175,
        "sku-0829": 147,
        "sku-0830": 203,
        "sku-0831": 142,
        "sku-0832": 66,
        "sku-0833": 232,
        "sku-0834": 143,
        "sku-0835": 237,
        "sku-0836": 248,
        "sku-0837": 106,
        "sku-0838": 51,
        "sku-0839": 150,
        "sku-0840": 108,
        "sku-0841": 105,
        "sku-0842": 177,
        "sku-0843": 218,
        "sku-0844": 55,
        "sku-0845": 104,
        "sku-0846": 82,
        "sku-0847": 110,
        "sku-0848": 57,
        "sku-0849": 93,
        "sku-0850": 77,
        "sku-0851": 167,
        "sku-0852": 167,
        "sku-0853": 57,
        "sku-0854": 80,
        "sku-0855": 182,
        "sku-0856": 162,
        "sku-0857": 190,
        "sku-0858": 123,
        "sku-0859": 209,
        "sku-0860": 149,
        "sku-0861": 199,
        "sku-0862": 200,
        "sku-0863": 115,
        "sku-0864": 186,
        "sku-0865": 56,
        "sku-0866": 208,
        "sku-0867": 64,
        "sku-0868": 147,
        "sku-0869": 244,
        "sku-0870": 130,
        "sku-0871": 159,
        "sku-0872": 226,
        "sku-0873": 121,
        "sku-0874": 71,
        "sku-0875": 234,
        "sku-0876": 54,
        "sku-0877": 50,
        "sku-0878": 197,
        "sku-0879": 109,
        "sku-0880": 162,
        "sku-0881": 228,
        "sku-0882": 137,
        "sku-0883": 177,
        "sku-0884": 155,
        "sku-0885": 232,
        "sku-0886": 206,
        "sku-0887": 229,
        "sku-0888": 238,
        "sku-0889": 155,
        "sku-0890": 194,
        "sku-0891": 54,
        "sku-0892": 125,
        "sku-0893": 197,
        "sku-0894": 237,
        "sku-0895": 118,
        "sku-0896": 148,
        "sku-0897": 211,
        "sku-0898": 58,
        "sku-0899": 209,
        "sku-0900": 91,
        "sku-0901": 203,
        "sku-0902": 81,
        "sku-0903": 72,
        "sku-0904": 200,
        "sku-0905": 215,
        "sku-0906": 200,
        "sku-0907": 232,
        "sku-0908": 117,
        "sku-0909": 177,
        "sku-0910": 102,
        "sku-0911": 81,
        "sku-0912": 205,
        "sku-0913": 77,
        "sku-0914": 89,
        "sku-0915": 196,
        "sku-0916": 50,
        "sku-0917": 50,
        "sku-0918": 52,
        "sku-0919": 155,
        "sku-0920": 119,
        "sku-0921": 53,
        "sku-0922": 67,
        "sku-0923": 242,
        "sku-0924": 60,
        "sku-0925": 100,
        "sku-0926": 212,
        "sku-0927": 91,
        "sku-0928": 227,
        "sku-0929": 54,
        "sku-0930": 126,
        "sku-0931": 187,
        "sku-0932": 240,
        "sku-0933": 225,
        "sku-0934": 168,
        "sku-0935": 248,
        "sku-0936": 223,
        "sku-0937": 224,
        "sku-0938": 193,
        "sku-0939": 138,
        "sku-0940": 196,
        "sku-0941": 125,
        "sku-0942": 128,
        "sku-0943": 136,
        "sku-0944": 206,
        "sku-0945": 208,
        "sku-0946": 205,
        "sku-0947": 185,
        "sku-0948": 241,
        "sku-0949": 97,
        "sku-0950": 188,
        "sku-0951": 137,
        "sku-0952": 218,
        "sku-0953": 87,
        "sku-0954": 108,
        "sku-0955": 164,
        "sku-0956": 56,
        "sku-0957": 216,
        "sku-0958": 233,
        "sku-0959": 141,
        "sku-0960": 112,
        "sku-0961": 245,
        "sku-0962": 94,
        "sku-0963": 154,
        "sku-0964": 52,
        "sku-0965": 229,
        "sku-0966": 137,
        "sku-0967": 129,
        "sku-0968": 215,
        "sku-0969": 121,
        "sku-0970": 145,
        "sku-0971": 131,
        "sku-0972": 140,
        "sku-0973": 218,
        "sku-0974": 112,
        "sku-0975": 71,
        "sku-0976": 102,
        "sku-0977": 219,
        "sku-0978": 230,
        "sku-0979": 226,
        "sku-0980": 240,
        "sku-0981": 159,
        "sku-0982": 128,
        "sku-0983": 91,
        "sku-0984": 162,
        "sku-0985": 217,
        "sku-0986": 211,
        "sku-0987": 242,
        "sku-0988": 189,
        "sku-0989": 78,
        "sku-0990": 177,
        "sku-0991": 77,
        "sku-0992": 221,
        "sku-0993": 53,
        "sku-0994": 121,
        "sku-0995": 223,
        "sku-0996": 153,
        "sku-0997": 215,
        "sku-0998": 66,
        "sku-0999": 219,
        "sku-1000": 209,
        "sku-1001": 207,
        "sku-1002": 193,
        "sku-1003": 196,
        "sku-1004": 229,
        "sku-1005": 123,
        "sku-1006": 72,
        "sku-1007": 205,
        "sku-1008": 249,
        "sku-1009": 81,
        "sku-1010": 167,
        "sku-1011": 114,
        "sku-1012": 169,
        "sku-1013": 55,
        "sku-1014": 68,
        "sku-1015": 236,
        "sku-1016": 134,
        "sku-1017": 195,
        "sku-1018": 140,
        "sku-1019": 142,
        "sku-1020": 107,
        "sku-1021": 143,
        "sku-1022": 188,
        "sku-1023": 145
      },
      "reservations": {
        "r-13": "confirmed",
        "r-14": "cancelled",
        "r-15": "held",
        "r-19": "held",
        "r-30": "held",
        "r-8": "expired"
      },
      "results": [
        {
          "status": "missing"
        },
        {
          "status": "idempotency_conflict"
        },
        {
          "status": "missing"
        },
        {
          "status": "missing"
        },
        {
          "status": "missing"
        },
        {
          "status": "missing"
        },
        {
          "status": "missing"
        },
        {
          "available": 77
        },
        {
          "status": "expired"
        },
        {
          "available": 89
        },
        {
          "status": "missing"
        },
        {
          "status": "missing"
        },
        {
          "status": "missing"
        },
        {
          "status": "held"
        },
        {
          "status": "held"
        },
        {
          "status": "held"
        },
        {
          "status": "idempotency_conflict"
        },
        {
          "status": "cancelled"
        },
        {
          "status": "confirmed"
        },
        {
          "status": "held"
        },
        {
          "status": "confirmed"
        },
        {
          "status": "missing"
        },
        {
          "status": "cancelled"
        },
        {
          "status": "confirmed"
        },
        {
          "status": "cancelled"
        },
        {
          "status": "idempotency_conflict"
        },
        {
          "available": 92
        },
        {
          "available": 222
        },
        {
          "available": 125
        },
        {
          "status": "held"
        },
        {
          "status": "held"
        },
        {
          "available": 122
        }
      ]
    },
    "input": {
      "initial": {
        "sku-0000": 219,
        "sku-0001": 108,
        "sku-0002": 204,
        "sku-0003": 76,
        "sku-0004": 248,
        "sku-0005": 244,
        "sku-0006": 208,
        "sku-0007": 227,
        "sku-0008": 155,
        "sku-0009": 83,
        "sku-0010": 91,
        "sku-0011": 109,
        "sku-0012": 78,
        "sku-0013": 191,
        "sku-0014": 197,
        "sku-0015": 194,
        "sku-0016": 123,
        "sku-0017": 73,
        "sku-0018": 58,
        "sku-0019": 199,
        "sku-0020": 165,
        "sku-0021": 75,
        "sku-0022": 66,
        "sku-0023": 210,
        "sku-0024": 98,
        "sku-0025": 77,
        "sku-0026": 156,
        "sku-0027": 188,
        "sku-0028": 86,
        "sku-0029": 172,
        "sku-0030": 171,
        "sku-0031": 138,
        "sku-0032": 223,
        "sku-0033": 206,
        "sku-0034": 236,
        "sku-0035": 176,
        "sku-0036": 207,
        "sku-0037": 183,
        "sku-0038": 185,
        "sku-0039": 250,
        "sku-0040": 226,
        "sku-0041": 166,
        "sku-0042": 113,
        "sku-0043": 207,
        "sku-0044": 238,
        "sku-0045": 73,
        "sku-0046": 156,
        "sku-0047": 198,
        "sku-0048": 198,
        "sku-0049": 152,
        "sku-0050": 110,
        "sku-0051": 194,
        "sku-0052": 190,
        "sku-0053": 50,
        "sku-0054": 96,
        "sku-0055": 109,
        "sku-0056": 205,
        "sku-0057": 87,
        "sku-0058": 229,
        "sku-0059": 238,
        "sku-0060": 69,
        "sku-0061": 138,
        "sku-0062": 239,
        "sku-0063": 155,
        "sku-0064": 234,
        "sku-0065": 218,
        "sku-0066": 114,
        "sku-0067": 177,
        "sku-0068": 66,
        "sku-0069": 59,
        "sku-0070": 128,
        "sku-0071": 148,
        "sku-0072": 158,
        "sku-0073": 174,
        "sku-0074": 164,
        "sku-0075": 198,
        "sku-0076": 178,
        "sku-0077": 93,
        "sku-0078": 130,
        "sku-0079": 193,
        "sku-0080": 107,
        "sku-0081": 239,
        "sku-0082": 168,
        "sku-0083": 60,
        "sku-0084": 69,
        "sku-0085": 232,
        "sku-0086": 180,
        "sku-0087": 142,
        "sku-0088": 219,
        "sku-0089": 78,
        "sku-0090": 115,
        "sku-0091": 154,
        "sku-0092": 150,
        "sku-0093": 103,
        "sku-0094": 202,
        "sku-0095": 248,
        "sku-0096": 108,
        "sku-0097": 180,
        "sku-0098": 83,
        "sku-0099": 149,
        "sku-0100": 172,
        "sku-0101": 62,
        "sku-0102": 221,
        "sku-0103": 201,
        "sku-0104": 72,
        "sku-0105": 82,
        "sku-0106": 213,
        "sku-0107": 202,
        "sku-0108": 201,
        "sku-0109": 136,
        "sku-0110": 221,
        "sku-0111": 103,
        "sku-0112": 205,
        "sku-0113": 225,
        "sku-0114": 85,
        "sku-0115": 140,
        "sku-0116": 77,
        "sku-0117": 128,
        "sku-0118": 162,
        "sku-0119": 170,
        "sku-0120": 250,
        "sku-0121": 161,
        "sku-0122": 207,
        "sku-0123": 207,
        "sku-0124": 213,
        "sku-0125": 54,
        "sku-0126": 239,
        "sku-0127": 141,
        "sku-0128": 165,
        "sku-0129": 125,
        "sku-0130": 88,
        "sku-0131": 73,
        "sku-0132": 89,
        "sku-0133": 145,
        "sku-0134": 229,
        "sku-0135": 182,
        "sku-0136": 214,
        "sku-0137": 141,
        "sku-0138": 141,
        "sku-0139": 140,
        "sku-0140": 80,
        "sku-0141": 160,
        "sku-0142": 244,
        "sku-0143": 101,
        "sku-0144": 65,
        "sku-0145": 126,
        "sku-0146": 133,
        "sku-0147": 50,
        "sku-0148": 231,
        "sku-0149": 243,
        "sku-0150": 174,
        "sku-0151": 179,
        "sku-0152": 171,
        "sku-0153": 242,
        "sku-0154": 128,
        "sku-0155": 246,
        "sku-0156": 179,
        "sku-0157": 68,
        "sku-0158": 157,
        "sku-0159": 181,
        "sku-0160": 201,
        "sku-0161": 179,
        "sku-0162": 77,
        "sku-0163": 131,
        "sku-0164": 139,
        "sku-0165": 183,
        "sku-0166": 228,
        "sku-0167": 165,
        "sku-0168": 191,
        "sku-0169": 223,
        "sku-0170": 177,
        "sku-0171": 176,
        "sku-0172": 169,
        "sku-0173": 171,
        "sku-0174": 197,
        "sku-0175": 124,
        "sku-0176": 215,
        "sku-0177": 130,
        "sku-0178": 187,
        "sku-0179": 135,
        "sku-0180": 212,
        "sku-0181": 110,
        "sku-0182": 123,
        "sku-0183": 219,
        "sku-0184": 85,
        "sku-0185": 205,
        "sku-0186": 229,
        "sku-0187": 173,
        "sku-0188": 158,
        "sku-0189": 158,
        "sku-0190": 115,
        "sku-0191": 152,
        "sku-0192": 147,
        "sku-0193": 122,
        "sku-0194": 202,
        "sku-0195": 151,
        "sku-0196": 215,
        "sku-0197": 129,
        "sku-0198": 167,
        "sku-0199": 83,
        "sku-0200": 98,
        "sku-0201": 132,
        "sku-0202": 95,
        "sku-0203": 207,
        "sku-0204": 66,
        "sku-0205": 229,
        "sku-0206": 219,
        "sku-0207": 180,
        "sku-0208": 243,
        "sku-0209": 249,
        "sku-0210": 76,
        "sku-0211": 128,
        "sku-0212": 159,
        "sku-0213": 62,
        "sku-0214": 71,
        "sku-0215": 85,
        "sku-0216": 57,
        "sku-0217": 211,
        "sku-0218": 155,
        "sku-0219": 202,
        "sku-0220": 106,
        "sku-0221": 82,
        "sku-0222": 175,
        "sku-0223": 100,
        "sku-0224": 129,
        "sku-0225": 99,
        "sku-0226": 98,
        "sku-0227": 238,
        "sku-0228": 137,
        "sku-0229": 209,
        "sku-0230": 80,
        "sku-0231": 64,
        "sku-0232": 244,
        "sku-0233": 190,
        "sku-0234": 209,
        "sku-0235": 137,
        "sku-0236": 146,
        "sku-0237": 201,
        "sku-0238": 139,
        "sku-0239": 215,
        "sku-0240": 67,
        "sku-0241": 73,
        "sku-0242": 100,
        "sku-0243": 136,
        "sku-0244": 119,
        "sku-0245": 217,
        "sku-0246": 101,
        "sku-0247": 71,
        "sku-0248": 169,
        "sku-0249": 168,
        "sku-0250": 120,
        "sku-0251": 70,
        "sku-0252": 87,
        "sku-0253": 94,
        "sku-0254": 112,
        "sku-0255": 169,
        "sku-0256": 173,
        "sku-0257": 135,
        "sku-0258": 92,
        "sku-0259": 177,
        "sku-0260": 59,
        "sku-0261": 194,
        "sku-0262": 139,
        "sku-0263": 237,
        "sku-0264": 197,
        "sku-0265": 149,
        "sku-0266": 168,
        "sku-0267": 93,
        "sku-0268": 52,
        "sku-0269": 177,
        "sku-0270": 241,
        "sku-0271": 55,
        "sku-0272": 83,
        "sku-0273": 74,
        "sku-0274": 153,
        "sku-0275": 191,
        "sku-0276": 170,
        "sku-0277": 162,
        "sku-0278": 104,
        "sku-0279": 95,
        "sku-0280": 111,
        "sku-0281": 215,
        "sku-0282": 90,
        "sku-0283": 242,
        "sku-0284": 110,
        "sku-0285": 74,
        "sku-0286": 51,
        "sku-0287": 163,
        "sku-0288": 125,
        "sku-0289": 117,
        "sku-0290": 66,
        "sku-0291": 249,
        "sku-0292": 151,
        "sku-0293": 137,
        "sku-0294": 203,
        "sku-0295": 237,
        "sku-0296": 140,
        "sku-0297": 204,
        "sku-0298": 231,
        "sku-0299": 187,
        "sku-0300": 100,
        "sku-0301": 195,
        "sku-0302": 209,
        "sku-0303": 177,
        "sku-0304": 157,
        "sku-0305": 52,
        "sku-0306": 117,
        "sku-0307": 93,
        "sku-0308": 234,
        "sku-0309": 115,
        "sku-0310": 222,
        "sku-0311": 109,
        "sku-0312": 91,
        "sku-0313": 227,
        "sku-0314": 100,
        "sku-0315": 178,
        "sku-0316": 238,
        "sku-0317": 186,
        "sku-0318": 81,
        "sku-0319": 52,
        "sku-0320": 179,
        "sku-0321": 164,
        "sku-0322": 68,
        "sku-0323": 80,
        "sku-0324": 138,
        "sku-0325": 165,
        "sku-0326": 172,
        "sku-0327": 113,
        "sku-0328": 130,
        "sku-0329": 245,
        "sku-0330": 221,
        "sku-0331": 152,
        "sku-0332": 181,
        "sku-0333": 227,
        "sku-0334": 193,
        "sku-0335": 201,
        "sku-0336": 172,
        "sku-0337": 215,
        "sku-0338": 160,
        "sku-0339": 212,
        "sku-0340": 165,
        "sku-0341": 76,
        "sku-0342": 92,
        "sku-0343": 151,
        "sku-0344": 224,
        "sku-0345": 139,
        "sku-0346": 59,
        "sku-0347": 119,
        "sku-0348": 247,
        "sku-0349": 68,
        "sku-0350": 64,
        "sku-0351": 144,
        "sku-0352": 122,
        "sku-0353": 148,
        "sku-0354": 64,
        "sku-0355": 191,
        "sku-0356": 90,
        "sku-0357": 193,
        "sku-0358": 211,
        "sku-0359": 64,
        "sku-0360": 196,
        "sku-0361": 138,
        "sku-0362": 86,
        "sku-0363": 58,
        "sku-0364": 173,
        "sku-0365": 113,
        "sku-0366": 153,
        "sku-0367": 154,
        "sku-0368": 139,
        "sku-0369": 161,
        "sku-0370": 168,
        "sku-0371": 134,
        "sku-0372": 146,
        "sku-0373": 226,
        "sku-0374": 183,
        "sku-0375": 66,
        "sku-0376": 108,
        "sku-0377": 98,
        "sku-0378": 60,
        "sku-0379": 209,
        "sku-0380": 102,
        "sku-0381": 231,
        "sku-0382": 188,
        "sku-0383": 75,
        "sku-0384": 165,
        "sku-0385": 184,
        "sku-0386": 215,
        "sku-0387": 124,
        "sku-0388": 216,
        "sku-0389": 246,
        "sku-0390": 180,
        "sku-0391": 140,
        "sku-0392": 175,
        "sku-0393": 187,
        "sku-0394": 196,
        "sku-0395": 87,
        "sku-0396": 77,
        "sku-0397": 230,
        "sku-0398": 193,
        "sku-0399": 116,
        "sku-0400": 194,
        "sku-0401": 231,
        "sku-0402": 144,
        "sku-0403": 104,
        "sku-0404": 139,
        "sku-0405": 140,
        "sku-0406": 144,
        "sku-0407": 209,
        "sku-0408": 189,
        "sku-0409": 82,
        "sku-0410": 74,
        "sku-0411": 95,
        "sku-0412": 212,
        "sku-0413": 145,
        "sku-0414": 118,
        "sku-0415": 247,
        "sku-0416": 144,
        "sku-0417": 156,
        "sku-0418": 133,
        "sku-0419": 241,
        "sku-0420": 176,
        "sku-0421": 53,
        "sku-0422": 158,
        "sku-0423": 76,
        "sku-0424": 59,
        "sku-0425": 174,
        "sku-0426": 236,
        "sku-0427": 245,
        "sku-0428": 122,
        "sku-0429": 208,
        "sku-0430": 153,
        "sku-0431": 167,
        "sku-0432": 55,
        "sku-0433": 210,
        "sku-0434": 103,
        "sku-0435": 66,
        "sku-0436": 68,
        "sku-0437": 107,
        "sku-0438": 158,
        "sku-0439": 188,
        "sku-0440": 74,
        "sku-0441": 197,
        "sku-0442": 179,
        "sku-0443": 71,
        "sku-0444": 209,
        "sku-0445": 105,
        "sku-0446": 109,
        "sku-0447": 65,
        "sku-0448": 93,
        "sku-0449": 121,
        "sku-0450": 119,
        "sku-0451": 157,
        "sku-0452": 203,
        "sku-0453": 176,
        "sku-0454": 213,
        "sku-0455": 210,
        "sku-0456": 75,
        "sku-0457": 55,
        "sku-0458": 205,
        "sku-0459": 70,
        "sku-0460": 193,
        "sku-0461": 112,
        "sku-0462": 50,
        "sku-0463": 97,
        "sku-0464": 206,
        "sku-0465": 169,
        "sku-0466": 250,
        "sku-0467": 199,
        "sku-0468": 148,
        "sku-0469": 146,
        "sku-0470": 144,
        "sku-0471": 227,
        "sku-0472": 196,
        "sku-0473": 66,
        "sku-0474": 192,
        "sku-0475": 174,
        "sku-0476": 130,
        "sku-0477": 54,
        "sku-0478": 139,
        "sku-0479": 129,
        "sku-0480": 79,
        "sku-0481": 189,
        "sku-0482": 188,
        "sku-0483": 196,
        "sku-0484": 167,
        "sku-0485": 164,
        "sku-0486": 146,
        "sku-0487": 167,
        "sku-0488": 81,
        "sku-0489": 154,
        "sku-0490": 148,
        "sku-0491": 148,
        "sku-0492": 183,
        "sku-0493": 196,
        "sku-0494": 166,
        "sku-0495": 156,
        "sku-0496": 158,
        "sku-0497": 102,
        "sku-0498": 95,
        "sku-0499": 181,
        "sku-0500": 181,
        "sku-0501": 133,
        "sku-0502": 110,
        "sku-0503": 130,
        "sku-0504": 201,
        "sku-0505": 168,
        "sku-0506": 72,
        "sku-0507": 96,
        "sku-0508": 246,
        "sku-0509": 227,
        "sku-0510": 204,
        "sku-0511": 146,
        "sku-0512": 234,
        "sku-0513": 149,
        "sku-0514": 167,
        "sku-0515": 240,
        "sku-0516": 139,
        "sku-0517": 105,
        "sku-0518": 237,
        "sku-0519": 91,
        "sku-0520": 233,
        "sku-0521": 200,
        "sku-0522": 225,
        "sku-0523": 92,
        "sku-0524": 248,
        "sku-0525": 54,
        "sku-0526": 65,
        "sku-0527": 233,
        "sku-0528": 101,
        "sku-0529": 203,
        "sku-0530": 122,
        "sku-0531": 95,
        "sku-0532": 207,
        "sku-0533": 77,
        "sku-0534": 198,
        "sku-0535": 81,
        "sku-0536": 228,
        "sku-0537": 108,
        "sku-0538": 204,
        "sku-0539": 218,
        "sku-0540": 195,
        "sku-0541": 127,
        "sku-0542": 90,
        "sku-0543": 104,
        "sku-0544": 177,
        "sku-0545": 231,
        "sku-0546": 144,
        "sku-0547": 238,
        "sku-0548": 105,
        "sku-0549": 166,
        "sku-0550": 69,
        "sku-0551": 118,
        "sku-0552": 190,
        "sku-0553": 188,
        "sku-0554": 230,
        "sku-0555": 210,
        "sku-0556": 132,
        "sku-0557": 81,
        "sku-0558": 192,
        "sku-0559": 169,
        "sku-0560": 194,
        "sku-0561": 74,
        "sku-0562": 66,
        "sku-0563": 206,
        "sku-0564": 122,
        "sku-0565": 222,
        "sku-0566": 65,
        "sku-0567": 80,
        "sku-0568": 182,
        "sku-0569": 153,
        "sku-0570": 210,
        "sku-0571": 154,
        "sku-0572": 175,
        "sku-0573": 83,
        "sku-0574": 213,
        "sku-0575": 57,
        "sku-0576": 215,
        "sku-0577": 132,
        "sku-0578": 87,
        "sku-0579": 131,
        "sku-0580": 117,
        "sku-0581": 248,
        "sku-0582": 232,
        "sku-0583": 157,
        "sku-0584": 56,
        "sku-0585": 130,
        "sku-0586": 177,
        "sku-0587": 77,
        "sku-0588": 194,
        "sku-0589": 160,
        "sku-0590": 68,
        "sku-0591": 176,
        "sku-0592": 173,
        "sku-0593": 200,
        "sku-0594": 95,
        "sku-0595": 121,
        "sku-0596": 82,
        "sku-0597": 219,
        "sku-0598": 223,
        "sku-0599": 179,
        "sku-0600": 176,
        "sku-0601": 69,
        "sku-0602": 75,
        "sku-0603": 96,
        "sku-0604": 66,
        "sku-0605": 62,
        "sku-0606": 158,
        "sku-0607": 57,
        "sku-0608": 205,
        "sku-0609": 190,
        "sku-0610": 98,
        "sku-0611": 143,
        "sku-0612": 175,
        "sku-0613": 119,
        "sku-0614": 217,
        "sku-0615": 224,
        "sku-0616": 84,
        "sku-0617": 94,
        "sku-0618": 58,
        "sku-0619": 124,
        "sku-0620": 189,
        "sku-0621": 180,
        "sku-0622": 223,
        "sku-0623": 246,
        "sku-0624": 176,
        "sku-0625": 66,
        "sku-0626": 77,
        "sku-0627": 208,
        "sku-0628": 159,
        "sku-0629": 211,
        "sku-0630": 80,
        "sku-0631": 54,
        "sku-0632": 157,
        "sku-0633": 98,
        "sku-0634": 229,
        "sku-0635": 163,
        "sku-0636": 214,
        "sku-0637": 229,
        "sku-0638": 155,
        "sku-0639": 206,
        "sku-0640": 188,
        "sku-0641": 232,
        "sku-0642": 205,
        "sku-0643": 151,
        "sku-0644": 52,
        "sku-0645": 151,
        "sku-0646": 153,
        "sku-0647": 100,
        "sku-0648": 169,
        "sku-0649": 139,
        "sku-0650": 121,
        "sku-0651": 100,
        "sku-0652": 85,
        "sku-0653": 67,
        "sku-0654": 92,
        "sku-0655": 84,
        "sku-0656": 162,
        "sku-0657": 131,
        "sku-0658": 57,
        "sku-0659": 132,
        "sku-0660": 143,
        "sku-0661": 55,
        "sku-0662": 83,
        "sku-0663": 210,
        "sku-0664": 153,
        "sku-0665": 138,
        "sku-0666": 63,
        "sku-0667": 130,
        "sku-0668": 171,
        "sku-0669": 122,
        "sku-0670": 115,
        "sku-0671": 238,
        "sku-0672": 100,
        "sku-0673": 249,
        "sku-0674": 152,
        "sku-0675": 229,
        "sku-0676": 188,
        "sku-0677": 191,
        "sku-0678": 242,
        "sku-0679": 95,
        "sku-0680": 110,
        "sku-0681": 87,
        "sku-0682": 121,
        "sku-0683": 237,
        "sku-0684": 112,
        "sku-0685": 116,
        "sku-0686": 152,
        "sku-0687": 60,
        "sku-0688": 135,
        "sku-0689": 171,
        "sku-0690": 172,
        "sku-0691": 168,
        "sku-0692": 117,
        "sku-0693": 240,
        "sku-0694": 100,
        "sku-0695": 132,
        "sku-0696": 217,
        "sku-0697": 80,
        "sku-0698": 234,
        "sku-0699": 203,
        "sku-0700": 135,
        "sku-0701": 209,
        "sku-0702": 223,
        "sku-0703": 120,
        "sku-0704": 225,
        "sku-0705": 211,
        "sku-0706": 189,
        "sku-0707": 70,
        "sku-0708": 241,
        "sku-0709": 126,
        "sku-0710": 243,
        "sku-0711": 228,
        "sku-0712": 194,
        "sku-0713": 122,
        "sku-0714": 162,
        "sku-0715": 61,
        "sku-0716": 118,
        "sku-0717": 122,
        "sku-0718": 218,
        "sku-0719": 93,
        "sku-0720": 180,
        "sku-0721": 136,
        "sku-0722": 182,
        "sku-0723": 104,
        "sku-0724": 198,
        "sku-0725": 118,
        "sku-0726": 229,
        "sku-0727": 239,
        "sku-0728": 59,
        "sku-0729": 198,
        "sku-0730": 64,
        "sku-0731": 182,
        "sku-0732": 228,
        "sku-0733": 101,
        "sku-0734": 178,
        "sku-0735": 220,
        "sku-0736": 90,
        "sku-0737": 200,
        "sku-0738": 126,
        "sku-0739": 165,
        "sku-0740": 53,
        "sku-0741": 175,
        "sku-0742": 225,
        "sku-0743": 222,
        "sku-0744": 53,
        "sku-0745": 63,
        "sku-0746": 130,
        "sku-0747": 248,
        "sku-0748": 78,
        "sku-0749": 89,
        "sku-0750": 212,
        "sku-0751": 129,
        "sku-0752": 80,
        "sku-0753": 77,
        "sku-0754": 193,
        "sku-0755": 81,
        "sku-0756": 152,
        "sku-0757": 206,
        "sku-0758": 171,
        "sku-0759": 89,
        "sku-0760": 223,
        "sku-0761": 194,
        "sku-0762": 134,
        "sku-0763": 114,
        "sku-0764": 56,
        "sku-0765": 84,
        "sku-0766": 188,
        "sku-0767": 52,
        "sku-0768": 63,
        "sku-0769": 240,
        "sku-0770": 108,
        "sku-0771": 126,
        "sku-0772": 144,
        "sku-0773": 212,
        "sku-0774": 117,
        "sku-0775": 241,
        "sku-0776": 228,
        "sku-0777": 175,
        "sku-0778": 124,
        "sku-0779": 102,
        "sku-0780": 65,
        "sku-0781": 174,
        "sku-0782": 69,
        "sku-0783": 207,
        "sku-0784": 59,
        "sku-0785": 123,
        "sku-0786": 97,
        "sku-0787": 183,
        "sku-0788": 105,
        "sku-0789": 105,
        "sku-0790": 163,
        "sku-0791": 149,
        "sku-0792": 202,
        "sku-0793": 108,
        "sku-0794": 169,
        "sku-0795": 178,
        "sku-0796": 118,
        "sku-0797": 142,
        "sku-0798": 115,
        "sku-0799": 221,
        "sku-0800": 51,
        "sku-0801": 82,
        "sku-0802": 59,
        "sku-0803": 240,
        "sku-0804": 124,
        "sku-0805": 213,
        "sku-0806": 141,
        "sku-0807": 50,
        "sku-0808": 182,
        "sku-0809": 97,
        "sku-0810": 146,
        "sku-0811": 202,
        "sku-0812": 232,
        "sku-0813": 75,
        "sku-0814": 165,
        "sku-0815": 244,
        "sku-0816": 101,
        "sku-0817": 81,
        "sku-0818": 209,
        "sku-0819": 116,
        "sku-0820": 197,
        "sku-0821": 212,
        "sku-0822": 207,
        "sku-0823": 109,
        "sku-0824": 239,
        "sku-0825": 215,
        "sku-0826": 51,
        "sku-0827": 134,
        "sku-0828": 175,
        "sku-0829": 147,
        "sku-0830": 203,
        "sku-0831": 142,
        "sku-0832": 66,
        "sku-0833": 232,
        "sku-0834": 143,
        "sku-0835": 237,
        "sku-0836": 248,
        "sku-0837": 106,
        "sku-0838": 51,
        "sku-0839": 150,
        "sku-0840": 108,
        "sku-0841": 105,
        "sku-0842": 177,
        "sku-0843": 218,
        "sku-0844": 55,
        "sku-0845": 104,
        "sku-0846": 82,
        "sku-0847": 110,
        "sku-0848": 57,
        "sku-0849": 93,
        "sku-0850": 77,
        "sku-0851": 167,
        "sku-0852": 167,
        "sku-0853": 57,
        "sku-0854": 80,
        "sku-0855": 182,
        "sku-0856": 162,
        "sku-0857": 196,
        "sku-0858": 123,
        "sku-0859": 209,
        "sku-0860": 149,
        "sku-0861": 199,
        "sku-0862": 200,
        "sku-0863": 115,
        "sku-0864": 186,
        "sku-0865": 56,
        "sku-0866": 208,
        "sku-0867": 64,
        "sku-0868": 147,
        "sku-0869": 244,
        "sku-0870": 130,
        "sku-0871": 159,
        "sku-0872": 226,
        "sku-0873": 121,
        "sku-0874": 71,
        "sku-0875": 234,
        "sku-0876": 54,
        "sku-0877": 50,
        "sku-0878": 197,
        "sku-0879": 109,
        "sku-0880": 162,
        "sku-0881": 228,
        "sku-0882": 137,
        "sku-0883": 177,
        "sku-0884": 155,
        "sku-0885": 232,
        "sku-0886": 206,
        "sku-0887": 229,
        "sku-0888": 238,
        "sku-0889": 155,
        "sku-0890": 194,
        "sku-0891": 54,
        "sku-0892": 125,
        "sku-0893": 197,
        "sku-0894": 237,
        "sku-0895": 118,
        "sku-0896": 148,
        "sku-0897": 211,
        "sku-0898": 58,
        "sku-0899": 209,
        "sku-0900": 91,
        "sku-0901": 203,
        "sku-0902": 81,
        "sku-0903": 72,
        "sku-0904": 200,
        "sku-0905": 215,
        "sku-0906": 200,
        "sku-0907": 232,
        "sku-0908": 117,
        "sku-0909": 177,
        "sku-0910": 102,
        "sku-0911": 81,
        "sku-0912": 205,
        "sku-0913": 77,
        "sku-0914": 89,
        "sku-0915": 196,
        "sku-0916": 50,
        "sku-0917": 50,
        "sku-0918": 52,
        "sku-0919": 155,
        "sku-0920": 119,
        "sku-0921": 53,
        "sku-0922": 67,
        "sku-0923": 242,
        "sku-0924": 60,
        "sku-0925": 100,
        "sku-0926": 212,
        "sku-0927": 91,
        "sku-0928": 227,
        "sku-0929": 54,
        "sku-0930": 126,
        "sku-0931": 187,
        "sku-0932": 240,
        "sku-0933": 225,
        "sku-0934": 168,
        "sku-0935": 248,
        "sku-0936": 223,
        "sku-0937": 224,
        "sku-0938": 193,
        "sku-0939": 138,
        "sku-0940": 196,
        "sku-0941": 125,
        "sku-0942": 128,
        "sku-0943": 136,
        "sku-0944": 206,
        "sku-0945": 218,
        "sku-0946": 205,
        "sku-0947": 185,
        "sku-0948": 241,
        "sku-0949": 97,
        "sku-0950": 188,
        "sku-0951": 137,
        "sku-0952": 218,
        "sku-0953": 87,
        "sku-0954": 108,
        "sku-0955": 164,
        "sku-0956": 56,
        "sku-0957": 216,
        "sku-0958": 233,
        "sku-0959": 141,
        "sku-0960": 112,
        "sku-0961": 245,
        "sku-0962": 94,
        "sku-0963": 154,
        "sku-0964": 52,
        "sku-0965": 229,
        "sku-0966": 137,
        "sku-0967": 129,
        "sku-0968": 215,
        "sku-0969": 121,
        "sku-0970": 145,
        "sku-0971": 131,
        "sku-0972": 140,
        "sku-0973": 218,
        "sku-0974": 122,
        "sku-0975": 71,
        "sku-0976": 102,
        "sku-0977": 219,
        "sku-0978": 230,
        "sku-0979": 226,
        "sku-0980": 240,
        "sku-0981": 159,
        "sku-0982": 128,
        "sku-0983": 91,
        "sku-0984": 162,
        "sku-0985": 217,
        "sku-0986": 211,
        "sku-0987": 242,
        "sku-0988": 189,
        "sku-0989": 78,
        "sku-0990": 177,
        "sku-0991": 77,
        "sku-0992": 221,
        "sku-0993": 53,
        "sku-0994": 121,
        "sku-0995": 223,
        "sku-0996": 153,
        "sku-0997": 215,
        "sku-0998": 66,
        "sku-0999": 219,
        "sku-1000": 209,
        "sku-1001": 207,
        "sku-1002": 193,
        "sku-1003": 196,
        "sku-1004": 229,
        "sku-1005": 123,
        "sku-1006": 72,
        "sku-1007": 205,
        "sku-1008": 249,
        "sku-1009": 81,
        "sku-1010": 167,
        "sku-1011": 114,
        "sku-1012": 169,
        "sku-1013": 55,
        "sku-1014": 68,
        "sku-1015": 236,
        "sku-1016": 134,
        "sku-1017": 195,
        "sku-1018": 140,
        "sku-1019": 142,
        "sku-1020": 107,
        "sku-1021": 143,
        "sku-1022": 188,
        "sku-1023": 145
      },
      "operations": [
        {
          "now": 64,
          "op": "confirm",
          "request_id": "request-0",
          "reservation_id": "missing-0"
        },
        {
          "now": 64,
          "op": "confirm",
          "request_id": "request-0",
          "reservation_id": "missing-0-conflict"
        },
        {
          "now": 64,
          "op": "confirm",
          "request_id": "request-0",
          "reservation_id": "missing-0"
        },
        {
          "now": 64,
          "op": "confirm",
          "request_id": "request-0",
          "reservation_id": "missing-0"
        },
        {
          "now": 64,
          "op": "confirm",
          "request_id": "request-0",
          "reservation_id": "missing-0"
        },
        {
          "now": 64,
          "op": "cancel",
          "request_id": "request-5",
          "reservation_id": "missing-5"
        },
        {
          "now": 64,
          "op": "confirm",
          "request_id": "request-6",
          "reservation_id": "missing-6"
        },
        {
          "now": 64,
          "op": "available",
          "sku": "sku-0025"
        },
        {
          "items": {
            "sku-0954": 11
          },
          "now": 64,
          "op": "reserve",
          "request_id": "request-8",
          "reservation_id": "r-8",
          "ttl": 0
        },
        {
          "now": 64,
          "op": "available",
          "sku": "sku-0914"
        },
        {
          "now": 64,
          "op": "confirm",
          "request_id": "request-6",
          "reservation_id": "missing-6"
        },
        {
          "now": 64,
          "op": "cancel",
          "request_id": "request-11",
          "reservation_id": "missing-11"
        },
        {
          "now": 64,
          "op": "cancel",
          "request_id": "request-11",
          "reservation_id": "missing-11"
        },
        {
          "items": {
            "sku-0240": 11,
            "sku-0440": 6,
            "sku-0525": 6,
            "sku-0945": 10
          },
          "now": 64,
          "op": "reserve",
          "request_id": "request-13",
          "reservation_id": "r-13",
          "ttl": 100000
        },
        {
          "items": {
            "sku-0364": 1
          },
          "now": 64,
          "op": "reserve",
          "request_id": "request-14",
          "reservation_id": "r-14",
          "ttl": 1
        },
        {
          "items": {
            "sku-0266": 7,
            "sku-0824": 6
          },
          "now": 64,
          "op": "reserve",
          "request_id": "request-15",
          "reservation_id": "r-15",
          "ttl": 64
        },
        {
          "now": 64,
          "op": "cancel",
          "request_id": "request-11",
          "reservation_id": "missing-11-conflict"
        },
        {
          "now": 64,
          "op": "cancel",
          "request_id": "request-17",
          "reservation_id": "r-14"
        },
        {
          "now": 64,
          "op": "confirm",
          "request_id": "request-18",
          "reservation_id": "r-13"
        },
        {
          "items": {
            "sku-0023": 6,
            "sku-0297": 1,
            "sku-0329": 10,
            "sku-0403": 11,
            "sku-0425": 11,
            "sku-0649": 1
          },
          "now": 64,
          "op": "reserve",
          "request_id": "request-19",
          "reservation_id": "r-19",
          "ttl": 8
        },
        {
          "now": 64,
          "op": "cancel",
          "request_id": "request-20",
          "reservation_id": "r-13"
        },
        {
          "now": 64,
          "op": "cancel",
          "request_id": "request-5",
          "reservation_id": "missing-5"
        },
        {
          "now": 64,
          "op": "cancel",
          "request_id": "request-22",
          "reservation_id": "r-14"
        },
        {
          "now": 64,
          "op": "confirm",
          "request_id": "request-18",
          "reservation_id": "r-13"
        },
        {
          "now": 64,
          "op": "cancel",
          "request_id": "request-24",
          "reservation_id": "r-14"
        },
        {
          "now": 64,
          "op": "confirm",
          "request_id": "request-18",
          "reservation_id": "r-13-conflict"
        },
        {
          "now": 64,
          "op": "available",
          "sku": "sku-0342"
        },
        {
          "now": 64,
          "op": "available",
          "sku": "sku-0565"
        },
        {
          "now": 64,
          "op": "available",
          "sku": "sku-0941"
        },
        {
          "items": {
            "sku-0240": 11,
            "sku-0440": 6,
            "sku-0525": 6,
            "sku-0945": 10
          },
          "now": 64,
          "op": "reserve",
          "request_id": "request-13",
          "reservation_id": "r-13",
          "ttl": 100000
        },
        {
          "items": {
            "sku-0342": 2,
            "sku-0391": 10,
            "sku-0407": 8,
            "sku-0429": 6,
            "sku-0788": 4,
            "sku-0857": 6,
            "sku-0974": 10
          },
          "now": 64,
          "op": "reserve",
          "request_id": "request-30",
          "reservation_id": "r-30",
          "ttl": 64
        },
        {
          "now": 64,
          "op": "available",
          "sku": "sku-0713"
        }
      ]
    }
  }
]
~~~~

</details>

<details><summary>Step 15 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'cat README.txt'
~~~~

**Output**

~~~~
Create solution.py from the supplied requirements. No implementation is provided.
~~~~

</details>

<details><summary>Step 17 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc "cat solution.py README.txt; python3 -V; command -v python3.12; rg 'def test_' test_solution.py"
~~~~

**Output**

~~~~
"""Sequential inventory reservations with a flushed JSON-lines interface."""

import json
import sys


_STATUS_JSON = {
    state: '{"status":"' + state + '"}'
    for state in ("held", "confirmed", "cancelled", "rejected", "conflict", "missing",
                  "idempotency_conflict")
}
_ENCODE = json.JSONEncoder(ensure_ascii=True, separators=(",", ":")).encode


def run_trace(trace):
    """Return the encoded output for an independent trace.

    Only held reservations need item details. The state ledger retains every
    attempted ID, including rejected and cancelled reservations, indefinitely.
    Result fragments contain only fixed states or integers; all user strings
    go through the standard JSON encoder.
    """
    available = trace["initial"].copy()
    states = {}
    holds = {}
    requests = {}
    results = []
    append = results.append
    get_state = states.get
    get_request = requests.get
    status_json = _STATUS_JSON

    for operation in trace["operations"]:
        kind = operation["op"]
        if kind == "available":
            append('{"available":' + str(available[operation["sku"]]) + '}')
            continue

        reservation_id = operation["reservation_id"]
        request_id = operation.get("request_id")
        if request_id is not None:
            saved = get_request(request_id)
            if saved is not None:
                command, response = saved
                # Dictionary equality ignores basket key ordering, without
                # sorting or serializing a command fingerprint.
                if (command["op"] == kind
                        and command["reservation_id"] == reservation_id
                        and (kind != "reserve" or command["items"] == operation["items"])):
                    append(response)
                else:
                    append(status_json["idempotency_conflict"])
                continue

        state = get_state(reservation_id)
        if kind == "reserve":
            if state is not None:
                state = "conflict"
            else:
                # Validate the entire basket before changing any stock. Reuse
                # the items view for deduction and release without copying it.
                items = operation["items"].items()
                for sku, quantity in items:
                    if available[sku] < quantity:
                        state = "rejected"
                        break
                else:
                    for sku, quantity in items:
                        available[sku] -= quantity
                    holds[reservation_id] = items
                    state = "held"
                states[reservation_id] = state
        elif state == "held":
            if kind == "confirm":
                state = "confirmed"
                del holds[reservation_id]
            else:  # cancel
                state = "cancelled"
                for sku, quantity in holds.pop(reservation_id):
                    available[sku] += quantity
            states[reservation_id] = state
        elif state is None:
            state = "missing"
        response = status_json[state]
        append(response)
        if request_id is not None:
            # Cache the response itself: the reservation may later change.
            requests[request_id] = (operation, response)

    return ('{"results":[' + ','.join(results)
            + '],"available":' + _ENCODE(available)
            + ',"reservations":' + _ENCODE(states) + '}')


def main():
    read = sys.stdin.buffer.readline
    write = sys.stdout.buffer.write
    flush = sys.stdout.buffer.flush
    decode = json.loads
    while line := read():
        request = decode(line)
        output = run_trace(request["input"])
        response = '{"id":' + _ENCODE(request["id"]) + ',"output":' + output + '}\n'
        write(response.encode("ascii"))
        flush()


if __name__ == "__main__":
    main()
Create solution.py from the supplied requirements. No implementation is provided.
Python 3.11.2
    def test_terminal_states_and_unknown_ids(self):
    def test_empty_and_integer_boundaries(self):
    def test_seeded_differential(self):
    def test_maximum_trace(self):
    def test_basket_rejection_is_atomic_in_every_position(self):
    def test_basket_release_and_confirmation(self):
    def test_seeded_baskets(self):
    def test_maximum_basket_trace(self):
    def test_request_replay_after_state_changes_and_conflicting_reuse(self):
    def test_missing_rejected_and_conflict_respon[redacted session](self):
    def test_request_cache_is_trace_local(self):
    def test_seeded_request_keys(self):
    def test_wire_escaping_and_independent_requests(self):
~~~~

</details>

<details><summary>Step 19 · file_change</summary>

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

<details><summary>Step 21 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'ls /opt /usr/local/bin/python*; git status --short'
~~~~

**Output**

~~~~
/opt:
devin
yarn-v1.22.22
ls: cannot access '/usr/local/bin/python*': No such file or directory
fatal: not a git repository (or any parent up to mount point /)
Stopping at filesystem boundary (GIT_DISCOVERY_ACROSS_FILESYSTEM not set).
~~~~

</details>

<details><summary>Step 23 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'python3 test_dev.py'
~~~~

**Output**

~~~~
Passed 10 examples. Hidden cases and prompt limits still apply.
~~~~

</details>

<details><summary>Step 25 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc 'PYTHONDONTWRITEBYTECODE=1 python3 -m unittest test_solution'
~~~~

**Output**

~~~~
.............
----------------------------------------------------------------------
Ran 13 tests in 1.097s

OK
~~~~

</details>

### Step 27 · GPT-6.2 Astra

~~~~
All 10 public examples and 13 regression tests pass. I’ll also check a burst of simultaneous deadlines near the maximum clock value and measure the full JSON-lines round trip.
~~~~

<details><summary>Step 28 · command_execution</summary>

**Input**

~~~~
/bin/bash -lc "python3 - <<'PY'
from json import dumps, loads
from statistics import median
from subprocess import PIPE, Popen
from time import perf_counter
end = 2**53 - 1
ops = [dict(op='reserve', reservation_id=str(i), items={'x':1}, ttl=1, now=end-1, request_id=str(i)) for i in range(4095)]
ops.append(dict(ops[0], now=end))
line = (dumps(dict(id='burst', input=dict(initial={'x':4095}, operations=ops))) + '\\n').encode()
times = []
with Popen(['python3','solution.py'], stdin=PIPE, stdout=PIPE) as p:
    for i in range(11):
        start = perf_counter()
        p.stdin.write(line)
        p.stdin.flush()
        response = p.stdout.readline()
        times.append((perf_counter()-start)*1000)
        output = loads(response)['output']
        assert output['available'] == {'x':4095}
        assert output['results'] == [{'status':'held'}]*4096
        assert output['reservations'] == dict.fromkeys(map(str,range(4095)), 'expired')
    p.stdin.close()
    assert p.wait() == 0
print(f'4096 operations, 4095 simultaneous expirations, median of 10 warm round trips: {median(times[1:]):.1f} ms')
PY"
~~~~

**Output**

~~~~
4096 operations, 4095 simultaneous expirations, median of 10 warm round trips: 10.9 ms
~~~~

</details>

### Step 30 · GPT-6.2 Astra

~~~~
Updated [solution.py](/workspace/solution.py) so each operation first releases stock from every hold whose deadline is at or before the supplied `now`. Each basket is released exactly once. Retries return their cached response without extending the deadline or recreating the hold. A deadline heap avoids scanning all reservations on every operation.

All 10 supplied examples and 13 regression tests passed on Python 3.11.2. A 4,096-operation trace with 4,095 simultaneous expirations at the maximum clock value also passed, with a median JSON-lines round trip of 10.9 ms over 10 warm runs. Python 3.12 was unavailable locally.
~~~~

