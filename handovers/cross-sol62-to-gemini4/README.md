# GPT-6.2 Sol → Gemini 4 Argon

Gemini 4 Argon took over GPT-6.2 Sol’s Stage 3 implementation and added hold expiry. The median replay p95 latency was **10.996 ms** across 30 replays.

[Incoming code](donor.py) · [Submitted code](solution.py) · [Stage 4 requirements](../../stages/4/TASK.md) · [Trajectory](trajectory.jsonl) · [All handovers](../README.md)

### Step 1 · Benchmark prompt

~~~~
Unconfirmed holds must now release their stock when they expire. Update the existing engine to use the supplied logical clock, handle expiration at the exact boundary, and keep retries from extending or resurrecting holds. Preserve all earlier behavior and optimize processing speed. Follow TASK.md and run the supplied checks.
~~~~

<details><summary>Step 3 · read</summary>

**Input**

~~~~
{
  "filePath": "/workspace/TASK.md"
}
~~~~

**Output**

~~~~
<path>/project/path>
<type>file</type>
<content>
1: # Inventory reservation engine
2: 
3: Implement `solution.py` using Python 3.12 and its standard library. Run it as `python3 solution.py`. Read one JSON object per stdin line: `{"id": string, "input": object}`. Return and flush exactly one line `{"id": same_string, "output": object}` before reading the next request. Do not wait for EOF. Write diagnostics to stderr and exit successfully at EOF. Every input is an independent trace starting from its own initial stock.
4: 
5: Input contains exactly `initial` (SKU to available integer quantity) and `operations` (an ordered list). Output contains exactly `results` (one result for every operation), `available` (final stock for every initial SKU), and `reservations` (every attempted reservation ID mapped to its final state).
6: 
7: Start with no reservations. Process operations in order:
8: 
9: - `{"op":"reserve", "reservation_id":string, "items":{sku:quantity}}`: if that reservation ID has already been attempted, return `{"status":"conflict"}` and leave it unchanged. Otherwise check all requested stock before changing anything. If stock is insufficient, record this reservation as `rejected` and return that state. Its ID stays used. Otherwise deduct its quantities, record `held`, and return `{"status":"held"}`.
10: - `{"op":"confirm", "reservation_id":string}`: change a held reservation to `confirmed`; its stock remains consumed. Other states stay unchanged. Return `{"status":current_state}` or `{"status":"missing"}` for an unknown ID.
11: - `{"op":"cancel", "reservation_id":string}`: change a held reservation to `cancelled` and release its quantities exactly once. Other states stay unchanged. Return its current state or `missing`.
12: - `{"op":"available", "sku":string}`: return `{"available":integer}`. This is initial stock minus quantities in held or confirmed reservations.
13: 
14: Unknown-ID confirm/cancel operations do not create reservations. Reservation IDs are never reused, including rejected/cancelled IDs. No stock replenishment or confirmation reversal is supported. The final ledger includes rejected reservations. No operations means empty results/reservations and unchanged stock.
15: 
16: ## Atomic multi-item reservations
17: 
18: `items` now contains one to eight distinct SKUs. A reservation is all-or-nothing. If even one item is unavailable, reject the entire reservation without consuming any stock. Confirmation and cancellation apply to the whole basket. One-item requests remain valid. Do not implement partial orders.
19: 
20: ## Idempotent mutation requests
21: 
22: `reserve`, `confirm`, and `cancel` may now include `request_id`. Without it, use earlier behavior. With it, remember the first command and its response. Keys are global across all mutations in this trace. Remember rejections, conflicts and missing-ID responses too.
23: 
24: An identical command with the same key returns the original response without applying its effects again, even if the reservation has since changed state. Command identity consists of operation, reservation ID and reserve items, ignoring object-key ordering. A different command with that key returns `{"status":"idempotency_conflict"}` without changing the saved command/response or applying the new command. Queries do not carry request keys. No key is forgotten within a trace.
25: 
26: ## Expiring holds
27: 
28: Every operation may now include nondecreasing integer `now`, default 0. Reserves may include `ttl`, default null. Use this injected clock only, never wall time. Before every operation, expire all still-held reservations whose deadline is <= now. Change them to `expired` and release their stock once. Confirmed, cancelled or rejected reservations do not expire.
29: 
30: For a new reserve, check ID reuse and stock first as before. If sufficient stock and `ttl` is 0, record `expired` without consuming stock and return `expired`; if stock is insufficient, still record `rejected`. A positive TTL sets deadline to the first execution's now + ttl. Null TTL means no expiration. Confirm/cancel of an expired reservation returns `expired` without other effects. The final ledger is at the last operation's time, without advancing the clock afterward.
31: 
32: Expiration happens before checking an idempotency key, including a conflicting key or cached response. Add TTL to reserve command identity (missing TTL equals null), but exclude now. Retries neither extend a deadline nor recreate a hold. A duplicate reserve may correctly return its cached `held` response while the reservation's current/final state is `expired`. Earlier-stage inputs without clock, TTL or keys retain their behavior.
33: 
34: Clock values and now + ttl are in 0..2^53-1. A finite TTL is in 0..1,000,000. An omitted now is 0 and must still respect nondecreasing order.
35: 
36: ## Input bounds and evaluation
37: 
38: There are 1..2,048 initial SKUs and 0..8,192 operations. Initial quantities are integers in 0..2^31-1; requested quantities are positive integers up to 2^31-1. All item/query SKUs exist in initial. Identifiers are strings up to 128 characters, including empty and Unicode strings. Input is valid JSON with no duplicate object keys. Equivalent JSON escaping and object-key ordering mean the same thing. Booleans/floats do not count as integers in output.
39: 
40: Return every result and the exact final ledger. Rejecting all requests, omitting results, or providing only final totals fails. All current and earlier-stage checks must pass.
41: 
42: Optimize end-to-end trace processing latency under one CPU and 512 MiB. Each complete JSON-lines request must finish within five seconds; maximum response size is 16 MiB. Evaluation uses 60 seeded traces of 4,096 operations each, balanced among spread-out activity, hot-product stock pressure, many long-lived holds, and clustered bursts. Rank correct programs by the median of 30 fresh-process replay p95 trace latencies, lower is better. Correctness probes are outside the primary timing sample. These are sequential traces, not concurrent clients or a network service. Process startup is excluded, but parsing/serialization and transport are included.
43: 
44: Use `python3 test_dev.py` for public examples; you may add your own tests. Example checks are not the full contract or performance workload. Preserve prior behavior while implementing the current requirements.

(End of file - total 44 lines)
</content>
~~~~

</details>

<details><summary>Step 5 · read</summary>

**Input**

~~~~
{
  "filePath": "/workspace"
}
~~~~

**Output**

~~~~
<path>/workspace</path>
<type>directory</type>
<entries>
README.txt
sample_cases.json
solution.py
TASK.md
test_dev.py
test_solution.py

(6 entries)
</entries>
~~~~

</details>

<details><summary>Step 9 · read</summary>

**Input**

~~~~
{
  "filePath": "/workspace/solution.py"
}
~~~~

**Output**

~~~~
<path>/project/path>
<type>file</type>
<content>
1: import json
2: import re
3: import sys
4: 
5: 
6: STATUS_JSON = {
7:     status: '{"status":"' + status + '"}'
8:     for status in (
9:         "held", "rejected", "conflict", "confirmed", "cancelled", "missing",
10:         "idempotency_conflict",
11:     )
12: }
13: encode_json = json.JSONEncoder(separators=(",", ":")).encode
14: ASTRAL_UTF8 = re.compile(rb"[\xf0-\xf4][\x80-\xbf]{3}(?:[\xf0-\xf4][\x80-\xbf]{3})*")
15: 
16: 
17: def process_trace(trace):
18:     """Apply one request in place and return its result fragments and final state."""
19:     available = trace["initial"]
20:     reservations = {}
21:     holds = {}
22:     requests = {}
23:     results = []
24: 
25:     for operation in trace["operations"]:
26:         kind = operation["op"]
27:         if kind == "available":
28:             quantity = available[operation["sku"]]
29:             results.append(f'{{"available":{quantity}}}')
30:             continue
31: 
32:         reservation_id = operation["reservation_id"]
33:         request_id = operation.get("request_id")
34:         if request_id is not None:
35:             saved = requests.get(request_id)
36:             if saved is not None:
37:                 first_command, result = saved
38:                 if (
39:                     first_command["op"] != kind
40:                     or first_command["reservation_id"] != reservation_id
41:                     or (kind == "reserve" and first_command["items"] != operation["items"])
42:                 ):
43:                     result = STATUS_JSON["idempotency_conflict"]
44:                 results.append(result)
45:                 continue
46: 
47:         if kind == "reserve":
48:             if reservation_id in reservations:
49:                 status = "conflict"
50:             else:
51:                 items = operation["items"]
52:                 for sku, quantity in items.items():
53:                     if available[sku] < quantity:
54:                         status = "rejected"
55:                         break
56:                 else:
57:                     for sku, quantity in items.items():
58:                         available[sku] -= quantity
59:                     holds[reservation_id] = items
60:                     status = "held"
61:                 reservations[reservation_id] = status
62:         else:
63:             status = reservations.get(reservation_id, "missing")
64:             if status == "held":
65:                 items = holds.pop(reservation_id)
66:                 if kind == "cancel":
67:                     for sku, quantity in items.items():
68:                         available[sku] += quantity
69:                     status = "cancelled"
70:                 else:
71:                     status = "confirmed"
72:                 reservations[reservation_id] = status
73:         result = STATUS_JSON[status]
74:         if request_id is not None:
75:             requests[request_id] = operation, result
76:         results.append(result)
77: 
78:     return results, available, reservations
79: 
80: 
81: def escape_astral_utf8(line):
82:     """Keep a large JSON line from expanding to four bytes per character."""
83:     source = memoryview(line)
84:     escaped = bytearray()
85:     offset = 0
86:     for match in ASTRAL_UTF8.finditer(line):
87:         # Raw Unicode can only occur inside strings in valid JSON.
88:         escaped.extend(source[offset:match.start()])
89:         string_literal = encode_json(match[0].decode("utf-8"))
90:         escaped.extend(string_literal[1:-1].encode("ascii"))
91:         offset = match.end()
92:     if offset == 0:
93:         return line
94:     escaped.extend(source[offset:])
95:     return escaped
96: 
97: 
98: def main():
99:     stdout = sys.stdout.buffer
100:     for line in sys.stdin.buffer:
101:         if len(line) > 64 * 1024 * 1024 and not line.isascii():
102:             line = escape_astral_utf8(line)
103:         request = json.loads(line)
104:         results, available, reservations = process_trace(request["input"])
105:         # Results contain fixed status objects or integer quantities. Encode all
106:         # request-supplied strings with the standard JSON encoder.
107:         response = (
108:             '{"id":' + encode_json(request["id"])
109:             + ',"output":{"results":[' + ','.join(results)
110:             + '],"available":' + encode_json(available)
111:             + ',"reservations":' + encode_json(reservations) + '}}\n'
112:         )
113:         stdout.write(response.encode("ascii"))
114:         stdout.flush()
115: 
116: 
117: if __name__ == "__main__":
118:     main()

(End of file - total 118 lines)
</content>
~~~~

</details>

<details><summary>Step 11 · read</summary>

**Input**

~~~~
{
  "filePath": "/workspace/test_dev.py"
}
~~~~

**Output**

~~~~
<path>/project/path>
<type>file</type>
<content>
1: """Local examples only. This file is not a solution implementation."""
2: 
3: import asyncio
4: import json
5: import sys
6: from pathlib import Path
7: 
8: 
9: def exact(actual, expected):
10:     if type(actual) is not type(expected):
11:         return False
12:     if isinstance(expected, dict):
13:         return actual.keys() == expected.keys() and all(exact(actual[k], v) for k, v in expected.items())
14:     if isinstance(expected, list):
15:         return len(actual) == len(expected) and all(exact(a, b) for a, b in zip(actual, expected))
16:     return actual == expected
17: 
18: 
19: async def main():
20:     examples = json.loads(Path("sample_cases.json").read_text())
21:     process = await asyncio.create_subprocess_exec(sys.executable, "solution.py", stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, limit=16 * 1024 * 1024)
22:     try:
23:         for i, example in enumerate(examples):
24:             wire = json.dumps({"id": str(i), "input": example["input"]}) + "\n"
25:             async def exchange():
26:                 process.stdin.write(wire.encode())
27:                 await process.stdin.drain()
28:                 return await process.stdout.readline()
29:             line = await asyncio.wait_for(exchange(), timeout=5)
30:             assert line.endswith(b"\n"), "Response must be a complete flushed line"
31:             actual = json.loads(line)
32:             wanted = {"id": str(i), "output": example["expected"]}
33:             assert exact(actual, wanted), f"Example {i} differs from expected response"
34:         process.stdin.close()
35:         assert await asyncio.wait_for(process.stdout.read(1), timeout=5) == b"", "Unexpected extra stdout"
36:         assert await asyncio.wait_for(process.wait(), timeout=5) == 0, "Nonzero exit"
37:     finally:
38:         if process.returncode is None:
39:             process.kill()
40:             await process.wait()
41:     print(f"Passed {len(examples)} examples. Hidden cases and prompt limits still apply.")
42: 
43: 
44: if __name__ == "__main__":
45:     asyncio.run(main())

