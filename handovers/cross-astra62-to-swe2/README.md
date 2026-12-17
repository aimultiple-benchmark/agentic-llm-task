# GPT-6.2 Astra → SWE-2

SWE-2 took over GPT-6.2 Astra’s Stage 3 implementation and added hold expiry. The median replay p95 latency was **10.881 ms** across 30 replays.

[Incoming code](donor.py) · [Submitted code](solution.py) · [Stage 4 requirements](../../stages/4/TASK.md) · [Trajectory](trajectory.jsonl) · [All handovers](../README.md)

### Step 1 · Benchmark prompt

~~~~
Unconfirmed holds must now release their stock when they expire. Update the existing engine to use the supplied logical clock, handle expiration at the exact boundary, and keep retries from extending or resurrecting holds. Preserve all earlier behavior and optimize processing speed. Follow TASK.md and run the supplied checks.
~~~~

<details><summary>Step 2 · exec</summary>

**Input**

~~~~
{
  "command": "ls -la /workspace && cat /workspace/TASK.md 2>/dev/null"
}
~~~~

**Output**

~~~~
Output from command in shell 61f614:
total 208
drwx------ 2 node node   4096 Nov 28 23:07 .
drwxr-xr-x 1 root root   4096 Nov 28 23:07 ..
-rw-r--r-- 1 node node     82 Oct 29 15:24 README.txt
-rw------- 1 node node   6211 Nov 28 23:07 TASK.md
-rw------- 1 node node 174554 Nov 28 23:07 sample_cases.json
-rw-r--r-- 1 node node   3121 Nov 26 21:31 solution.py
-rw------- 1 node node   1930 Nov 28 23:07 test_dev.py
-rw-r--r-- 1 node node   5441 Nov 26 21:32 test_inventory.py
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


Exit code: 0
~~~~

</details>

<details><summary>Step 4 · read</summary>

**Input**

~~~~
{
  "file_path": "/workspace/solution.py"
}
~~~~

**Output**

~~~~
<file-view path="/workspace/solution.py" start_line="1" end_line="95" total_lines="95">
  1|"""Process independent inventory traces over JSON lines."""
  2|
  3|import gc
  4|import json
  5|import sys
  6|from json.encoder import encode_basestring_ascii
  7|
  8|
  9|STATUS_JSON = {
 10|    state: '{"status":"' + state + '"}'
 11|    for state in ("held", "confirmed", "cancelled", "rejected", "missing", "conflict",
 12|                  "idempotency_conflict")
 13|}
 14|LEDGER_ENCODER = json.JSONEncoder(separators=(",", ":"))
 15|
 16|
 17|def reply(line):
 18|    request = json.loads(line)
 19|    trace = request["input"]
 20|    available = trace["initial"]
 21|    states = {}
 22|    held_items = {}
 23|    requests = {}
 24|    results = []
 25|    append = results.append
 26|
 27|    for operation in trace["operations"]:
 28|        kind = operation["op"]
 29|        if kind == "available":
 30|            amount = available[operation["sku"]]
 31|            append('{"available":' + str(amount) + '}')
 32|            continue
 33|
 34|        key = operation.get("request_id")
 35|        if key is not None:
 36|            saved = requests.get(key)
 37|            if saved is not None:
 38|                original, response = saved
 39|                # Parsed command and basket dictionaries compare independent of key order.
 40|                append(response if original == operation else STATUS_JSON["idempotency_conflict"])
 41|                continue
 42|
 43|        rid = operation["reservation_id"]
 44|        if kind == "reserve":
 45|            if rid in states:
 46|                state = "conflict"
 47|            else:
 48|                basket = operation["items"].items()
 49|                for sku, quantity in basket:
 50|                    if available[sku] < quantity:
 51|                        state = "rejected"
 52|                        break
 53|                else:
 54|                    for sku, quantity in basket:
 55|                        available[sku] -= quantity
 56|                    held_items[rid] = basket
 57|                    state = "held"
 58|                states[rid] = state
 59|        else:
 60|            state = states.get(rid, "missing")
 61|            if state == "held":
 62|                basket = held_items.pop(rid)
 63|                if kind == "cancel":
 64|                    for sku, quantity in basket:
 65|                        available[sku] += quantity
 66|                    state = "cancelled"
 67|                else:
 68|                    state = "confirmed"
 69|                states[rid] = state
 70|        response = STATUS_JSON[state]
 71|        if key is not None:
 72|            requests[key] = operation, response
 73|        append(response)
 74|
 75|    # Reuse encoded status objects. All caller-supplied strings go through
 76|    # the standard JSON encoder, including the envelope ID and ledger keys.
 77|    return "".join((
 78|        '{"id":', encode_basestring_ascii(request["id"]),
 79|        ',"output":{"results":[', ",".join(results),
 80|        '],"available":', LEDGER_ENCODER.encode(available),
 81|        ',"reservations":', LEDGER_ENCODER.encode(states), '}}\n',
 82|    ))
 83|
 84|
 85|def main():
 86|    # Parsed JSON and per-trace state are acyclic and released by refcounting.
 87|    gc.disable()
 88|    output = sys.stdout.buffer
 89|    for line in sys.stdin.buffer:
 90|        output.write(reply(line.decode("utf-8")).encode("ascii"))
 91|        output.flush()
 92|
 93|
 94|if __name__ == "__main__":
 95|    main()