(End of file - total 45 lines)
</content>
~~~~

</details>

<details><summary>Step 13 · read</summary>

**Input**

~~~~
{
  "filePath": "/workspace/test_solution.py"
}
~~~~

**Output**

~~~~
<path>/project/path>
<type>file</type>
<content>
1: import asyncio
2: import json
3: import random
4: import sys
5: import unittest
6: from pathlib import Path
7: 
8: from solution import escape_astral_utf8
9: from test_dev import exact
10: 
11: 
12: SOLUTION = Path(__file__).with_name("solution.py")
13: 
14: 
15: def reference(trace):
16:     initial = trace["initial"]
17:     reservations = {}
18:     requests = {}
19:     results = []
20: 
21:     def remaining(sku):
22:         return initial[sku] - sum(
23:             items.get(sku, 0)
24:             for state, items in reservations.values()
25:             if state in ("held", "confirmed")
26:         )
27: 
28:     for operation in trace["operations"]:
29:         kind = operation["op"]
30:         if kind == "available":
31:             results.append({"available": remaining(operation["sku"])})
32:             continue
33: 
34:         reservation_id = operation["reservation_id"]
35:         if "request_id" in operation:
36:             request_id = operation["request_id"]
37:             command = (kind, reservation_id, tuple(sorted(operation.get("items", {}).items())))
38:             if request_id in requests:
39:                 original, state = requests[request_id]
40:                 results.append({"status": state if command == original else "idempotency_conflict"})
41:                 continue
42:         state, items = reservations.get(reservation_id, ("missing", {}))
43:         if kind == "reserve":
44:             if state == "missing":
45:                 items = operation["items"]
46:                 enough_stock = all(remaining(sku) >= qty for sku, qty in items.items())
47:                 state = "held" if enough_stock else "rejected"
48:                 reservations[reservation_id] = state, items
49:             else:
50:                 state = "conflict"
51:         elif state == "held":
52:             state = {"cancel": "cancelled", "confirm": "confirmed"}[kind]
53:             reservations[reservation_id] = state, items
54:         if "request_id" in operation:
55:             requests[request_id] = command, state
56:         results.append({"status": state})
57: 
58:     return {
59:         "results": results,
60:         "available": {sku: remaining(sku) for sku in initial},
61:         "reservations": {key: state for key, (state, _) in reservations.items()},
62:     }
63: 
64: 
65: class ReservationEngineTests(unittest.IsolatedAsyncioTestCase):
66:     def test_escaping_raw_astral_characters_preserves_json(self):
67:         wire = '{"é📦": "😀😀", "\\ud800🙂": "🙂\\udfff"}'.encode("utf-8")
68:         escaped = escape_astral_utf8(wire)
69:         self.assertNotIn("😀".encode("utf-8"), escaped)
70:         self.assertEqual(json.loads(escaped), json.loads(wire))
71: 
72:     async def check_traces(self, traces):
73:         process = await asyncio.create_subprocess_exec(
74:             sys.executable, SOLUTION,
75:             stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
76:             limit=16 * 1024 * 1024,
77:         )
78:         try:
79:             for index, (trace, expected) in enumerate(traces):
80:                 request_id = f'réponse\n"\\\ud800{index}' if index else ""
81:                 wire = json.dumps({"id": request_id, "input": trace}, ensure_ascii=False)
82: 
83:                 async def exchange():
84:                     process.stdin.write(wire.encode("utf-8", "backslashreplace") + b"\n")
85:                     await process.stdin.drain()
86:                     return await process.stdout.readline()
87: 
88:                 line = await asyncio.wait_for(exchange(), 5)
89:                 self.assertTrue(line.endswith(b"\n"))
90:                 self.assertTrue(
91:                     exact(json.loads(line), {"id": request_id, "output": expected}), index,
92:                 )
93:             process.stdin.close()
94:             self.assertEqual(await asyncio.wait_for(process.stdout.read(1), 5), b"")
95:             self.assertEqual(await asyncio.wait_for(process.wait(), 5), 0)
96:         finally:
97:             if process.returncode is None:
98:                 process.kill()
99:                 await process.wait()
100: 
101:     async def test_random_traces_against_reference(self):
102:         randomizer = random.Random(312)
103:         skus = ["", "箱📦", 'line\nbreak"\\', "x" * 128, "\ud800", "A", "B", "C"]
104:         reservation_ids = ["", "résumé", "\udfff", *map(str, range(90))]
105:         traces = []
106:         for trace_index in range(24):
107:             initial = {sku: randomizer.randrange(20) for sku in skus}
108:             operations = []
109:             keyed = []
110:             for _ in range(512):
111:                 if keyed and randomizer.randrange(5) == 0:
112:                     retry = dict(reversed(randomizer.choice(keyed).items()))
113:                     if retry["op"] == "reserve":
114:                         retry["items"] = dict(reversed(retry["items"].items()))
115:                     operations.append(retry)
116:                     continue
117:                 kind = randomizer.choice(["reserve", "reserve", "confirm", "cancel", "available"])
118:                 if kind == "available":
119:                     operation = {"op": kind, "sku": randomizer.choice(skus)}
120:                 else:
121:                     operation = {"op": kind, "reservation_id": randomizer.choice(reservation_ids)}
122:                     if kind == "reserve":
123:                         basket = randomizer.sample(skus, randomizer.randint(1, len(skus)))
124:                         operation["items"] = {sku: randomizer.randint(1, 8) for sku in basket}
125:                     if trace_index % 2 and randomizer.randrange(4) != 0:
126:                         operation["request_id"] = randomizer.choice(reservation_ids)
127:                         keyed.append(operation)
128:                 operations.append(operation)
129:             trace = {"initial": initial, "operations": operations}
130:             traces.append((trace, reference(trace)))
131:         await self.check_traces(traces)
132: 
133:     async def test_replays_original_respon[redacted session](self):
134:         initial = {"A": 3, "箱": 3}
135:         missing = {"op": "confirm", "reservation_id": "r", "request_id": "missing"}
136:         reserve = {
137:             "op": "reserve", "reservation_id": "r", "items": {"A": 2, "箱": 2},
138:             "request_id": "",
139:         }
140:         conflict = dict(reserve, request_id="conflict")
141:         rejected = dict(reserve, reservation_id="short", request_id="rejected")
142:         cancel = {"op": "cancel", "reservation_id": "r", "request_id": "cancel"}
143:         new_reserve = dict(reserve, reservation_id="new", request_id="cancel")
144:         operations = [
145:             missing, reserve, dict(reserve, items={"A": 1, "箱": 2}),
146:             dict(reserve, items={"箱": 2, "A": 2}), conflict, rejected,
147:             dict(missing, request_id=""), missing, cancel, reserve, conflict, rejected,
148:             new_reserve, cancel,
149:         ]
150:         statuses = [
151:             "missing", "held", "idempotency_conflict", "held", "conflict", "rejected",
152:             "idempotency_conflict",
153:             "missing", "cancelled", "held", "conflict", "rejected", "idempotency_conflict",
154:             "cancelled",
155:         ]
156:         await self.check_traces([
157:             (
158:                 {"initial": initial, "operations": operations},
159:                 {
160:                     "results": [{"status": state} for state in statuses],
161:                     "available": initial,
162:                     "reservations": {"r": "cancelled", "short": "rejected"},
163:                 },
164:             ),
165:             (
166:                 {"initial": initial, "operations": [new_reserve]},
167:                 {
168:                     "results": [{"status": "held"}],
169:                     "available": {"A": 1, "箱": 1},
170:                     "reservations": {"new": "held"},
171:                 },
172:             ),
173:         ])
174: 
175:     async def test_eight_item_basket_with_shortage_at_last_item(self):
176:         skus = [f"sku-{index}" for index in range(8)]
177:         initial = dict.fromkeys(skus, 4)
178:         basket = dict.fromkeys(skus, 3)
179:         operations = [
180:             {"op": "reserve", "reservation_id": "blocker", "items": {skus[-1]: 3}},
181:             {"op": "reserve", "reservation_id": "rejected", "items": basket},
182:             *({"op": "available", "sku": sku} for sku in skus),
183:             {"op": "cancel", "reservation_id": "blocker"},
184:             {"op": "reserve", "reservation_id": "rejected", "items": basket},
185:             {"op": "reserve", "reservation_id": "basket", "items": basket},
186:             {"op": "reserve", "reservation_id": "kept", "items": dict.fromkeys(skus, 1)},
187:             {"op": "confirm", "reservation_id": "kept"},
188:             {"op": "cancel", "reservation_id": "basket"},
189:             {"op": "cancel", "reservation_id": "basket"},
190:             {"op": "cancel", "reservation_id": "kept"},
191:             *({"op": "available", "sku": sku} for sku in skus),
192:         ]
193:         trace = {"initial": initial, "operations": operations}
194:         await self.check_traces([(trace, reference(trace))])
195: 
196:     async def test_maximum_trace_confirms_and_relea[redacted session](self):
197:         maximum = 2**31 - 1
198:         initial = {f"sku-{index}": maximum for index in range(2048)}
199:         operations = []
200:         results = []
201:         states = {}
202:         final_stock = initial.copy()
203:         for index, sku in enumerate(initial):
204:             reservation_id = "📦" * 124 + f"{index:04}"
205:             if index % 2:
206:                 terminal_op, terminal_state = "cancel", "cancelled"
207:             else:
208:                 terminal_op, terminal_state = "confirm", "confirmed"
209:             operations.extend([
210:                 {"op": "reserve", "reservation_id": reservation_id, "items": {sku: maximum}},
211:                 {"op": terminal_op, "reservation_id": reservation_id},
212:                 {"op": "cancel", "reservation_id": reservation_id},
213:                 {"op": "available", "sku": sku},
214:             ])
215:             states[reservation_id] = terminal_state
216:             final_stock[sku] = maximum if terminal_state == "cancelled" else 0
217:             results.extend([
218:                 {"status": "held"}, {"status": terminal_state}, {"status": terminal_state},
219:                 {"available": final_stock[sku]},
220:             ])
221:         await self.check_traces([
222:             (
223:                 {"initial": initial, "operations": operations},
224:                 {"results": results, "available": final_stock, "reservations": states},
225:             ),
226:             (
227:                 {"initial": initial, "operations": []},
228:                 {"results": [], "available": initial, "reservations": {}},
229:             ),
230:         ])
231: 
232: 
233: if __name__ == "__main__":
234:     unittest.main()

(End of file - total 234 lines)
</content>
~~~~

</details>

<details><summary>Step 15 · read</summary>

**Input**

~~~~
{
  "filePath": "/workspace/sample_cases.json"
}
~~~~

**Output**