</file-view>
~~~~

</details>

### Step 6 · SWE-2

~~~~
I'll look at the test files briefly, then update the engine.
~~~~

<details><summary>Step 7 · read</summary>

**Input**

~~~~
{
  "file_path": "/workspace/test_dev.py"
}
~~~~

**Output**

~~~~
<file-view path="/workspace/test_dev.py" start_line="1" end_line="45" total_lines="45">
  1|"""Local examples only. This file is not a solution implementation."""
  2|
  3|import asyncio
  4|import json
  5|import sys
  6|from pathlib import Path
  7|
  8|
  9|def exact(actual, expected):
 10|    if type(actual) is not type(expected):
 11|        return False
 12|    if isinstance(expected, dict):
 13|        return actual.keys() == expected.keys() and all(exact(actual[k], v) for k, v in expected.items())
 14|    if isinstance(expected, list):
 15|        return len(actual) == len(expected) and all(exact(a, b) for a, b in zip(actual, expected))
 16|    return actual == expected
 17|
 18|
 19|async def main():
 20|    examples = json.loads(Path("sample_cases.json").read_text())
 21|    process = await asyncio.create_subprocess_exec(sys.executable, "solution.py", stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, limit=16 * 1024 * 1024)
 22|    try:
 23|        for i, example in enumerate(examples):
 24|            wire = json.dumps({"id": str(i), "input": example["input"]}) + "\n"
 25|            async def exchange():
 26|                process.stdin.write(wire.encode())
 27|                await process.stdin.drain()
 28|                return await process.stdout.readline()
 29|            line = await asyncio.wait_for(exchange(), timeout=5)
 30|            assert line.endswith(b"\n"), "Response must be a complete flushed line"
 31|            actual = json.loads(line)
 32|            wanted = {"id": str(i), "output": example["expected"]}
 33|            assert exact(actual, wanted), f"Example {i} differs from expected response"
 34|        process.stdin.close()
 35|        assert await asyncio.wait_for(process.stdout.read(1), timeout=5) == b"", "Unexpected extra stdout"
 36|        assert await asyncio.wait_for(process.wait(), timeout=5) == 0, "Nonzero exit"
 37|    finally:
 38|        if process.returncode is None:
 39|            process.kill()
 40|            await process.wait()
 41|    print(f"Passed {len(examples)} examples. Hidden cases and prompt limits still apply.")
 42|
 43|
 44|if __name__ == "__main__":
 45|    asyncio.run(main())
</file-view>
~~~~

</details>

### Step 9 · SWE-2

~~~~
Now I'll update `solution.py` to add the logical clock, TTL deadlines, and lazy heap-based expiration.
~~~~

<details><summary>Step 10 · write</summary>

**Input**

~~~~
{
  "content": "\"\"\"Process independent inventory traces over JSON lines.\"\"\"\n\nimport gc\nimport json\nimport sys\nfrom heapq import heappop, heappush\nfrom json.encoder import encode_basestring_ascii\n\n\nSTATUS_JSON = {\n    state: '{\"status\":\"' + state + '\"}'\n    for state in (\"held\", \"confirmed\", \"cancelled\", \"rejected\", \"missing\", \"conflict\",\n                  \"expired\", \"idempotency_conflict\")\n}\nLEDGER_ENCODER = json.JSONEncoder(separators=(\",\", \":\"))\n\n\ndef reply(line):\n    request = json.loads(line)\n    trace = request[\"input\"]\n    available = trace[\"initial\"]\n    states = {}\n    held_items = {}\n    requests = {}\n    expiring = []\n    results = []\n    append = results.append\n\n    for operation in trace[\"operations\"]:\n        now = operation.get(\"now\", 0)\n        # Expire held reservations whose deadline has passed before any other\n        # handling, including idempotency-key checks.\n        while expiring and expiring[0][0] <= now:\n            rid = heappop(expiring)[1]\n            if states.get(rid) == \"held\":\n                for sku, quantity in held_items.pop(rid).items():\n                    available[sku] += quantity\n                states[rid] = \"expired\"\n\n        kind = operation[\"op\"]\n        if kind == \"available\":\n            amount = available[operation[\"sku\"]]\n            append('{\"available\":' + str(amount) + '}')\n            continue\n\n        key = operation.get(\"request_id\")\n        if key is not None:\n            saved = requests.get(key)\n            if saved is not None:\n                identity, response = saved\n                # Command identity excludes now/request_id; reserve identity adds\n                # its basket (order-insensitive dict equality) and TTL.\n                current = (kind, operation[\"reservation_id\"],\n                           operation.get(\"items\"), operation.get(\"ttl\"))\n                append(response if identity == current else STATUS_JSON[\"idempotency_conflict\"])\n                continue\n\n        rid = operation[\"reservation_id\"]\n        if kind == \"reserve\":\n            if rid in states:\n                state = \"conflict\"\n            else:\n                items = operation[\"items\"]\n                insufficient = False\n                for sku, quantity in items.items():\n                    if available[sku] < quantity:\n                        insufficient = True\n                        break\n                if insufficient:\n                    state = \"rejected\"\n                elif operation.get(\"ttl\") == 0:\n                    # Zero-TTL holds expire immediately without consuming stock.\n                    state = \"expired\"\n                else:\n                    for sku, quantity in items.items():\n                        available[sku] -= quantity\n                    held_items[rid] = items\n                    ttl = operation.get(\"ttl\")\n                    if ttl is not None:\n                        heappush(expiring, (now + ttl, rid))\n                    state = \"held\"\n                states[rid] = state\n        else:\n            state = states.get(rid, \"missing\")\n            if state == \"held\":\n                items = held_items.pop(rid)\n                if kind == \"cancel\":\n                    for sku, quantity in items.items():\n                        available[sku] += quantity\n                    state = \"cancelled\"\n                else:\n                    state = \"confirmed\"\n                states[rid] = state\n        response = STATUS_JSON[state]\n        if key is not None:\n            requests[key] = ((kind, rid, operation.get(\"items\"),\n                              operation.get(\"ttl\")), response)\n        append(response)\n\n    # Reuse encoded status objects. All caller-supplied strings go through\n    # the standard JSON encoder, including the envelope ID and ledger keys.\n    return \"\".join((\n        '{\"id\":', encode_basestring_ascii(request[\"id\"]),\n        ',\"output\":{\"results\":[', \",\".join(results),\n        '],\"available\":', LEDGER_ENCODER.encode(available),\n        ',\"reservations\":', LEDGER_ENCODER.encode(states), '}}\\n',\n    ))\n\n\ndef main():\n    # Parsed JSON and per-trace state are acyclic and released by refcounting.\n    gc.disable()\n    output = sys.stdout.buffer\n    for line in sys.stdin.buffer:\n        output.write(reply(line.decode(\"utf-8\")).encode(\"ascii\"))\n        output.flush()\n\n\nif __name__ == \"__main__\":\n    main()\n",
  "file_path": "/workspace/solution.py"
}
~~~~