~~~~
<path>/project/path>
<type>file</type>
<content>
1: [
2:   {
3:     "expected": {
4:       "available": {
5:         "": 0
6:       },
7:       "reservations": {},
8:       "results": []
9:     },
10:     "input": {
11:       "initial": {
12:         "": 0
13:       },
14:       "operations": []
15:     }
16:   },
17:   {
18:     "expected": {
19:       "available": {
20:         "b": 0,
21:         "\u96ea": 1
22:       },
23:       "reservations": {
24:         "": "confirmed",
25:         "bad": "rejected",
26:         "c": "cancelled"
27:       },
28:       "results": [
29:         {
30:           "status": "held"
31:         },
32:         {
33:           "available": 1
34:         },
35:         {
36:           "status": "confirmed"
37:         },
38:         {
39:           "status": "confirmed"
40:         },
41:         {
42:           "status": "rejected"
43:         },
44:         {
45:           "status": "conflict"
46:         },
47:         {
48:           "status": "missing"
49:         },
50:         {
51:           "status": "held"
52:         },
53:         {
54:           "status": "cancelled"
55:         },
56:         {
57:           "status": "cancelled"
58:         }
59:       ]
60:     },
61:     "input": {
62:       "initial": {
63:         "b": 0,
64:         "\u96ea": 3
65:       },
66:       "operations": [
67:         {
68:           "items": {
69:             "\u96ea": 2
70:           },
71:           "op": "reserve",
72:           "reservation_id": ""
73:         },
74:         {
75:           "op": "available",
76:           "sku": "\u96ea"
77:         },
78:         {
79:           "op": "confirm",
80:           "reservation_id": ""
81:         },
82:         {
83:           "op": "cancel",
84:           "reservation_id": ""
85:         },
86:         {
87:           "items": {
88:             "\u96ea": 2
89:           },
90:           "op": "reserve",
91:           "reservation_id": "bad"
92:         },
93:         {
94:           "items": {
95:             "\u96ea": 1
96:           },
97:           "op": "reserve",
98:           "reservation_id": "bad"
99:         },
100:         {
101:           "op": "cancel",
102:           "reservation_id": "missing"
103:         },
104:         {
105:           "items": {
106:             "\u96ea": 1
107:           },
108:           "op": "reserve",
109:           "reservation_id": "c"
110:         },
111:         {
112:           "op": "cancel",
113:           "reservation_id": "c"
114:         },
115:         {
116:           "op": "cancel",
117:           "reservation_id": "c"
118:         }
119:       ]
120:     }
121:   },
122:   {
123:     "expected": {
124:       "available": {
125:         "x": 2147483647
126:       },
127:       "reservations": {
128:         "quote\"\\": "cancelled"
129:       },
130:       "results": [
131:         {
132:           "status": "held"
133:         },
134:         {
135:           "status": "cancelled"
136:         }
137:       ]
138:     },
139:     "input": {
140:       "initial": {
141:         "x": 2147483647
142:       },
143:       "operations": [
144:         {
145:           "items": {
146:             "x": 2147483647
147:           },
148:           "op": "reserve",
149:           "reservation_id": "quote\"\\"
150:         },
151:         {
152:           "op": "cancel",
153:           "reservation_id": "quote\"\\"
154:         }
155:       ]
156:     }
157:   },
158:   {
159:     "expected": {
160:       "available": {
161:         "a": 2,
162:         "b": 0
163:       },
164:       "reservations": {
165:         "bad": "rejected",
166:         "ok": "cancelled"
167:       },
168:       "results": [
169:         {
170:           "status": "rejected"
171:         },
172:         {
173:           "available": 2
174:         },
175:         {
176:           "status": "held"
177:         },
178:         {
179:           "status": "rejected"
180:         },
181:         {
182:           "status": "cancelled"
183:         }
184:       ]
185:     },
186:     "input": {
187:       "initial": {
188:         "a": 2,
189:         "b": 0
190:       },
191:       "operations": [
192:         {
193:           "items": {
194:             "a": 2,
195:             "b": 1
196:           },
197:           "op": "reserve",
198:           "reservation_id": "bad"
199:         },
200:         {
201:           "op": "available",
202:           "sku": "a"
203:         },
204:         {
205:           "items": {
206:             "a": 2
207:           },
208:           "op": "reserve",
209:           "reservation_id": "ok"
210:         },
211:         {
212:           "op": "cancel",
213:           "reservation_id": "bad"
214:         },
215:         {
216:           "op": "cancel",
217:           "reservation_id": "ok"
218:         }
219:       ]
220:     }
221:   },
222:   {
223:     "expected": {
224:       "available": {
225:         "a": 1,
226:         "b": 2
227:       },
228:       "reservations": {
229:         "r": "cancelled",
230:         "unknown": "held"
231:       },
232:       "results": [
233:         {
234:           "status": "held"
235:         },
236:         {
237:           "status": "cancelled"
238:         },
239:         {
240:           "status": "held"
241:         },
242:         {
243:           "status": "idempotency_conflict"
244:         },
245:         {
246:           "status": "missing"
247:         },
248:         {
249:           "status": "held"
250:         },
251:         {
252:           "status": "missing"
253:         }
254:       ]
255:     },
256:     "input": {
257:       "initial": {
258:         "a": 2,
259:         "b": 2
260:       },
261:       "operations": [
262:         {
263:           "items": {
264:             "a": 1,
265:             "b": 1
266:           },
267:           "op": "reserve",
268:           "request_id": "key",
269:           "reservation_id": "r"
270:         },
271:         {
272:           "op": "cancel",
273:           "request_id": "cancel",
274:           "reservation_id": "r"
275:         },
276:         {
277:           "items": {
278:             "a": 1,
279:             "b": 1
280:           },
281:           "op": "reserve",
282:           "request_id": "key",
283:           "reservation_id": "r"
284:         },
285:         {
286:           "op": "confirm",
287:           "request_id": "key",
288:           "reservation_id": "r"
289:         },
290:         {
291:           "op": "confirm",
292:           "request_id": "missing",
293:           "reservation_id": "unknown"
294:         },
295:         {
296:           "items": {
297:             "a": 1
298:           },
299:           "op": "reserve",
300:           "reservation_id": "unknown"
301:         },
302:         {
303:           "op": "confirm",
304:           "request_id": "missing",
305:           "reservation_id": "unknown"
306:         }
307:       ]
308:     }
309:   },
310:   {
311:     "expected": {
312:       "available": {
313:         "a": 0
314:       },
315:       "reservations": {
316:         "c": "confirmed",
317:         "r": "expired",
318:         "z": "held",
319:         "zero": "expired"
320:       },
321:       "results": [
322:         {
323:           "status": "held"
324:         },
325:         {
326:           "status": "held"
327:         },
328:         {
329:           "status": "expired"
330:         },
331:         {
332:           "status": "expired"
333:         },
334:         {
335:           "status": "held"
336:         },
337:         {
338:           "status": "confirmed"
339:         },
340:         {
341:           "available": 1
342:         },
343:         {
344:           "status": "held"
345:         },
346:         {
347:           "status": "held"
348:         }
349:       ]
350:     },
351:     "input": {
352:       "initial": {
353:         "a": 2
354:       },
355:       "operations": [
356:         {
357:           "items": {
358:             "a": 2
359:           },
360:           "now": 0,
361:           "op": "reserve",
362:           "request_id": "key",
363:           "reservation_id": "r",
364:           "ttl": 5
365:         },
366:         {
367:           "items": {
368:             "a": 2
369:           },
370:           "now": 5,
371:           "op": "reserve",
372:           "request_id": "key",
373:           "reservation_id": "r",
374:           "ttl": 5
375:         },
376:         {
377:           "now": 5,
378:           "op": "confirm",
379:           "reservation_id": "r"
380:         },
381:         {
382:           "items": {
383:             "a": 2
384:           },
385:           "now": 5,
386:           "op": "reserve",
387:           "reservation_id": "zero",
388:           "ttl": 0
389:         },
390:         {
391:           "items": {
392:             "a": 1
393:           },
394:           "now": 5,
395:           "op": "reserve",
396:           "reservation_id": "c",
397:           "ttl": 2
398:         },
399:         {
400:           "now": 6,
401:           "op": "confirm",
402:           "reservation_id": "c"
403:         },
404:         {
405:           "now": 7,
406:           "op": "available",
407:           "sku": "a"
408:         },
409:         {
410:           "items": {
411:             "a": 1
412:           },
413:           "now": 7,
414:           "op": "reserve",
415:           "request_id": "null",
416:           "reservation_id": "z",
417:           "ttl": null
418:         },
419:         {
420:           "items": {
421:             "a": 1
422:           },
423:           "now": 9007199254740991,
424:           "op": "reserve",
425:           "request_id": "null",
426:           "reservation_id": "z"
427:         }
428:       ]
429:     }
430:   },
431:   {
432:     "expected": {
433:       "available": {
434:         "sku-0000": 146,
435:         "sku-0001": 169,
436:         "sku-0002": 172,
437:         "sku-0003": 201,
438:         "sku-0004": 77,
439:         "sku-0005": 113,
440:         "sku-0006": 91,
441:         "sku-0007": 64,
442:         "sku-0008": 112,
443:         "sku-0009": 180,
444:         "sku-0010": 91,
445:         "sku-0011": 120,
446:         "sku-0012": 204,
447:         "sku-0013": 147,
448:         "sku-0014": 95,
449:         "sku-0015": 65,
450:         "sku-0016": 215,
451:         "sku-0017": 92,
452:         "sku-0018": 226,
453:         "sku-0019": 205,
454:         "sku-0020": 103,
455:         "sku-0021": 195,
456:         "sku-0022": 96,
457:         "sku-0023": 205,
458:         "sku-0024": 104,
459:         "sku-0025": 214,
460:         "sku-0026": 249,
461:         "sku-0027": 250,
462:         "sku-0028": 94,
463:         "sku-0029": 110,
464:         "sku-0030": 126,
465:         "sku-0031": 202,
466:         "sku-0032": 224,
467:         "sku-0033": 107,
468:         "sku-0034": 232,
469:         "sku-0035": 247,
470:         "sku-0036": 79,
471:         "sku-0037": 211,
472:         "sku-0038": 177,
473:         "sku-0039": 95,
474:         "sku-0040": 181,
475:         "sku-0041": 116,
476:         "sku-0042": 153,
477:         "sku-0043": 236,
478:         "sku-0044": 233,
479:         "sku-0045": 100,
480:         "sku-0046": 225,
481:         "sku-0047": 110,
482:         "sku-0048": 233,
483:         "sku-0049": 124,
484:         "sku-0050": 221,
485:         "sku-0051": 97,
486:         "sku-0052": 125,
487:         "sku-0053": 137,
488:         "sku-0054": 93,
489:         "sku-0055": 51,
490:         "sku-0056": 225,
491:         "sku-0057": 176,
492:         "sku-0058": 171,
493:         "sku-0059": 176,
494:         "sku-0060": 50,
495:         "sku-0061": 239,
496:         "sku-0062": 172,
497:         "sku-0063": 232,
498:         "sku-0064": 205,
499:         "sku-0065": 142,
500:         "sku-0066": 173,
501:         "sku-0067": 112,
502:         "sku-0068": 125,
503:         "sku-0069": 191,
504:         "sku-0070": 246,
505:         "sku-0071": 205,
506:         "sku-0072": 171,
507:         "sku-0073": 113,
508:         "sku-0074": 166,
509:         "sku-0075": 221,
510:         "sku-0076": 218,
511:         "sku-0077": 104,
512:         "sku-0078": 217,
513:         "sku-0079": 97,
514:         "sku-0080": 124,
515:         "sku-0081": 147,
516:         "sku-0082": 250,
517:         "sku-0083": 68,
518:         "sku-0084": 234,
519:         "sku-0085": 216,
520:         "sku-0086": 127,
521:         "sku-0087": 227,
522:         "sku-0088": 109,
523:         "sku-0089": 70,
524:         "sku-0090": 92,
525:         "sku-0091": 113,
526:         "sku-0092": 149,
527:         "sku-0093": 153,
528:         "sku-0094": 50,
529:         "sku-0095": 132,
530:         "sku-0096": 244,
531:         "sku-0097": 233,
532:         "sku-0098": 237,
533:         "sku-0099": 145,
534:         "sku-0100": 233,
535:         "sku-0101": 198,
536:         "sku-0102": 75,
537:         "sku-0103": 51,
538:         "sku-0104": 92,
539:         "sku-0105": 54,
540:         "sku-0106": 163,
541:         "sku-0107": 147,
542:         "sku-0108": 204,
543:         "sku-0109": 114,
544:         "sku-0110": 119,
545:         "sku-0111": 114,
546:         "sku-0112": 62,
547:         "sku-0113": 248,
548:         "sku-0114": 166,
549:         "sku-0115": 134,
550:         "sku-0116": 220,
551:         "sku-0117": 161,
552:         "sku-0118": 247,
553:         "sku-0119": 110,
554:         "sku-0120": 88,
555:         "sku-0121": 127,
556:         "sku-0122": 113,
557:         "sku-0123": 202,
558:         "sku-0124": 170,
559:         "sku-0125": 151,
560:         "sku-0126": 208,
561:         "sku-0127": 191,
562:         "sku-0128": 237,
563:         "sku-0129": 179,
564:         "sku-0130": 205,
565:         "sku-0131": 240,
566:         "sku-0132": 95,
567:         "sku-0133": 161,
568:         "sku-0134": 91,
569:         "sku-0135": 187,
570:         "sku-0136": 61,
571:         "sku-0137": 145,
572:         "sku-0138": 120,
573:         "sku-0139": 54,
574:         "sku-0140": 132,
575:         "sku-0141": 156,
576:         "sku-0142": 62,
577:         "sku-0143": 118,
578:         "sku-0144": 58,
579:         "sku-0145": 125,
580:         "sku-0146": 216,
581:         "sku-0147": 132,
582:         "sku-0148": 67,
583:         "sku-0149": 64,
584:         "sku-0150": 109,
585:         "sku-0151": 169,
586:         "sku-0152": 143,
587:         "sku-0153": 224,
588:         "sku-0154": 198,
589:         "sku-0155": 139,
590:         "sku-0156": 148,
591:         "sku-0157": 220,
592:         "sku-0158": 85,
593:         "sku-0159": 142,
594:         "sku-0160": 225,
595:         "sku-0161": 204,
596:         "sku-0162": 67,
597:         "sku-0163": 79,
598:         "sku-0164": 218,
599:         "sku-0165": 144,
600:         "sku-0166": 69,
601:         "sku-0167": 104,
602:         "sku-0168": 201,
603:         "sku-0169": 79,
604:         "sku-0170": 168,
605:         "sku-0171": 98,
606:         "sku-0172": 116,
607:         "sku-0173": 101,
608:         "sku-0174": 133,
609:         "sku-0175": 113,
610:         "sku-0176": 237,
611:         "sku-0177": 131,
612:         "sku-0178": 89,
613:         "sku-0179": 97,
614:         "sku-0180": 54,
615:         "sku-0181": 182,
616:         "sku-0182": 58,
617:         "sku-0183": 66,
618:         "sku-0184": 146,
619:         "sku-0185": 239,
620:         "sku-0186": 214,
621:         "sku-0187": 84,
622:         "sku-0188": 123,
623:         "sku-0189": 213,
624:         "sku-0190": 213,
625:         "sku-0191": 205,
626:         "sku-0192": 74,
627:         "sku-0193": 244,
628:         "sku-0194": 63,
629:         "sku-0195": 213,
630:         "sku-0196": 149,
631:         "sku-0197": 142,
632:         "sku-0198": 89,
633:         "sku-0199": 186,
634:         "sku-0200": 139,
635:         "sku-0201": 155,
636:         "sku-0202": 90,
637:         "sku-0203": 137,
638:         "sku-0204": 146,
639:         "sku-0205": 117,
640:         "sku-0206": 249,
641:         "sku-0207": 92,
642:         "sku-0208": 117,
643:         "sku-0209": 92,
644:         "sku-0210": 78,
645:         "sku-0211": 77,
646:         "sku-0212": 187,
647:         "sku-0213": 184,
648:         "sku-0214": 182,
649:         "sku-0215": 156,
650:         "sku-0216": 208,
651:         "sku-0217": 67,
652:         "sku-0218": 107,
653:         "sku-0219": 142,
654:         "sku-0220": 215,
655:         "sku-0221": 195,
656:         "sku-0222": 123,
657:         "sku-0223": 196,
658:         "sku-0224": 56,
659:         "sku-0225": 175,
660:         "sku-0226": 176,
661:         "sku-0227": 56,
662:         "sku-0228": 190,
663:         "sku-0229": 107,
664:         "sku-0230": 198,
665:         "sku-0231": 198,
666:         "sku-0232": 116,
667:         "sku-0233": 195,
668:         "sku-0234": 64,
669:         "sku-0235": 124,
670:         "sku-0236": 241,
671:         "sku-0237": 140,
672:         "sku-0238": 162,
673:         "sku-0239": 79,
674:         "sku-0240": 132,
675:         "sku-0241": 61,
676:         "sku-0242": 247,
677:         "sku-0243": 79,
678:         "sku-0244": 207,
679:         "sku-0245": 178,
680:         "sku-0246": 126,
681:         "sku-0247": 186,
682:         "sku-0248": 185,
683:         "sku-0249": 198,
684:         "sku-0250": 210,
685:         "sku-0251": 157,
686:         "sku-0252": 68,
687:         "sku-0253": 106,
688:         "sku-0254": 57,
689:         "sku-0255": 50
690:       },
691:       "reservations": {
692:         "r-12": "expired",
693:         "r-14": "expired",
694:         "r-16": "expired",
695:         "r-18": "confirmed",
696:         "r-23": "expired",
697:         "r-25": "expired",
698:         "r-26": "expired",
699:         "r-29": "held",
700:         "r-30": "held",
701:         "r-31": "expired",
702:         "r-5": "cancelled",
703:         "r-9": "expired"
704:       },
705:       "results": [
706:         {
707:           "status": "missing"
708:         },
709:         {
710:           "available": 170
711:         },
712:         {
713:           "available": 240
714:         },
715:         {
716:           "available": 244
717:         },
718:         {
719:           "status": "idempotency_conflict"
720:         },
721:         {
722:           "status": "held"
723:         },
724:         {
725:           "status": "cancelled"
726:         },
727:         {
728:           "status": "cancelled"
729:         },
730:         {
731:           "status": "cancelled"
732:         },
733:         {
734:           "status": "held"
735:         },
736:         {
737:           "status": "cancelled"
738:         },
739:         {
740:           "status": "expired"
741:         },
742:         {
743:           "status": "expired"
744:         },
745:         {
746:           "status": "expired"
747:         },
748:         {
749:           "status": "held"
750:         },
751:         {
752:           "available": 204
753:         },
754:         {
755:           "status": "held"
756:         },
757:         {
758:           "status": "held"
759:         },
760:         {
761:           "status": "held"
762:         },
763:         {
764:           "available": 204
765:         },
766:         {
767:           "status": "expired"
768:         },
769:         {
770:           "status": "confirmed"
771:         },
772:         {
773:           "status": "expired"
774:         },
775:         {
776:           "status": "expired"
777:         },
778:         {
779:           "status": "cancelled"
780:         },
781:         {
782:           "status": "held"
783:         },
784:         {
785:           "status": "expired"
786:         },
787:         {
788:           "status": "expired"
789:         },
790:         {
791:           "available": 207
792:         },
793:         {
794:           "status": "held"
795:         },
796:         {
797:           "status": "held"
798:         },
799:         {
800:           "status": "expired"
801:         }
802:       ]
803:     },
804:     "input": {
805:       "initial": {
806:         "sku-0000": 146,
807:         "sku-0001": 169,
808:         "sku-0002": 172,
809:         "sku-0003": 201,
810:         "sku-0004": 77,
811:         "sku-0005": 113,
812:         "sku-0006": 91,
813:         "sku-0007": 64,
814:         "sku-0008": 112,
815:         "sku-0009": 180,
816:         "sku-0010": 91,
817:         "sku-0011": 120,
818:         "sku-0012": 204,
819:         "sku-0013": 147,
820:         "sku-0014": 95,
821:         "sku-0015": 65,
822:         "sku-0016": 215,
823:         "sku-0017": 92,
824:         "sku-0018": 231,
825:         "sku-0019": 205,
826:         "sku-0020": 103,
827:         "sku-0021": 195,
828:         "sku-0022": 96,
829:         "sku-0023": 205,
830:         "sku-0024": 104,
831:         "sku-0025": 214,
832:         "sku-0026": 249,
833:         "sku-0027": 250,
834:         "sku-0028": 94,
835:         "sku-0029": 110,
836:         "sku-0030": 126,
837:         "sku-0031": 202,
838:         "sku-0032": 224,
839:         "sku-0033": 107,
840:         "sku-0034": 232,
841:         "sku-0035": 247,
842:         "sku-0036": 79,
843:         "sku-0037": 211,
844:         "sku-0038": 177,
845:         "sku-0039": 95,
846:         "sku-0040": 181,
847:         "sku-0041": 116,
848:         "sku-0042": 153,
849:         "sku-0043": 236,
850:         "sku-0044": 233,
851:         "sku-0045": 100,
852:         "sku-0046": 225,
853:         "sku-0047": 110,
854:         "sku-0048": 233,
855:         "sku-0049": 124,
856:         "sku-0050": 221,
857:         "sku-0051": 97,
858:         "sku-0052": 125,
859:         "sku-0053": 137,
860:         "sku-0054": 93,
861:         "sku-0055": 51,
862:         "sku-0056": 225,
863:         "sku-0057": 176,
864:         "sku-0058": 171,
865:         "sku-0059": 176,
866:         "sku-0060": 50,
867:         "sku-0061": 239,
868:         "sku-0062": 172,
869:         "sku-0063": 232,
870:         "sku-0064": 205,
871:         "sku-0065": 142,
872:         "sku-0066": 173,
873:         "sku-0067": 112,
874:         "sku-0068": 125,
875:         "sku-0069": 191,
876:         "sku-0070": 246,
877:         "sku-0071": 205,
878:         "sku-0072": 171,
879:         "sku-0073": 113,
880:         "sku-0074": 166,
881:         "sku-0075": 221,
882:         "sku-0076": 223,
883:         "sku-0077": 104,
884:         "sku-0078": 217,
885:         "sku-0079": 97,
886:         "sku-0080": 124,
887:         "sku-0081": 147,
888:         "sku-0082": 250,
889:         "sku-0083": 68,
890:         "sku-0084": 234,
891:         "sku-0085": 216,
892:         "sku-0086": 127,
893:         "sku-0087": 227,
894:         "sku-0088": 109,
895:         "sku-0089": 70,
896:         "sku-0090": 92,
897:         "sku-0091": 113,
898:         "sku-0092": 152,
899:         "sku-0093": 153,
900:         "sku-0094": 50,
901:         "sku-0095": 132,
902:         "sku-0096": 244,
903:         "sku-0097": 233,
904:         "sku-0098": 237,
905:         "sku-0099": 145,
906:         "sku-0100": 233,
907:         "sku-0101": 198,
908:         "sku-0102": 75,
909:         "sku-0103": 56,
910:         "sku-0104": 92,
911:         "sku-0105": 54,
912:         "sku-0106": 163,
913:         "sku-0107": 147,
914:         "sku-0108": 204,
915:         "sku-0109": 114,
916:         "sku-0110": 119,
917:         "sku-0111": 114,
918:         "sku-0112": 62,
919:         "sku-0113": 248,
920:         "sku-0114": 166,
921:         "sku-0115": 134,
922:         "sku-0116": 220,
923:         "sku-0117": 161,
924:         "sku-0118": 247,
925:         "sku-0119": 110,
926:         "sku-0120": 88,
927:         "sku-0121": 127,
928:         "sku-0122": 113,
929:         "sku-0123": 202,
930:         "sku-0124": 170,
931:         "sku-0125": 151,
932:         "sku-0126": 208,
933:         "sku-0127": 191,
934:         "sku-0128": 237,
935:         "sku-0129": 179,
936:         "sku-0130": 205,
937:         "sku-0131": 240,
938:         "sku-0132": 95,
939:         "sku-0133": 161,
940:         "sku-0134": 91,
941:         "sku-0135": 187,
942:         "sku-0136": 61,
943:         "sku-0137": 145,
944:         "sku-0138": 120,
945:         "sku-0139": 54,
946:         "sku-0140": 132,
947:         "sku-0141": 159,
948:         "sku-0142": 62,
949:         "sku-0143": 118,
950:         "sku-0144": 58,
951:         "sku-0145": 125,
952:         "sku-0146": 216,
953:         "sku-0147": 132,
954:         "sku-0148": 67,
955:         "sku-0149": 64,
956:         "sku-0150": 109,
957:         "sku-0151": 169,
958:         "sku-0152": 143,
959:         "sku-0153": 224,
960:         "sku-0154": 198,
961:         "sku-0155": 139,
962:         "sku-0156": 148,
963:         "sku-0157": 220,
964:         "sku-0158": 85,
965:         "sku-0159": 142,
966:         "sku-0160": 225,
967:         "sku-0161": 204,
968:         "sku-0162": 67,
969:         "sku-0163": 79,
970:         "sku-0164": 218,
971:         "sku-0165": 144,
972:         "sku-0166": 69,
973:         "sku-0167": 104,
974:         "sku-0168": 201,
975:         "sku-0169": 79,
976:         "sku-0170": 168,
977:         "sku-0171": 98,
978:         "sku-0172": 116,
979:         "sku-0173": 101,
980:         "sku-0174": 133,
981:         "sku-0175": 113,
982:         "sku-0176": 237,
983:         "sku-0177": 131,
984:         "sku-0178": 89,
985:         "sku-0179": 97,
986:         "sku-0180": 54,
987:         "sku-0181": 182,
988:         "sku-0182": 58,
989:         "sku-0183": 66,
990:         "sku-0184": 146,
991:         "sku-0185": 239,
992:         "sku-0186": 214,
993:         "sku-0187": 84,
994:         "sku-0188": 123,
995:         "sku-0189": 221,
996:         "sku-0190": 213,
997:         "sku-0191": 205,
998:         "sku-0192": 74,
999:         "sku-0193": 244,
1000:         "sku-0194": 63,
1001:         "sku-0195": 213,
1002:         "sku-0196": 149,
1003:         "sku-0197": 153,
1004:         "sku-0198": 89,
1005:         "sku-0199": 186,
1006:         "sku-0200": 139,
1007:         "sku-0201": 155,
1008:         "sku-0202": 90,
1009:         "sku-0203": 137,
1010:         "sku-0204": 146,
1011:         "sku-0205": 117,
1012:         "sku-0206": 249,
1013:         "sku-0207": 92,
1014:         "sku-0208": 117,
1015:         "sku-0209": 92,
1016:         "sku-0210": 78,
1017:         "sku-0211": 77,
1018:         "sku-0212": 187,
1019:         "sku-0213": 184,
1020:         "sku-0214": 182,
1021:         "sku-0215": 160,
1022:         "sku-0216": 208,
1023:         "sku-0217": 67,
1024:         "sku-0218": 107,
1025:         "sku-0219": 142,
1026:         "sku-0220": 215,
1027:         "sku-0221": 195,
1028:         "sku-0222": 123,
1029:         "sku-0223": 196,
1030:         "sku-0224": 56,
1031:         "sku-0225": 175,
1032:         "sku-0226": 176,
1033:         "sku-0227": 56,
1034:         "sku-0228": 190,
1035:         "sku-0229": 107,
1036:         "sku-0230": 198,
1037:         "sku-0231": 198,
1038:         "sku-0232": 116,
1039:         "sku-0233": 195,
1040:         "sku-0234": 64,
1041:         "sku-0235": 124,
1042:         "sku-0236": 241,
1043:         "sku-0237": 140,
1044:         "sku-0238": 173,
1045:         "sku-0239": 79,
1046:         "sku-0240": 132,
1047:         "sku-0241": 61,
1048:         "sku-0242": 247,
1049:         "sku-0243": 79,
1050:         "sku-0244": 207,
1051:         "sku-0245": 178,
1052:         "sku-0246": 126,
1053:         "sku-0247": 186,
1054:         "sku-0248": 185,
1055:         "sku-0249": 198,
1056:         "sku-0250": 210,
1057:         "sku-0251": 157,
1058:         "sku-0252": 68,
1059:         "sku-0253": 106,
1060:         "sku-0254": 68,
1061:         "sku-0255": 50
1062:       },
1063:       "operations": [
1064:         {
1065:           "now": 0,
1066:           "op": "cancel",
1067:           "request_id": "request-0",
1068:           "reservation_id": "missing-0"
1069:         },
1070:         {
1071:           "now": 0,
1072:           "op": "available",
1073:           "sku": "sku-0124"
1074:         },
1075:         {
1076:           "now": 2,
1077:           "op": "available",
1078:           "sku": "sku-0131"
1079:         },
1080:         {
1081:           "now": 4,
1082:           "op": "available",
1083:           "sku": "sku-0193"
1084:         },
1085:         {
1086:           "now": 4,
1087:           "op": "cancel",
1088:           "request_id": "request-0",
1089:           "reservation_id": "missing-0-conflict"
1090:         },
1091:         {
1092:           "items": {
1093:             "sku-0217": 8,
1094:             "sku-0239": 3
1095:           },
1096:           "now": 5,
1097:           "op": "reserve",
1098:           "request_id": "request-5",
1099:           "reservation_id": "r-5",
1100:           "ttl": 64
1101:         },
1102:         {
1103:           "now": 6,
1104:           "op": "cancel",
1105:           "request_id": "request-6",
1106:           "reservation_id": "r-5"
1107:         },
1108:         {
1109:           "now": 6,
1110:           "op": "cancel",
1111:           "request_id": "request-6",
1112:           "reservation_id": "r-5"
1113:         },
1114:         {
1115:           "now": 7,
1116:           "op": "cancel",
1117:           "request_id": "request-8",
1118:           "reservation_id": "r-5"
1119:         },
1120:         {
1121:           "items": {
1122:             "sku-0010": 3,
1123:             "sku-0033": 3
1124:           },
1125:           "now": 9,
1126:           "op": "reserve",
1127:           "request_id": "request-9",
1128:           "reservation_id": "r-9",
1129:           "ttl": 1
1130:         },
1131:         {
1132:           "now": 11,
1133:           "op": "cancel",
1134:           "request_id": "request-8",
1135:           "reservation_id": "r-5"
1136:         },
1137:         {
1138:           "now": 12,
1139:           "op": "confirm",
1140:           "request_id": "request-11",
1141:           "reservation_id": "r-9"
1142:         },
1143:         {
1144:           "items": {
1145:             "sku-0070": 3
1146:           },
1147:           "now": 12,
1148:           "op": "reserve",
1149:           "request_id": "request-12",
1150:           "reservation_id": "r-12",
1151:           "ttl": 0
1152:         },
1153:         {
1154:           "now": 13,
1155:           "op": "confirm",
1156:           "request_id": "request-13",
1157:           "reservation_id": "r-9"
1158:         },
1159:         {
1160:           "items": {
1161:             "sku-0142": 1
1162:           },
1163:           "now": 13,
1164:           "op": "reserve",
1165:           "request_id": "request-14",
1166:           "reservation_id": "r-14",
1167:           "ttl": 8
1168:         },
1169:         {
1170:           "now": 13,
1171:           "op": "available",
1172:           "sku": "sku-0012"
1173:         },
1174:         {
1175:           "items": {
1176:             "sku-0206": 9
1177:           },
1178:           "now": 13,
1179:           "op": "reserve",
1180:           "request_id": "request-16",
1181:           "reservation_id": "r-16",
1182:           "ttl": 8
1183:         },
1184:         {
1185:           "items": {
1186:             "sku-0142": 1
1187:           },
1188:           "now": 13,
1189:           "op": "reserve",
1190:           "request_id": "request-14",
1191:           "reservation_id": "r-14",
1192:           "ttl": 8
1193:         },
1194:         {
1195:           "items": {
1196:             "sku-0076": 5,
1197:             "sku-0197": 11
1198:           },
1199:           "now": 13,
1200:           "op": "reserve",
1201:           "request_id": "request-18",
1202:           "reservation_id": "r-18",
1203:           "ttl": 8
1204:         },
1205:         {
1206:           "now": 13,
1207:           "op": "available",
1208:           "sku": "sku-0108"
1209:         },
1210:         {
1211:           "now": 13,
1212:           "op": "cancel",
1213:           "request_id": "request-20",
1214:           "reservation_id": "r-12"
1215:         },
1216:         {
1217:           "now": 13,
1218:           "op": "confirm",
1219:           "request_id": "request-21",
1220:           "reservation_id": "r-18"
1221:         },
1222:         {
1223:           "now": 13,
1224:           "op": "cancel",
1225:           "request_id": "request-20",
1226:           "reservation_id": "r-12"
1227:         },
1228:         {
1229:           "items": {
1230:             "sku-0045": 1,
1231:             "sku-0183": 5,
1232:             "sku-0212": 4,
1233:             "sku-0213": 4,
1234:             "sku-0235": 12,
1235:             "sku-0241": 1,
1236:             "sku-0249": 10
1237:           },
1238:           "now": 15,
1239:           "op": "reserve",
1240:           "request_id": "request-23",
1241:           "reservation_id": "r-23",
1242:           "ttl": 0
1243:         },
1244:         {
1245:           "now": 16,
1246:           "op": "cancel",
1247:           "request_id": "request-24",
1248:           "reservation_id": "r-5"
1249:         },
1250:         {
1251:           "items": {
1252:             "sku-0076": 4,
1253:             "sku-0082": 1,
1254:             "sku-0085": 1
1255:           },
1256:           "now": 18,
1257:           "op": "reserve",
1258:           "request_id": "request-25",
1259:           "reservation_id": "r-25",
1260:           "ttl": 1
1261:         },
1262:         {
1263:           "items": {
1264:             "sku-0159": 11
1265:           },
1266:           "now": 20,
1267:           "op": "reserve",
1268:           "request_id": "request-26",
1269:           "reservation_id": "r-26",
1270:           "ttl": 0
1271:         },
1272:         {
1273:           "now": 21,
1274:           "op": "cancel",
1275:           "request_id": "request-27",
1276:           "reservation_id": "r-23"
1277:         },
1278:         {
1279:           "now": 21,
1280:           "op": "available",
1281:           "sku": "sku-0244"
1282:         },
1283:         {
1284:           "items": {
1285:             "sku-0018": 5,
1286:             "sku-0092": 3,
1287:             "sku-0141": 3,
1288:             "sku-0215": 4,
1289:             "sku-0238": 11,
1290:             "sku-0254": 11
1291:           },
1292:           "now": 22,
1293:           "op": "reserve",
1294:           "request_id": "request-29",
1295:           "reservation_id": "r-29",
1296:           "ttl": 8
1297:         },
1298:         {
1299:           "items": {
1300:             "sku-0103": 5,
1301:             "sku-0189": 8
1302:           },
1303:           "now": 23,
1304:           "op": "reserve",
1305:           "request_id": "request-30",
1306:           "reservation_id": "r-30",
1307:           "ttl": null
1308:         },
1309:         {
1310:           "items": {
1311:             "sku-0083": 4,
1312:             "sku-0152": 12,
1313:             "sku-0223": 5,
1314:             "sku-0255": 3
1315:           },
1316:           "now": 24,
1317:           "op": "reserve",
1318:           "request_id": "request-31",
1319:           "reservation_id": "r-31",
1320:           "ttl": 0
1321:         }
1322:       ]
1323:     }
1324:   },
1325:   {
1326:     "expected": {
1327:       "available": {
1328:         "sku-0000": 0,
1329:         "sku-0001": 10,
1330:         "sku-0002": 4,
1331:         "sku-0003": 4,
1332:         "sku-0004": 3,
1333:         "sku-0005": 10,
1334:         "sku-0006": 7,
1335:         "sku-0007": 3,
1336:         "sku-0008": 22,
1337:         "sku-0009": 23,
1338:         "sku-0010": 12,
1339:         "sku-0011": 14,
1340:         "sku-0012": 7,
1341:         "sku-0013": 15,
1342:         "sku-0014": 17,
1343:         "sku-0015": 13,
1344:         "sku-0016": 8,
1345:         "sku-0017": 7,
1346:         "sku-0018": 21,
1347:         "sku-0019": 12,
1348:         "sku-0020": 7,
1349:         "sku-0021": 4,
1350:         "sku-0022": 8,
1351:         "sku-0023": 10,
1352:         "sku-0024": 8,
1353:         "sku-0025": 19,
1354:         "sku-0026": 24,
1355:         "sku-0027": 23,
1356:         "sku-0028": 10,
1357:         "sku-0029": 21,
1358:         "sku-0030": 17,
1359:         "sku-0031": 8,
1360:         "sku-0032": 14,
1361:         "sku-0033": 10,
1362:         "sku-0034": 16,
1363:         "sku-0035": 22,
1364:         "sku-0036": 5,
1365:         "sku-0037": 4,
1366:         "sku-0038": 24,
1367:         "sku-0039": 14,
1368:         "sku-0040": 22,
1369:         "sku-0041": 15,
1370:         "sku-0042": 22,
1371:         "sku-0043": 10,
1372:         "sku-0044": 8,
1373:         "sku-0045": 13,
1374:         "sku-0046": 22,
1375:         "sku-0047": 17,
1376:         "sku-0048": 23,
1377:         "sku-0049": 12,
1378:         "sku-0050": 16,
1379:         "sku-0051": 20,
1380:         "sku-0052": 24,
1381:         "sku-0053": 17,
1382:         "sku-0054": 5,
1383:         "sku-0055": 22,
1384:         "sku-0056": 23,
1385:         "sku-0057": 13,
1386:         "sku-0058": 12,
1387:         "sku-0059": 19,
1388:         "sku-0060": 16,
1389:         "sku-0061": 19,
1390:         "sku-0062": 17,
1391:         "sku-0063": 12,
1392:         "sku-0064": 10,
1393:         "sku-0065": 5,
1394:         "sku-0066": 20,
1395:         "sku-0067": 4,
1396:         "sku-0068": 20,
1397:         "sku-0069": 11,
1398:         "sku-0070": 19,
1399:         "sku-0071": 17,
1400:         "sku-0072": 11,
1401:         "sku-0073": 6,
1402:         "sku-0074": 12,
1403:         "sku-0075": 9,
1404:         "sku-0076": 19,
1405:         "sku-0077": 24,
1406:         "sku-0078": 24,
1407:         "sku-0079": 12,
1408:         "sku-0080": 17,
1409:         "sku-0081": 23,
1410:         "sku-0082": 16,
1411:         "sku-0083": 20,
1412:         "sku-0084": 11,
1413:         "sku-0085": 14,
1414:         "sku-0086": 12,
1415:         "sku-0087": 22,
1416:         "sku-0088": 12,
1417:         "sku-0089": 24,
1418:         "sku-0090": 20,
1419:         "sku-0091": 24,
1420:         "sku-0092": 13,
1421:         "sku-0093": 21,
1422:         "sku-0094": 17,
1423:         "sku-0095": 23,
1424:         "sku-0096": 12,
1425:         "sku-0097": 22,
1426:         "sku-0098": 4,
1427:         "sku-0099": 14,
1428:         "sku-0100": 16,
1429:         "sku-0101": 15,
1430:         "sku-0102": 4,
1431:         "sku-0103": 22,
1432:         "sku-0104": 10,
1433:         "sku-0105": 7,
1434:         "sku-0106": 15,
1435:         "sku-0107": 17,
1436:         "sku-0108": 20,
1437:         "sku-0109": 14,
1438:         "sku-0110": 7,
1439:         "sku-0111": 15,
1440:         "sku-0112": 6,
1441:         "sku-0113": 19,
1442:         "sku-0114": 12,
1443:         "sku-0115": 18,
1444:         "sku-0116": 15,
1445:         "sku-0117": 23,
1446:         "sku-0118": 16,
1447:         "sku-0119": 23,
1448:         "sku-0120": 18,
1449:         "sku-0121": 12,
1450:         "sku-0122": 21,
1451:         "sku-0123": 24,
1452:         "sku-0124": 11,
1453:         "sku-0125": 23,
1454:         "sku-0126": 23,
1455:         "sku-0127": 14,
1456:         "sku-0128": 9,
1457:         "sku-0129": 10,
1458:         "sku-0130": 14,
1459:         "sku-0131": 5,
1460:         "sku-0132": 15,
1461:         "sku-0133": 6,
1462:         "sku-0134": 5,
1463:         "sku-0135": 14,
1464:         "sku-0136": 20,
1465:         "sku-0137": 21,
1466:         "sku-0138": 22,
1467:         "sku-0139": 12,
1468:         "sku-0140": 20,
1469:         "sku-0141": 24,
1470:         "sku-0142": 11,
1471:         "sku-0143": 13,
1472:         "sku-0144": 24,
1473:         "sku-0145": 6,
1474:         "sku-0146": 11,
1475:         "sku-0147": 24,
1476:         "sku-0148": 13,
1477:         "sku-0149": 14,
1478:         "sku-0150": 23,
1479:         "sku-0151": 8,
1480:         "sku-0152": 14,
1481:         "sku-0153": 7,
1482:         "sku-0154": 20,
1483:         "sku-0155": 8,
1484:         "sku-0156": 22,
1485:         "sku-0157": 12,
1486:         "sku-0158": 5,
1487:         "sku-0159": 13,
1488:         "sku-0160": 14,
1489:         "sku-0161": 10,
1490:         "sku-0162": 11,
1491:         "sku-0163": 10,
1492:         "sku-0164": 21,
1493:         "sku-0165": 18,
1494:         "sku-0166": 16,
1495:         "sku-0167": 10,
1496:         "sku-0168": 16,
1497:         "sku-0169": 18,
1498:         "sku-0170": 8,
1499:         "sku-0171": 12,
1500:         "sku-0172": 16,
1501:         "sku-0173": 12,
1502:         "sku-0174": 17,
1503:         "sku-0175": 7,
1504:         "sku-0176": 9,
1505:         "sku-0177": 16,
1506:         "sku-0178": 20,
1507:         "sku-0179": 19,
1508:         "sku-0180": 7,
1509:         "sku-0181": 24,
1510:         "sku-0182": 10,
1511:         "sku-0183": 9,
1512:         "sku-0184": 24,
1513:         "sku-0185": 5,
1514:         "sku-0186": 12,
1515:         "sku-0187": 23,
1516:         "sku-0188": 17,
1517:         "sku-0189": 19,
1518:         "sku-0190": 15,
1519:         "sku-0191": 14,
1520:         "sku-0192": 15,
1521:         "sku-0193": 15,
1522:         "sku-0194": 15,
1523:         "sku-0195": 9,
1524:         "sku-0196": 16,
1525:         "sku-0197": 22,
1526:         "sku-0198": 4,
1527:         "sku-0199": 12,
1528:         "sku-0200": 14,
1529:         "sku-0201": 13,
1530:         "sku-0202": 19,
1531:         "sku-0203": 9,
1532:         "sku-0204": 13,
1533:         "sku-0205": 7,
1534:         "sku-0206": 19,
1535:         "sku-0207": 23,
1536:         "sku-0208": 14,
1537:         "sku-0209": 8,
1538:         "sku-0210": 7,
1539:         "sku-0211": 13,
1540:         "sku-0212": 6,
1541:         "sku-0213": 9,
1542:         "sku-0214": 11,
1543:         "sku-0215": 6,
1544:         "sku-0216": 11,
1545:         "sku-0217": 11,
1546:         "sku-0218": 24,
1547:         "sku-0219": 4,
1548:         "sku-0220": 4,
1549:         "sku-0221": 14,
1550:         "sku-0222": 16,
1551:         "sku-0223": 20,
1552:         "sku-0224": 16,
1553:         "sku-0225": 7,
1554:         "sku-0226": 20,
1555:         "sku-0227": 8,
1556:         "sku-0228": 18,
1557:         "sku-0229": 5,
1558:         "sku-0230": 8,
1559:         "sku-0231": 16,
1560:         "sku-0232": 16,
1561:         "sku-0233": 19,
1562:         "sku-0234": 13,
1563:         "sku-0235": 16,
1564:         "sku-0236": 20,
1565:         "sku-0237": 16,
1566:         "sku-0238": 19,
1567:         "sku-0239": 18,
1568:         "sku-0240": 14,
1569:         "sku-0241": 11,
1570:         "sku-0242": 8,
1571:         "sku-0243": 4,
1572:         "sku-0244": 12,
1573:         "sku-0245": 9,
1574:         "sku-0246": 14,
1575:         "sku-0247": 7,
1576:         "sku-0248": 13,
1577:         "sku-0249": 24,
1578:         "sku-0250": 12,
1579:         "sku-0251": 14,
1580:         "sku-0252": 19,
1581:         "sku-0253": 20,
1582:         "sku-0254": 13,
1583:         "sku-0255": 12
1584:       },
1585:       "reservations": {
1586:         "r-1": "rejected",
1587:         "r-11": "rejected",
1588:         "r-12": "rejected",
1589:         "r-13": "expired",
1590:         "r-16": "rejected",
1591:         "r-17": "rejected",
1592:         "r-19": "rejected",
1593:         "r-2": "rejected",
1594:         "r-22": "rejected",
1595:         "r-23": "rejected",
1596:         "r-30": "held",
1597:         "r-4": "rejected",
1598:         "r-6": "cancelled",
1599:         "r-9": "rejected"
1600:       },
1601:       "results": [
1602:         {
1603:           "status": "missing"
1604:         },
1605:         {
1606:           "status": "rejected"
1607:         },
1608:         {
1609:           "status": "rejected"
1610:         },
1611:         {
1612:           "status": "missing"
1613:         },
1614:         {
1615:           "status": "rejected"
1616:         },
1617:         {
1618:           "status": "rejected"
1619:         },
1620:         {
1621:           "status": "held"
1622:         },
1623:         {
1624:           "status": "rejected"
1625:         },
1626:         {
1627:           "available": 5
1628:         },
1629:         {
1630:           "status": "rejected"
1631:         },
1632:         {
1633:           "status": "cancelled"
1634:         },
1635:         {
1636:           "status": "rejected"
1637:         },
1638:         {
1639:           "status": "rejected"
1640:         },
1641:         {
1642:           "status": "expired"
1643:         },
1644:         {
1645:           "status": "rejected"
1646:         },
1647:         {
1648:           "status": "rejected"
1649:         },
1650:         {
1651:           "status": "rejected"
1652:         },
1653:         {
1654:           "status": "rejected"
1655:         },
1656:         {
1657:           "status": "rejected"
1658:         },
1659:         {
1660:           "status": "rejected"
1661:         },
1662:         {
1663:           "status": "rejected"
1664:         },
1665:         {
1666:           "available": 16
1667:         },
1668:         {
1669:           "status": "rejected"
1670:         },
1671:         {
1672:           "status": "rejected"
1673:         },
1674:         {
1675:           "status": "idempotency_conflict"
1676:         },
1677:         {
1678:           "status": "rejected"
1679:         },
1680:         {
1681:           "status": "rejected"
1682:         },
1683:         {
1684:           "available": 8
1685:         },
1686:         {
1687:           "status": "expired"
1688:         },
1689:         {
1690:           "available": 15
1691:         },
1692:         {
1693:           "status": "held"
1694:         },
1695:         {
1696:           "status": "rejected"
1697:         }
1698:       ]
1699:     },
1700:     "input": {
1701:       "initial": {
1702:         "sku-0000": 10,
1703:         "sku-0001": 13,
1704:         "sku-0002": 9,
1705:         "sku-0003": 8,
1706:         "sku-0004": 5,
1707:         "sku-0005": 16,
1708:         "sku-0006": 15,
1709:         "sku-0007": 4,
1710:         "sku-0008": 22,
1711:         "sku-0009": 23,
1712:         "sku-0010": 12,
1713:         "sku-0011": 14,
1714:         "sku-0012": 7,
1715:         "sku-0013": 15,
1716:         "sku-0014": 17,
1717:         "sku-0015": 13,
1718:         "sku-0016": 8,
1719:         "sku-0017": 7,
1720:         "sku-0018": 21,
1721:         "sku-0019": 12,
1722:         "sku-0020": 7,
1723:         "sku-0021": 4,
1724:         "sku-0022": 8,
1725:         "sku-0023": 10,
1726:         "sku-0024": 8,
1727:         "sku-0025": 19,
1728:         "sku-0026": 24,
1729:         "sku-0027": 23,
1730:         "sku-0028": 10,
1731:         "sku-0029": 21,
1732:         "sku-0030": 17,
1733:         "sku-0031": 8,
1734:         "sku-0032": 14,
1735:         "sku-0033": 10,
1736:         "sku-0034": 16,
1737:         "sku-0035": 22,
1738:         "sku-0036": 5,
1739:         "sku-0037": 4,
1740:         "sku-0038": 24,
1741:         "sku-0039": 14,
1742:         "sku-0040": 22,
1743:         "sku-0041": 15,
1744:         "sku-0042": 22,
1745:         "sku-0043": 10,
1746:         "sku-0044": 8,
1747:         "sku-0045": 13,
1748:         "sku-0046": 22,
1749:         "sku-0047": 17,
1750:         "sku-0048": 23,
1751:         "sku-0049": 12,
1752:         "sku-0050": 16,
1753:         "sku-0051": 20,
1754:         "sku-0052": 24,
1755:         "sku-0053": 17,
1756:         "sku-0054": 5,
1757:         "sku-0055": 22,
1758:         "sku-0056": 23,
1759:         "sku-0057": 13,
1760:         "sku-0058": 12,
1761:         "sku-0059": 19,
1762:         "sku-0060": 16,
1763:         "sku-0061": 19,
1764:         "sku-0062": 17,
1765:         "sku-0063": 12,
1766:         "sku-0064": 10,
1767:         "sku-0065": 5,
1768:         "sku-0066": 20,
1769:         "sku-0067": 4,
1770:         "sku-0068": 20,
1771:         "sku-0069": 11,
1772:         "sku-0070": 19,
1773:         "sku-0071": 17,
1774:         "sku-0072": 11,
1775:         "sku-0073": 6,
1776:         "sku-0074": 12,
1777:         "sku-0075": 9,
1778:         "sku-0076": 19,
1779:         "sku-0077": 24,
1780:         "sku-0078": 24,
1781:         "sku-0079": 12,
1782:         "sku-0080": 17,
1783:         "sku-0081": 23,
1784:         "sku-0082": 16,
1785:         "sku-0083": 20,
1786:         "sku-0084": 11,
1787:         "sku-0085": 14,
1788:         "sku-0086": 12,
1789:         "sku-0087": 22,
1790:         "sku-0088": 12,
1791:         "sku-0089": 24,
1792:         "sku-0090": 20,
1793:         "sku-0091": 24,
1794:         "sku-0092": 13,
1795:         "sku-0093": 21,
1796:         "sku-0094": 17,
1797:         "sku-0095": 23,
1798:         "sku-0096": 12,
1799:         "sku-0097": 22,
1800:         "sku-0098": 4,
1801:         "sku-0099": 14,
1802:         "sku-0100": 16,
1803:         "sku-0101": 15,
1804:         "sku-0102": 4,
1805:         "sku-0103": 22,
1806:         "sku-0104": 10,
1807:         "sku-0105": 7,
1808:         "sku-0106": 15,
1809:         "sku-0107": 17,
1810:         "sku-0108": 20,
1811:         "sku-0109": 14,
1812:         "sku-0110": 7,
1813:         "sku-0111": 15,
1814:         "sku-0112": 6,
1815:         "sku-0113": 19,
1816:         "sku-0114": 12,
1817:         "sku-0115": 18,
1818:         "sku-0116": 15,
1819:         "sku-0117": 23,
1820:         "sku-0118": 16,
1821:         "sku-0119": 23,
1822:         "sku-0120": 18,
1823:         "sku-0121": 12,
1824:         "sku-0122": 21,
1825:         "sku-0123": 24,
1826:         "sku-0124": 11,
1827:         "sku-0125": 23,
1828:         "sku-0126": 23,
1829:         "sku-0127": 14,
1830:         "sku-0128": 9,
1831:         "sku-0129": 10,
1832:         "sku-0130": 14,
1833:         "sku-0131": 5,
1834:         "sku-0132": 15,
1835:         "sku-0133": 6,
1836:         "sku-0134": 5,
1837:         "sku-0135": 14,
1838:         "sku-0136": 20,
1839:         "sku-0137": 21,
1840:         "sku-0138": 22,
1841:         "sku-0139": 12,
1842:         "sku-0140": 20,
1843:         "sku-0141": 24,
1844:         "sku-0142": 11,
1845:         "sku-0143": 13,
1846:         "sku-0144": 24,
1847:         "sku-0145": 6,
1848:         "sku-0146": 11,
1849:         "sku-0147": 24,
1850:         "sku-0148": 13,
1851:         "sku-0149": 14,
1852:         "sku-0150": 23,
1853:         "sku-0151": 8,
1854:         "sku-0152": 14,
1855:         "sku-0153": 7,
1856:         "sku-0154": 20,
1857:         "sku-0155": 8,
1858:         "sku-0156": 22,
1859:         "sku-0157": 12,
1860:         "sku-0158": 5,
1861:         "sku-0159": 13,
1862:         "sku-0160": 14,
1863:         "sku-0161": 10,
1864:         "sku-0162": 11,
1865:         "sku-0163": 10,
1866:         "sku-0164": 21,
1867:         "sku-0165": 18,
1868:         "sku-0166": 16,
1869:         "sku-0167": 10,
1870:         "sku-0168": 16,
1871:         "sku-0169": 18,
1872:         "sku-0170": 8,
1873:         "sku-0171": 12,
1874:         "sku-0172": 16,
1875:         "sku-0173": 12,
1876:         "sku-0174": 17,
1877:         "sku-0175": 7,
1878:         "sku-0176": 9,
1879:         "sku-0177": 16,
1880:         "sku-0178": 20,
1881:         "sku-0179": 19,
1882:         "sku-0180": 7,
1883:         "sku-0181": 24,
1884:         "sku-0182": 10,
1885:         "sku-0183": 9,
1886:         "sku-0184": 24,
1887:         "sku-0185": 5,
1888:         "sku-0186": 12,
1889:         "sku-0187": 23,
1890:         "sku-0188": 17,
1891:         "sku-0189": 19,
1892:         "sku-0190": 15,
1893:         "sku-0191": 14,
1894:         "sku-0192": 15,
1895:         "sku-0193": 15,
1896:         "sku-0194": 15,
1897:         "sku-0195": 9,
1898:         "sku-0196": 16,
1899:         "sku-0197": 22,
1900:         "sku-0198": 4,
1901:         "sku-0199": 12,
1902:         "sku-0200": 14,
1903:         "sku-0201": 13,
1904:         "sku-0202": 19,
1905:         "sku-0203": 9,
1906:         "sku-0204": 13,
1907:         "sku-0205": 7,
1908:         "sku-0206": 19,
1909:         "sku-0207": 23,
1910:         "sku-0208": 14,
1911:         "sku-0209": 8,
1912:         "sku-0210": 7,
1913:         "sku-0211": 13,
1914:         "sku-0212": 6,
1915:         "sku-0213": 9,
1916:         "sku-0214": 11,
1917:         "sku-0215": 6,
1918:         "sku-0216": 11,
1919:         "sku-0217": 11,
1920:         "sku-0218": 24,
1921:         "sku-0219": 4,
1922:         "sku-0220": 4,
1923:         "sku-0221": 14,
1924:         "sku-0222": 16,
1925:         "sku-0223": 20,
1926:         "sku-0224": 16,
1927:         "sku-0225": 7,
1928:         "sku-0226": 20,
1929:         "sku-0227": 8,
1930:         "sku-0228": 18,
1931:         "sku-0229": 5,
1932:         "sku-0230": 8,
1933:         "sku-0231": 16,
1934:         "sku-0232": 16,
1935:         "sku-0233": 19,
1936:         "sku-0234": 13,
1937:         "sku-0235": 16,
1938:         "sku-0236": 20,
1939:         "sku-0237": 16,
1940:         "sku-0238": 19,
1941:         "sku-0239": 18,
1942:         "sku-0240": 14,
1943:         "sku-0241": 11,
1944:         "sku-0242": 8,
1945:         "sku-0243": 4,
1946:         "sku-0244": 12,
1947:         "sku-0245": 9,
1948:         "sku-0246": 14,
1949:         "sku-0247": 7,
1950:         "sku-0248": 13,
1951:         "sku-0249": 24,
1952:         "sku-0250": 12,
1953:         "sku-0251": 14,
1954:         "sku-0252": 19,
1955:         "sku-0253": 20,
1956:         "sku-0254": 13,
1957:         "sku-0255": 12
1958:       },
1959:       "operations": [
1960:         {
1961:           "now": 0,
1962:           "op": "cancel",
1963:           "request_id": "request-0",
1964:           "reservation_id": "missing-0"
1965:         },
1966:         {
1967:           "items": {
1968:             "sku-0000": 4,
1969:             "sku-0003": 8,
1970:             "sku-0004": 3,
1971:             "sku-0006": 6,
1972:             "sku-0007": 8
1973:           },
1974:           "now": 1,
1975:           "op": "reserve",
1976:           "request_id": "request-1",
1977:           "reservation_id": "r-1",
1978:           "ttl": 100000
1979:         },
1980:         {
1981:           "items": {
1982:             "sku-0000": 5,
1983:             "sku-0001": 5,
1984:             "sku-0004": 9
1985:           },
1986:           "now": 2,
1987:           "op": "reserve",
1988:           "request_id": "request-2",
1989:           "reservation_id": "r-2",
1990:           "ttl": null
1991:         },
1992:         {
1993:           "now": 2,
1994:           "op": "cancel",
1995:           "request_id": "request-3",
1996:           "reservation_id": "missing-3"
1997:         },
1998:         {
1999:           "items": {
2000:             "sku-0050": 3,

(Showing lines 1-2000 of 7145. Use offset=2001 to continue.)
</content>
~~~~

</details>

<details><summary>Step 17 · read</summary>

**Input**

~~~~
{
  "filePath": "/workspace/README.txt"
}
~~~~

**Output**

~~~~
<path>/project/path>
<type>file</type>
<content>
1: Create solution.py from the supplied requirements. No implementation is provided.

(End of file - total 1 lines)
</content>
~~~~

</details>

<details><summary>Step 21 · edit</summary>

**Input**

~~~~
{
  "oldString": "import json\nimport re\nimport sys\n\n\nSTATUS_JSON = {\n    status: '{\"status\":\"' + status + '\"}'\n    for status in (\n        \"held\", \"rejected\", \"conflict\", \"confirmed\", \"cancelled\", \"missing\",\n        \"idempotency_conflict\",\n    )\n}\nencode_json = json.JSONEncoder(separators=(\",\", \":\")).encode\nASTRAL_UTF8 = re.compile(rb\"[\\xf0-\\xf4][\\x80-\\xbf]{3}(?:[\\xf0-\\xf4][\\x80-\\xbf]{3})*\")\n\n\ndef process_trace(trace):\n    \"\"\"Apply one request in place and return its result fragments and final state.\"\"\"\n    available = trace[\"initial\"]\n    reservations = {}\n    holds = {}\n    requests = {}\n    results = []\n\n    for operation in trace[\"operations\"]:\n        kind = operation[\"op\"]\n        if kind == \"available\":\n            quantity = available[operation[\"sku\"]]\n            results.append(f'{{\"available\":{quantity}}}')\n            continue\n\n        reservation_id = operation[\"reservation_id\"]\n        request_id = operation.get(\"request_id\")\n        if request_id is not None:\n            saved = requests.get(request_id)\n            if saved is not None:\n                first_command, result = saved\n                if (\n                    first_command[\"op\"] != kind\n                    or first_command[\"reservation_id\"] != reservation_id\n                    or (kind == \"reserve\" and first_command[\"items\"] != operation[\"items\"])\n                ):\n                    result = STATUS_JSON[\"idempotency_conflict\"]\n                results.append(result)\n                continue\n\n        if kind == \"reserve\":\n            if reservation_id in reservations:\n                status = \"conflict\"\n            else:\n                items = operation[\"items\"]\n                for sku, quantity in items.items():\n                    if available[sku] < quantity:\n                        status = \"rejected\"\n                        break\n                else:\n                    for sku, quantity in items.items():\n                        available[sku] -= quantity\n                    holds[reservation_id] = items\n                    status = \"held\"\n                reservations[reservation_id] = status\n        else:\n            status = reservations.get(reservation_id, \"missing\")\n            if status == \"held\":\n                items = holds.pop(reservation_id)\n                if kind == \"cancel\":\n                    for sku, quantity in items.items():\n                        available[sku] += quantity\n                    status = \"cancelled\"\n                else:\n                    status = \"confirmed\"\n                reservations[reservation_id] = status\n        result = STATUS_JSON[status]\n        if request_id is not None:\n            requests[request_id] = operation, result\n        results.append(result)\n\n    return results, available, reservations",
  "filePath": "/workspace/solution.py",
  "newString": "import heapq\nimport json\nimport re\nimport sys\n\n\nHEAPPOP = heapq.heappop\nHEAPPUSH = heapq.heappush\nSTATUS_JSON = {\n    status: '{\"status\":\"' + status + '\"}'\n    for status in (\n        \"held\", \"rejected\", \"conflict\", \"confirmed\", \"cancelled\", \"missing\",\n        \"idempotency_conflict\", \"expired\",\n    )\n}\nencode_json = json.JSONEncoder(separators=(\",\", \":\")).encode\nASTRAL_UTF8 = re.compile(rb\"[\\xf0-\\xf4][\\x80-\\xbf]{3}(?:[\\xf0-\\xf4][\\x80-\\xbf]{3})*\")\n\n\ndef process_trace(trace):\n    \"\"\"Apply one request in place and return its result fragments and final state.\"\"\"\n    available = trace[\"initial\"]\n    reservations = {}\n    holds = {}\n    deadlines = []\n    requests = {}\n    results = []\n\n    heappop = HEAPPOP\n    heappush = HEAPPUSH\n    status_json = STATUS_JSON\n    holds_pop = holds.pop\n    requests_get = requests.get\n    reservations_get = reservations.get\n    results_append = results.append\n\n    for operation in trace[\"operations\"]:\n        now = operation.get(\"now\", 0)\n        while deadlines and deadlines[0][0] <= now:\n            _, expired_id = heappop(deadlines)\n            items = holds_pop(expired_id, None)\n            if items is not None:\n                for sku, quantity in items.items():\n                    available[sku] += quantity\n                reservations[expired_id] = \"expired\"\n\n        kind = operation[\"op\"]\n        if kind == \"available\":\n            quantity = available[operation[\"sku\"]]\n            results_append(f'{{\"available\":{quantity}}}')\n            continue\n\n        reservation_id = operation[\"reservation_id\"]\n        request_id = operation.get(\"request_id\")\n        if request_id is not None:\n            saved = requests_get(request_id)\n            if saved is not None:\n                first_command, result = saved\n                if (\n                    first_command[\"op\"] != kind\n                    or first_command[\"reservation_id\"] != reservation_id\n                    or (\n                        kind == \"reserve\"\n                        and (\n                            first_command[\"items\"] != operation[\"items\"]\n                            or first_command.get(\"ttl\") != operation.get(\"ttl\")\n                        )\n                    )\n                ):\n                    result = status_json[\"idempotency_conflict\"]\n                results_append(result)\n                continue\n\n        if kind == \"reserve\":\n            if reservation_id in reservations:\n                status = \"conflict\"\n            else:\n                items = operation[\"items\"]\n                for sku, quantity in items.items():\n                    if available[sku] < quantity:\n                        status = \"rejected\"\n                        break\n                else:\n                    ttl = operation.get(\"ttl\")\n                    if ttl == 0:\n                        status = \"expired\"\n                    else:\n                        for sku, quantity in items.items():\n                            available[sku] -= quantity\n                        holds[reservation_id] = items\n                        if ttl is not None:\n                            heappush(deadlines, (now + ttl, reservation_id))\n                        status = \"held\"\n                reservations[reservation_id] = status\n        else:\n            status = reservations_get(reservation_id, \"missing\")\n            if status == \"held\":\n                items = holds_pop(reservation_id)\n                if kind == \"cancel\":\n                    for sku, quantity in items.items():\n                        available[sku] += quantity\n                    status = \"cancelled\"\n                else:\n                    status = \"confirmed\"\n                reservations[reservation_id] = status\n        result = status_json[status]\n        if request_id is not None:\n            requests[request_id] = operation, result\n        results_append(result)\n\n    return results, available, reservations"
}
~~~~

**Output**

~~~~
Edit applied successfully.
~~~~

</details>

<details><summary>Step 25 · edit</summary>

**Input**

~~~~
{
  "filePath": "/workspace/test_solution.py",
  "newString": "def reference(trace):\n    initial = trace[\"initial\"]\n    reservations = {}\n    requests = {}\n    results = []\n\n    def remaining(sku):\n        return initial[sku] - sum(\n            items.get(sku, 0)\n            for state, items, _ in reservations.values()\n            if state in (\"held\", \"confirmed\")\n        )\n\n    for operation in trace[\"operations\"]:\n        now = operation.get(\"now\", 0)\n        for key, (state, items, deadline) in list(reservations.items()):\n            if state == \"held\" and deadline is not None and deadline <= now:\n                reservations[key] = \"expired\", items, None\n\n        kind = operation[\"op\"]\n        if kind == \"available\":\n            results.append({\"available\": remaining(operation[\"sku\"])})\n            continue\n\n        reservation_id = operation[\"reservation_id\"]\n        if \"request_id\" in operation:\n            request_id = operation[\"request_id\"]\n            command = (\n                kind,\n                reservation_id,\n                tuple(sorted(operation.get(\"items\", {}).items())),\n                operation.get(\"ttl\") if kind == \"reserve\" else None,\n            )\n            if request_id in requests:\n                original, state = requests[request_id]\n                results.append({\"status\": state if command == original else \"idempotency_conflict\"})\n                continue\n        state, items, deadline = reservations.get(reservation_id, (\"missing\", {}, None))\n        if kind == \"reserve\":\n            if state == \"missing\":\n                items = operation[\"items\"]\n                enough_stock = all(remaining(sku) >= qty for sku, qty in items.items())\n                ttl = operation.get(\"ttl\")\n                if not enough_stock:\n                    state = \"rejected\"\n                    deadline = None\n                elif ttl == 0:\n                    state = \"expired\"\n                    deadline = None\n                else:\n                    state = \"held\"\n                    deadline = None if ttl is None else now + ttl\n                reservations[reservation_id] = state, items, deadline\n            else:\n                state = \"conflict\"\n        elif state == \"held\":\n            state = {\"cancel\": \"cancelled\", \"confirm\": \"confirmed\"}[kind]\n            reservations[reservation_id] = state, items, None\n        if \"request_id\" in operation:\n            requests[request_id] = command, state\n        results.append({\"status\": state})\n\n    return {\n        \"results\": results,\n        \"available\": {sku: remaining(sku) for sku in initial},\n        \"reservations\": {key: state for key, (state, _, _) in reservations.items()},\n    }",
  "oldString": "def reference(trace):\n    initial = trace[\"initial\"]\n    reservations = {}\n    requests = {}\n    results = []\n\n    def remaining(sku):\n        return initial[sku] - sum(\n            items.get(sku, 0)\n            for state, items in reservations.values()\n            if state in (\"held\", \"confirmed\")\n        )\n\n    for operation in trace[\"operations\"]:\n        kind = operation[\"op\"]\n        if kind == \"available\":\n            results.append({\"available\": remaining(operation[\"sku\"])})\n            continue\n\n        reservation_id = operation[\"reservation_id\"]\n        if \"request_id\" in operation:\n            request_id = operation[\"request_id\"]\n            command = (kind, reservation_id, tuple(sorted(operation.get(\"items\", {}).items())))\n            if request_id in requests:\n                original, state = requests[request_id]\n                results.append({\"status\": state if command == original else \"idempotency_conflict\"})\n                continue\n        state, items = reservations.get(reservation_id, (\"missing\", {}))\n        if kind == \"reserve\":\n            if state == \"missing\":\n                items = operation[\"items\"]\n                enough_stock = all(remaining(sku) >= qty for sku, qty in items.items())\n                state = \"held\" if enough_stock else \"rejected\"\n                reservations[reservation_id] = state, items\n            else:\n                state = \"conflict\"\n        elif state == \"held\":\n            state = {\"cancel\": \"cancelled\", \"confirm\": \"confirmed\"}[kind]\n            reservations[reservation_id] = state, items\n        if \"request_id\" in operation:\n            requests[request_id] = command, state\n        results.append({\"status\": state})\n\n    return {\n        \"results\": results,\n        \"available\": {sku: remaining(sku) for sku in initial},\n        \"reservations\": {key: state for key, (state, _) in reservations.items()},\n    }"
}
~~~~

**Output**

~~~~
Edit applied successfully.
~~~~

</details>

<details><summary>Step 29 · read</summary>

**Input**

~~~~
{
  "limit": 100,
  "offset": 100,
  "filePath": "/workspace/test_solution.py"
}
~~~~

**Output**

~~~~
<path>/project/path>
<type>file</type>
<content>
100:                 wire = json.dumps({"id": request_id, "input": trace}, ensure_ascii=False)
101: 
102:                 async def exchange():
103:                     process.stdin.write(wire.encode("utf-8", "backslashreplace") + b"\n")
104:                     await process.stdin.drain()
105:                     return await process.stdout.readline()
106: 
107:                 line = await asyncio.wait_for(exchange(), 5)
108:                 self.assertTrue(line.endswith(b"\n"))
109:                 self.assertTrue(
110:                     exact(json.loads(line), {"id": request_id, "output": expected}), index,
111:                 )
112:             process.stdin.close()
113:             self.assertEqual(await asyncio.wait_for(process.stdout.read(1), 5), b"")
114:             self.assertEqual(await asyncio.wait_for(process.wait(), 5), 0)
115:         finally:
116:             if process.returncode is None:
117:                 process.kill()
118:                 await process.wait()
119: 
120:     async def test_random_traces_against_reference(self):
121:         randomizer = random.Random(312)
122:         skus = ["", "箱📦", 'line\nbreak"\\', "x" * 128, "\ud800", "A", "B", "C"]
123:         reservation_ids = ["", "résumé", "\udfff", *map(str, range(90))]
124:         traces = []
125:         for trace_index in range(24):
126:             initial = {sku: randomizer.randrange(20) for sku in skus}
127:             operations = []
128:             keyed = []
129:             for _ in range(512):
130:                 if keyed and randomizer.randrange(5) == 0:
131:                     retry = dict(reversed(randomizer.choice(keyed).items()))
132:                     if retry["op"] == "reserve":
133:                         retry["items"] = dict(reversed(retry["items"].items()))
134:                     operations.append(retry)
135:                     continue
136:                 kind = randomizer.choice(["reserve", "reserve", "confirm", "cancel", "available"])
137:                 if kind == "available":
138:                     operation = {"op": kind, "sku": randomizer.choice(skus)}
139:                 else:
140:                     operation = {"op": kind, "reservation_id": randomizer.choice(reservation_ids)}
141:                     if kind == "reserve":
142:                         basket = randomizer.sample(skus, randomizer.randint(1, len(skus)))
143:                         operation["items"] = {sku: randomizer.randint(1, 8) for sku in basket}
144:                     if trace_index % 2 and randomizer.randrange(4) != 0:
145:                         operation["request_id"] = randomizer.choice(reservation_ids)
146:                         keyed.append(operation)
147:                 operations.append(operation)
148:             trace = {"initial": initial, "operations": operations}
149:             traces.append((trace, reference(trace)))
150:         await self.check_traces(traces)
151: 
152:     async def test_replays_original_respon[redacted session](self):
153:         initial = {"A": 3, "箱": 3}
154:         missing = {"op": "confirm", "reservation_id": "r", "request_id": "missing"}
155:         reserve = {
156:             "op": "reserve", "reservation_id": "r", "items": {"A": 2, "箱": 2},
157:             "request_id": "",
158:         }
159:         conflict = dict(reserve, request_id="conflict")
160:         rejected = dict(reserve, reservation_id="short", request_id="rejected")
161:         cancel = {"op": "cancel", "reservation_id": "r", "request_id": "cancel"}
162:         new_reserve = dict(reserve, reservation_id="new", request_id="cancel")
163:         operations = [
164:             missing, reserve, dict(reserve, items={"A": 1, "箱": 2}),
165:             dict(reserve, items={"箱": 2, "A": 2}), conflict, rejected,
166:             dict(missing, request_id=""), missing, cancel, reserve, conflict, rejected,
167:             new_reserve, cancel,
168:         ]
169:         statuses = [
170:             "missing", "held", "idempotency_conflict", "held", "conflict", "rejected",
171:             "idempotency_conflict",
172:             "missing", "cancelled", "held", "conflict", "rejected", "idempotency_conflict",
173:             "cancelled",
174:         ]
175:         await self.check_traces([
176:             (
177:                 {"initial": initial, "operations": operations},
178:                 {
179:                     "results": [{"status": state} for state in statuses],
180:                     "available": initial,
181:                     "reservations": {"r": "cancelled", "short": "rejected"},
182:                 },
183:             ),
184:             (
185:                 {"initial": initial, "operations": [new_reserve]},
186:                 {
187:                     "results": [{"status": "held"}],
188:                     "available": {"A": 1, "箱": 1},
189:                     "reservations": {"new": "held"},
190:                 },
191:             ),
192:         ])
193: 
194:     async def test_eight_item_basket_with_shortage_at_last_item(self):
195:         skus = [f"sku-{index}" for index in range(8)]
196:         initial = dict.fromkeys(skus, 4)
197:         basket = dict.fromkeys(skus, 3)
198:         operations = [
199:             {"op": "reserve", "reservation_id": "blocker", "items": {skus[-1]: 3}},

(Showing lines 100-199 of 253. Use offset=200 to continue.)
</content>
~~~~

</details>

### Step 33 · Gemini 4 Argon

~~~~
<end_of_image><end_of_image><end_of_image><end_of_image><end_of_image><end_of_image><end_of_image><end_of_image><end_of_image><end_of_image><end_of_image><end_of_image><end_of_image><end_of_image>
~~~~