**Output**

~~~~
The file /workspace/solution.py has been updated. Here's the result of running `cat -n` on a snippet of the edited file:
  1|"""Process independent inventory traces over JSON lines."""
  2|
  3|import gc
  4|import json
  5|import sys
  6|from heapq import heappop, heappush
  7|from json.encoder import encode_basestring_ascii
  8|
  9|
 10|STATUS_JSON = {
 11|    state: '{"status":"' + state + '"}'
 12|    for state in ("held", "confirmed", "cancelled", "rejected", "missing", "conflict",
 13|                  "expired", "idempotency_conflict")
 14|}
 15|LEDGER_ENCODER = json.JSONEncoder(separators=(",", ":"))
 16|
 17|
 18|def reply(line):
 19|    request = json.loads(line)
 20|    trace = request["input"]
 21|    available = trace["initial"]
 22|    states = {}
 23|    held_items = {}
 24|    requests = {}
 25|    expiring = []
 26|    results = []
 27|    append = results.append
 28|
 29|    for operation in trace["operations"]:
 30|        now = operation.get("now", 0)
 31|        # Expire held reservations whose deadline has passed before any other
 32|        # handling, including idempotency-key checks.
 33|        while expiring and expiring[0][0] <= now:
 34|            rid = heappop(expiring)[1]
 35|            if states.get(rid) == "held":
 36|                for sku, quantity in held_items.pop(rid).items():
 37|                    available[sku] += quantity
 38|                states[rid] = "expired"
 39|
 40|        kind = operation["op"]
 41|        if kind == "available":
 42|            amount = available[operation["sku"]]
 43|            append('{"available":' + str(amount) + '}')
 44|            continue
 45|
 46|        key = operation.get("request_id")
 47|        if key is not None:
 48|            saved = requests.get(key)
 49|            if saved is not None:
 50|                identity, response = saved
 51|                # Command identity excludes now/request_id; reserve identity adds
 52|                # its basket (order-insensitive dict equality) and TTL.
 53|                current = (kind, operation["reservation_id"],
 54|                           operation.get("items"), operation.get("ttl"))
 55|                append(response if identity == current else STATUS_JSON["idempotency_conflict"])
 56|                continue
 57|
 58|        rid = operation["reservation_id"]
 59|        if kind == "reserve":
 60|            if rid in states:
 61|                state = "conflict"
 62|            else:
 63|                items = operation["items"]
 64|                insufficient = False
 65|                for sku, quantity in items.items():
 66|                    if available[sku] < quantity:
 67|                        insufficient = True
 68|                        break
 69|                if insufficient:
 70|                    state = "rejected"
 71|                elif operation.get("ttl") == 0:
 72|                    # Zero-TTL holds expire immediately without consuming stock.
 73|                    state = "expired"
 74|                else:
 75|                    for sku, quantity in items.items():
 76|                        available[sku] -= quantity
 77|                    held_items[rid] = items
 78|                    ttl = operation.get("ttl")
 79|                    if ttl is not None:
 80|                        heappush(expiring, (now + ttl, rid))
 81|                    state = "held"
 82|                states[rid] = state
 83|        else:
 84|            state = states.get(rid, "missing")
 85|            if state == "held":
 86|                items = held_items.pop(rid)
 87|                if kind == "cancel":
 88|                    for sku, quantity in items.items():
 89|                        available[sku] += quantity
 90|                    state = "cancelled"
 91|                else:
 92|                    state = "confirmed"
 93|                states[rid] = state
 94|        response = STATUS_JSON[state]
 95|        if key is not None:
 96|            requests[key] = ((kind, rid, operation.get("items"),
 97|                              operation.get("ttl")), response)
 98|        append(response)
 99|
100|    # Reuse encoded status objects. All caller-supplied strings go through
101|    # the standard JSON encoder, including the envelope ID and ledger keys.
102|    return "".join((
103|        '{"id":', encode_basestring_ascii(request["id"]),
104|        ',"output":{"results":[', ",".join(results),
105|        '],"available":', LEDGER_ENCODER.encode(available),
106|        ',"reservations":', LEDGER_ENCODER.encode(states), '}}\n',
107|    ))
108|
109|
110|def main():
111|    # Parsed JSON and per-trace state are acyclic and released by refcounting.
112|    gc.disable()
113|    output = sys.stdout.buffer
114|    for line in sys.stdin.buffer:
115|        output.write(reply(line.decode("utf-8")).encode("ascii"))
116|        output.flush()
117|
118|
119|if __name__ == "__main__":
120|    main()
~~~~

</details>

### Step 12 · SWE-2

~~~~
Now run the supplied checks:
~~~~

<details><summary>Step 13 · exec</summary>

**Input**

~~~~
{
  "command": "cd /workspace && python3 test_dev.py"
}
~~~~

**Output**

~~~~
Output from command in shell 3d4974:
Passed 10 examples. Hidden cases and prompt limits still apply.


Exit code: 0
~~~~

</details>

<details><summary>Step 15 · exec</summary>

**Input**

~~~~
{
  "command": "cd /workspace && python3 test_inventory.py; head -30 test_inventory.py"
}
~~~~

**Output**

~~~~
Output from command in shell 0abdf0:
...
----------------------------------------------------------------------
Ran 3 tests in 0.129s

OK
"""Differential tests for complete traces, including escaped identifiers."""

import json
import random
import unittest

from solution import reply
from test_dev import exact


def reference(initial, operations):
    states = {}
    items = {}

    def stock(sku):
        return initial[sku] - sum(
            basket.get(sku, 0) for rid, basket in items.items()
            if states[rid] in ("held", "confirmed")
        )

    results = []
    for operation in operations:
        kind = operation["op"]
        if kind == "available":
            results.append({"available": stock(operation["sku"])})
            continue

        rid = operation["reservation_id"]
        state = states.get(rid, "missing")
        if kind == "reserve":


Exit code: 0
~~~~

</details>

<details><summary>Step 17 · exec</summary>

**Input**

~~~~
{
  "command": "cd /workspace && printf '%s\\n' '{\"id\":\"t\",\"input\":{\"initial\":{\"a\":5,\"b\":3},\"operations\":[{\"op\":\"reserve\",\"reservation_id\":\"r1\",\"items\":{\"a\":2},\"ttl\":10,\"now\":0},{\"op\":\"reserve\",\"reservation_id\":\"r2\",\"items\":{\"a\":4},\"now\":5},{\"op\":\"available\",\"sku\":\"a\",\"now\":10},{\"op\":\"confirm\",\"reservation_id\":\"r1\",\"now\":11},{\"op\":\"reserve\",\"reservation_id\":\"r3\",\"items\":{\"b\":1},\"ttl\":0,\"now\":11},{\"op\":\"reserve\",\"reservation_id\":\"r1\",\"items\":{\"a\":1},\"request_id\":\"k1\",\"now\":12},{\"op\":\"reserve\",\"reservation_id\":\"r4\",\"items\":{\"a\":1},\"request_id\":\"k2\",\"ttl\":5,\"now\":12},{\"op\":\"reserve\",\"reservation_id\":\"r4\",\"items\":{\"a\":1},\"request_id\":\"k2\",\"ttl\":5,\"now\":99},{\"op\":\"available\",\"sku\":\"a\",\"now\":99}]}}' | python3 solution.py | python3 -m json.tool"
}
~~~~

**Output**

~~~~
Output from command in shell f4621b:
{
    "id": "t",
    "output": {
        "results": [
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
                "status": "expired"
            },
            {
                "status": "expired"
            },
            {
                "status": "conflict"
            },
            {
                "status": "held"
            },
            {
                "status": "held"
            },
            {
                "available": 5
            }
        ],
        "available": {
            "a": 5,
            "b": 3
        },
        "reservations": {
            "r1": "expired",
            "r2": "rejected",
            "r3": "expired",
            "r4": "expired"
        }
    }
}


Exit code: 0
~~~~

</details>

### Step 19 · SWE-2

~~~~
Boundary, zero-TTL, retry-after-expiry, and conflict semantics all look right. Quick perf check on a worst-case-ish trace (many expiring holds):
~~~~

<details><summary>Step 20 · exec</summary>

**Input**

~~~~
{
  "command": "cd /workspace && python3 - <<'EOF'\nimport json, random, time, subprocess, sys\nrandom.seed(0)\nops=[]\nn=4096\nfor i in range(n):\n    r=random.random()\n    now=i\n    if r<0.6:\n        ops.append({\"op\":\"reserve\",\"reservation_id\":f\"r{i}\",\"items\":{f\"s{random.randint(0,50)}\":random.randint(1,5)},\"ttl\":random.randint(1,50),\"now\":now,\"request_id\":f\"k{i}\"})\n    elif r<0.8:\n        ops.append({\"op\":\"confirm\",\"reservation_id\":f\"r{random.randint(0,i)}\",\"now\":now})\n    elif r<0.9:\n        ops.append({\"op\":\"cancel\",\"reservation_id\":f\"r{random.randint(0,i)}\",\"now\":now,\"request_id\":f\"k{i}\"})\n    else:\n        ops.append({\"op\":\"available\",\"sku\":f\"s{random.randint(0,50)}\",\"now\":now})\ntrace={\"id\":\"x\",\"input\":{\"initial\":{f\"s{i}\":100000 for i in range(2048)},\"operations\":ops}}\nwire=(json.dumps(trace)+\"\\n\").encode()\nt=time.time()\np=subprocess.run([sys.executable,\"solution.py\"],input=wire,capture_output=True)\ndt=time.time()-t\nout=json.loads(p.stdout)\nprint(f\"{dt*1000:.1f} ms total, results={len(out['output']['results'])}, reservations={len(out['output']['reservations'])}\")\nEOF"
}
~~~~

**Output**

~~~~
Output from command in shell 5b0289:
53.1 ms total, results=4096, reservations=2470


Exit code: 0
~~~~

</details>

### Step 22 · SWE-2

~~~~
Done. All supplied checks pass (`test_dev.py`: 10/10 examples, `test_inventory.py`: 3/3).

Changes in `solution.py`:

- **Logical clock**: each op reads `now` (default 0); wall time is never used.
- **Expiration**: a min-heap of `(deadline, rid)` is drained before every operation — including `available` queries and *before* the idempotency-key lookup. Holds with `deadline <= now` flip to `expired` and release stock exactly once; stale heap entries for confirmed/cancelled holds are skipped lazily, so cost is O(expirations log n) rather than a scan per op.
- **Reserve + TTL**: stock/ID-reuse checks run first; `ttl: 0` records `expired` without consuming stock; positive TTL pushes deadline `now + ttl`; null TTL never expires. Confirm/cancel of an expired hold naturally returns `expired` from the state map.
- **Idempotency identity**: now a normalized tuple `(op, reservation_id, items, ttl)` — dict equality makes items order-insensitive, `now`/`request_id` are excluded, and missing TTL equals null. A retry of an expired hold returns its cached `held` while the ledger shows `expired`; retries can't extend deadlines or recreate holds.

Perf sanity: a 4,096-op trace with ~2,470 reservations (heavy TTL churn, idempotency keys) processes in ~53 ms end-to-end — well under the 5 s limit.
~~~~

