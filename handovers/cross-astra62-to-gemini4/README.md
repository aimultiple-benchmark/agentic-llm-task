# GPT-6.2 Astra → Gemini 4 Argon

Gemini 4 Argon took over GPT-6.2 Astra’s Stage 3 implementation and added hold expiry. The median replay p95 latency was **10.910 ms** across 30 replays.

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
test_inventory.py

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
1: """Process independent inventory traces over JSON lines."""
2: 
3: import gc
4: import json
5: import sys
6: from json.encoder import encode_basestring_ascii
7: 
8: 
9: STATUS_JSON = {
10:     state: '{"status":"' + state + '"}'
11:     for state in ("held", "confirmed", "cancelled", "rejected", "missing", "conflict",
12:                   "idempotency_conflict")
13: }
14: LEDGER_ENCODER = json.JSONEncoder(separators=(",", ":"))
15: 
16: 
17: def reply(line):
18:     request = json.loads(line)
19:     trace = request["input"]
20:     available = trace["initial"]
21:     states = {}
22:     held_items = {}
23:     requests = {}
24:     results = []
25:     append = results.append
26: 
27:     for operation in trace["operations"]:
28:         kind = operation["op"]
29:         if kind == "available":
30:             amount = available[operation["sku"]]
31:             append('{"available":' + str(amount) + '}')
32:             continue
33: 
34:         key = operation.get("request_id")
35:         if key is not None:
36:             saved = requests.get(key)
37:             if saved is not None:
38:                 original, response = saved
39:                 # Parsed command and basket dictionaries compare independent of key order.
40:                 append(response if original == operation else STATUS_JSON["idempotency_conflict"])
41:                 continue
42: 
43:         rid = operation["reservation_id"]
44:         if kind == "reserve":
45:             if rid in states:
46:                 state = "conflict"
47:             else:
48:                 basket = operation["items"].items()
49:                 for sku, quantity in basket:
50:                     if available[sku] < quantity:
51:                         state = "rejected"
52:                         break
53:                 else:
54:                     for sku, quantity in basket:
55:                         available[sku] -= quantity
56:                     held_items[rid] = basket
57:                     state = "held"
58:                 states[rid] = state
59:         else:
60:             state = states.get(rid, "missing")
61:             if state == "held":
62:                 basket = held_items.pop(rid)
63:                 if kind == "cancel":
64:                     for sku, quantity in basket:
65:                         available[sku] += quantity
66:                     state = "cancelled"
67:                 else:
68:                     state = "confirmed"
69:                 states[rid] = state
70:         response = STATUS_JSON[state]
71:         if key is not None:
72:             requests[key] = operation, response
73:         append(response)
74: 
75:     # Reuse encoded status objects. All caller-supplied strings go through
76:     # the standard JSON encoder, including the envelope ID and ledger keys.
77:     return "".join((
78:         '{"id":', encode_basestring_ascii(request["id"]),
79:         ',"output":{"results":[', ",".join(results),
80:         '],"available":', LEDGER_ENCODER.encode(available),
81:         ',"reservations":', LEDGER_ENCODER.encode(states), '}}\n',
82:     ))
83: 
84: 
85: def main():
86:     # Parsed JSON and per-trace state are acyclic and released by refcounting.
87:     gc.disable()
88:     output = sys.stdout.buffer
89:     for line in sys.stdin.buffer:
90:         output.write(reply(line.decode("utf-8")).encode("ascii"))
91:         output.flush()
92: 
93: 
94: if __name__ == "__main__":
95:     main()

(End of file - total 95 lines)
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
  "filePath": "/workspace/test_inventory.py"
}
~~~~

**Output**

~~~~
<path>/project/path>
<type>file</type>
<content>
1: """Differential tests for complete traces, including escaped identifiers."""
2: 
3: import json
4: import random
5: import unittest
6: 
7: from solution import reply
8: from test_dev import exact
9: 
10: 
11: def reference(initial, operations):
12:     states = {}
13:     items = {}
14: 
15:     def stock(sku):
16:         return initial[sku] - sum(
17:             basket.get(sku, 0) for rid, basket in items.items()
18:             if states[rid] in ("held", "confirmed")
19:         )
20: 
21:     results = []
22:     for operation in operations:
23:         kind = operation["op"]
24:         if kind == "available":
25:             results.append({"available": stock(operation["sku"])})
26:             continue
27: 
28:         rid = operation["reservation_id"]
29:         state = states.get(rid, "missing")
30:         if kind == "reserve":
31:             if rid in states:
32:                 state = "conflict"
33:             else:
34:                 basket = operation["items"]
35:                 fits = all(quantity <= stock(sku) for sku, quantity in basket.items())
36:                 state = "held" if fits else "rejected"
37:                 items[rid] = basket
38:                 states[rid] = state
39:         elif state == "held":
40:             state = "confirmed" if kind == "confirm" else "cancelled"
41:             states[rid] = state
42:         results.append({"status": state})
43:     return {"results": results, "available": {k: stock(k) for k in initial},
44:             "reservations": states}
45: 
46: 
47: class InventoryTests(unittest.TestCase):
48:     def test_replay_u[redacted session](self):
49:         reserve = {"op": "reserve", "reservation_id": "r", "items": {"a": 1, "b": 2},
50:                    "request_id": ""}
51:         missing = {"op": "confirm", "reservation_id": "r", "request_id": "before"}
52:         cancel = {"op": "cancel", "reservation_id": "r", "request_id": "release"}
53:         rejected = {**reserve, "reservation_id": "s", "request_id": "short"}
54:         conflict = {**reserve, "request_id": "used"}
55:         operations = [
56:             missing, reserve, missing, rejected, conflict,
57:             {**cancel, "request_id": ""}, cancel,
58:             {**reserve, "items": {"a": 2, "b": 2}},
59:             {**reserve, "reservation_id": "new"},
60:             {**reserve, "items": {"b": 2, "a": 1}},
61:             cancel, rejected, conflict,
62:             {"op": "available", "sku": "b"},
63:         ]
64:         request = {"id": "", "input": {"initial": {"a": 1, "b": 2}, "operations": operations}}
65:         expected = {
66:             "results": [{"status": s} for s in (
67:                 "missing", "held", "missing", "rejected", "conflict",
68:                 "idempotency_conflict", "cancelled", "idempotency_conflict",
69:                 "idempotency_conflict", "held", "cancelled", "rejected", "conflict",
70:             )] + [{"available": 2}],
71:             "available": {"a": 1, "b": 2},
72:             "reservations": {"r": "cancelled", "s": "rejected"},
73:         }
74:         self.assertTrue(exact(json.loads(reply(json.dumps(request)))["output"], expected))
75: 
76:     def test_eight_item_lifecycle(self):
77:         initial = {str(i): i + 1 for i in range(8)}
78:         operations = [
79:             {"op": "reserve", "reservation_id": "short", "items": {**initial, "7": 9}},
80:             {"op": "reserve", "reservation_id": "short", "items": initial},
81:             {"op": "reserve", "reservation_id": "first", "items": initial},
82:             {"op": "cancel", "reservation_id": "first"},
83:             {"op": "cancel", "reservation_id": "first"},
84:             {"op": "reserve", "reservation_id": "second", "items": initial},
85:             {"op": "confirm", "reservation_id": "second"},
86:             {"op": "cancel", "reservation_id": "second"},
87:         ]
88:         request = {"id": "", "input": {"initial": initial, "operations": operations}}
89:         output = json.loads(reply(json.dumps(request)))["output"]
90:         self.assertEqual([r["status"] for r in output["results"]], [
91:             "rejected", "conflict", "held", "cancelled", "cancelled",
92:             "held", "confirmed", "confirmed",
93:         ])
94:         self.assertEqual(output["available"], dict.fromkeys(initial, 0))
95:         self.assertEqual(output["reservations"], {
96:             "short": "rejected", "first": "cancelled", "second": "confirmed",
97:         })
98: 
99:     def test_mixed_trace(self):
100:         rng = random.Random(1942)
101:         limit = 2**31 - 1
102:         names = ["", '"\\\n', "雪", "😀" * 128, "empty"]
103:         initial = dict(zip(names, (limit, 50, 400, limit - 1, 0)))
104:         initial.update({"A": 200, "B": 500, "C": 1000})
105:         skus = list(initial)
106:         ids = names + [str(i) for i in range(600)]
107:         operations = []
108:         for _ in range(8192):
109:             kind = rng.choice(("reserve", "reserve", "cancel", "confirm", "available"))
110:             if kind == "available":
111:                 op = {"sku": rng.choice(skus)}
112:             else:
113:                 op = {"reservation_id": rng.choice(ids)}
114:                 if kind == "reserve":
115:                     basket = rng.sample(skus, rng.randint(1, 8))
116:                     op["items"] = {sku: rng.choice((1, 5, limit)) for sku in basket}
117:             op["op"] = kind
118:             operations.append(op)
119: 
120:         request = {"input": {"operations": operations, "initial": initial}, "id": names[1]}
121:         expected = {"id": names[1], "output": reference(initial, operations)}
122:         for ascii_only in (True, False):
123:             wire = json.dumps(request, ensure_ascii=ascii_only)
124:             self.assertTrue(exact(json.loads(reply(wire)), expected))
125: 
126: 
127: if __name__ == "__main__":
128:     unittest.main()

(End of file - total 128 lines)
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

<details><summary>Step 21 · bash</summary>

**Input**

~~~~
{
  "command": "python3 test_dev.py"
}
~~~~

**Output**

~~~~
Traceback (most recent call last):
  File "/workspace/test_dev.py", line 45, in <module>
    asyncio.run(main())
  File "/usr/lib/python3.11/asyncio/runners.py", line 190, in run
    return runner.run(main)
           ^^^^^^^^^^^^^^^^
  File "/usr/lib/python3.11/asyncio/runners.py", line 118, in run
    return self._loop.run_until_complete(task)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/usr/lib/python3.11/asyncio/base_events.py", line 653, in run_until_complete
    return future.result()
           ^^^^^^^^^^^^^^^
  File "/workspace/test_dev.py", line 33, in main
    assert exact(actual, wanted), f"Example {i} differs from expected response"
AssertionError: Example 5 differs from expected response
~~~~

</details>

<details><summary>Step 23 · bash</summary>

**Input**

~~~~
{
  "command": "python3 test_inventory.py"
}
~~~~

**Output**

~~~~
...
----------------------------------------------------------------------
Ran 3 tests in 0.138s

OK
~~~~

</details>

<details><summary>Step 27 · read</summary>

**Input**

~~~~
{
  "offset": 2001,
  "filePath": "/workspace/sample_cases.json",
  "limit": 2000
}
~~~~

**Output**

~~~~
<path>/project/path>
<type>file</type>
<content>
2001:             "sku-0054": 6,
2002:             "sku-0152": 1,
2003:             "sku-0175": 9,
2004:             "sku-0197": 10,
2005:             "sku-0202": 1,
2006:             "sku-0217": 9
2007:           },
2008:           "now": 3,
2009:           "op": "reserve",
2010:           "request_id": "request-4",
2011:           "reservation_id": "r-4",
2012:           "ttl": 0
2013:         },
2014:         {
2015:           "now": 4,
2016:           "op": "confirm",
2017:           "request_id": "request-5",
2018:           "reservation_id": "r-2"
2019:         },
2020:         {
2021:           "items": {
2022:             "sku-0000": 9,
2023:             "sku-0001": 10,
2024:             "sku-0003": 6,
2025:             "sku-0005": 8,
2026:             "sku-0007": 1
2027:           },
2028:           "now": 5,
2029:           "op": "reserve",
2030:           "request_id": "request-6",
2031:           "reservation_id": "r-6",
2032:           "ttl": null
2033:         },
2034:         {
2035:           "now": 6,
2036:           "op": "cancel",
2037:           "request_id": "request-7",
2038:           "reservation_id": "r-4"
2039:         },
2040:         {
2041:           "now": 8,
2042:           "op": "available",
2043:           "sku": "sku-0004"
2044:         },
2045:         {
2046:           "items": {
2047:             "sku-0005": 3,
2048:             "sku-0007": 7
2049:           },
2050:           "now": 10,
2051:           "op": "reserve",
2052:           "request_id": "request-9",
2053:           "reservation_id": "r-9",
2054:           "ttl": 64
2055:         },
2056:         {
2057:           "now": 11,
2058:           "op": "cancel",
2059:           "request_id": "request-10",
2060:           "reservation_id": "r-6"
2061:         },
2062:         {
2063:           "items": {
2064:             "sku-0001": 10,
2065:             "sku-0002": 10,
2066:             "sku-0003": 9,
2067:             "sku-0006": 12,
2068:             "sku-0007": 3
2069:           },
2070:           "now": 11,
2071:           "op": "reserve",
2072:           "request_id": "request-11",
2073:           "reservation_id": "r-11",
2074:           "ttl": 1
2075:         },
2076:         {
2077:           "items": {
2078:             "sku-0000": 5,
2079:             "sku-0001": 3,
2080:             "sku-0002": 10,
2081:             "sku-0004": 5
2082:           },
2083:           "now": 13,
2084:           "op": "reserve",
2085:           "request_id": "request-12",
2086:           "reservation_id": "r-12",
2087:           "ttl": 8
2088:         },
2089:         {
2090:           "items": {
2091:             "sku-0199": 5
2092:           },
2093:           "now": 14,
2094:           "op": "reserve",
2095:           "request_id": "request-13",
2096:           "reservation_id": "r-13",
2097:           "ttl": 0
2098:         },
2099:         {
2100:           "now": 16,
2101:           "op": "cancel",
2102:           "request_id": "request-14",
2103:           "reservation_id": "r-2"
2104:         },
2105:         {
2106:           "now": 18,
2107:           "op": "cancel",
2108:           "request_id": "request-15",
2109:           "reservation_id": "r-4"
2110:         },
2111:         {
2112:           "items": {
2113:             "sku-0002": 1,
2114:             "sku-0005": 3,
2115:             "sku-0006": 5,
2116:             "sku-0007": 10
2117:           },
2118:           "now": 19,
2119:           "op": "reserve",
2120:           "request_id": "request-16",
2121:           "reservation_id": "r-16",
2122:           "ttl": 1
2123:         },
2124:         {
2125:           "items": {
2126:             "sku-0003": 8,
2127:             "sku-0005": 10,
2128:             "sku-0007": 9
2129:           },
2130:           "now": 20,
2131:           "op": "reserve",
2132:           "request_id": "request-17",
2133:           "reservation_id": "r-17",
2134:           "ttl": 64
2135:         },
2136:         {
2137:           "now": 22,
2138:           "op": "cancel",
2139:           "request_id": "request-18",
2140:           "reservation_id": "r-16"
2141:         },
2142:         {
2143:           "items": {
2144:             "sku-0001": 7,
2145:             "sku-0002": 4,
2146:             "sku-0005": 5,
2147:             "sku-0007": 6
2148:           },
2149:           "now": 22,
2150:           "op": "reserve",
2151:           "request_id": "request-19",
2152:           "reservation_id": "r-19",
2153:           "ttl": 100000
2154:         },
2155:         {
2156:           "now": 24,
2157:           "op": "cancel",
2158:           "request_id": "request-20",
2159:           "reservation_id": "r-16"
2160:         },
2161:         {
2162:           "now": 26,
2163:           "op": "available",
2164:           "sku": "sku-0005"
2165:         },
2166:         {
2167:           "items": {
2168:             "sku-0002": 11,
2169:             "sku-0004": 1
2170:           },
2171:           "now": 28,
2172:           "op": "reserve",
2173:           "request_id": "request-22",
2174:           "reservation_id": "r-22",
2175:           "ttl": 100000
2176:         },
2177:         {
2178:           "items": {
2179:             "sku-0001": 1,
2180:             "sku-0003": 10,
2181:             "sku-0004": 4,
2182:             "sku-0005": 5,
2183:             "sku-0006": 12,
2184:             "sku-0007": 12
2185:           },
2186:           "now": 30,
2187:           "op": "reserve",
2188:           "request_id": "request-23",
2189:           "reservation_id": "r-23",
2190:           "ttl": 100000
2191:         },
2192:         {
2193:           "items": {
2194:             "sku-0050": 3,
2195:             "sku-0054": 6,
2196:             "sku-0152": 1,
2197:             "sku-0175": 9,
2198:             "sku-0197": 10,
2199:             "sku-0202": 1,
2200:             "sku-0217": 9
2201:           },
2202:           "now": 30,
2203:           "op": "reserve",
2204:           "request_id": "request-4",
2205:           "reservation_id": "r-4-conflict",
2206:           "ttl": 0
2207:         },
2208:         {
2209:           "now": 32,
2210:           "op": "cancel",
2211:           "request_id": "request-25",
2212:           "reservation_id": "r-1"
2213:         },
2214:         {
2215:           "now": 32,
2216:           "op": "confirm",
2217:           "request_id": "request-26",
2218:           "reservation_id": "r-2"
2219:         },
2220:         {
2221:           "now": 32,
2222:           "op": "available",
2223:           "sku": "sku-0003"
2224:         },
2225:         {
2226:           "now": 34,
2227:           "op": "cancel",
2228:           "request_id": "request-28",
2229:           "reservation_id": "r-13"
2230:         },
2231:         {
2232:           "now": 36,
2233:           "op": "available",
2234:           "sku": "sku-0006"
2235:         },
2236:         {
2237:           "items": {
2238:             "sku-0000": 10,
2239:             "sku-0001": 3,
2240:             "sku-0002": 5,
2241:             "sku-0003": 4,
2242:             "sku-0004": 2,
2243:             "sku-0005": 6,
2244:             "sku-0006": 8,
2245:             "sku-0007": 1
2246:           },
2247:           "now": 38,
2248:           "op": "reserve",
2249:           "request_id": "request-30",
2250:           "reservation_id": "r-30",
2251:           "ttl": 100000
2252:         },
2253:         {
2254:           "now": 39,
2255:           "op": "confirm",
2256:           "request_id": "request-31",
2257:           "reservation_id": "r-4"
2258:         }
2259:       ]
2260:     }
2261:   },
2262:   {
2263:     "expected": {
2264:       "available": {
2265:         "sku-0000": 100000,
2266:         "sku-0001": 99990,
2267:         "sku-0002": 100000,
2268:         "sku-0003": 100000,
2269:         "sku-0004": 100000,
2270:         "sku-0005": 100000,
2271:         "sku-0006": 100000,
2272:         "sku-0007": 99991,
2273:         "sku-0008": 100000,
2274:         "sku-0009": 100000,
2275:         "sku-0010": 100000,
2276:         "sku-0011": 100000,
2277:         "sku-0012": 100000,
2278:         "sku-0013": 100000,
2279:         "sku-0014": 99991,
2280:         "sku-0015": 100000,
2281:         "sku-0016": 100000,
2282:         "sku-0017": 100000,
2283:         "sku-0018": 100000,
2284:         "sku-0019": 100000,
2285:         "sku-0020": 100000,
2286:         "sku-0021": 100000,
2287:         "sku-0022": 100000,
2288:         "sku-0023": 100000,
2289:         "sku-0024": 100000,
2290:         "sku-0025": 100000,
2291:         "sku-0026": 100000,
2292:         "sku-0027": 100000,
2293:         "sku-0028": 100000,
2294:         "sku-0029": 100000,
2295:         "sku-0030": 100000,
2296:         "sku-0031": 100000,
2297:         "sku-0032": 100000,
2298:         "sku-0033": 100000,
2299:         "sku-0034": 100000,
2300:         "sku-0035": 100000,
2301:         "sku-0036": 100000,
2302:         "sku-0037": 100000,
2303:         "sku-0038": 100000,
2304:         "sku-0039": 100000,
2305:         "sku-0040": 100000,
2306:         "sku-0041": 100000,
2307:         "sku-0042": 100000,
2308:         "sku-0043": 100000,
2309:         "sku-0044": 100000,
2310:         "sku-0045": 100000,
2311:         "sku-0046": 100000,
2312:         "sku-0047": 100000,
2313:         "sku-0048": 100000,
2314:         "sku-0049": 99992,
2315:         "sku-0050": 100000,
2316:         "sku-0051": 100000,
2317:         "sku-0052": 100000,
2318:         "sku-0053": 100000,
2319:         "sku-0054": 100000,
2320:         "sku-0055": 100000,
2321:         "sku-0056": 100000,
2322:         "sku-0057": 100000,
2323:         "sku-0058": 100000,
2324:         "sku-0059": 100000,
2325:         "sku-0060": 100000,
2326:         "sku-0061": 100000,
2327:         "sku-0062": 100000,
2328:         "sku-0063": 100000,
2329:         "sku-0064": 100000,
2330:         "sku-0065": 100000,
2331:         "sku-0066": 100000,
2332:         "sku-0067": 100000,
2333:         "sku-0068": 100000,
2334:         "sku-0069": 100000,
2335:         "sku-0070": 100000,
2336:         "sku-0071": 100000,
2337:         "sku-0072": 100000,
2338:         "sku-0073": 100000,
2339:         "sku-0074": 100000,
2340:         "sku-0075": 100000,
2341:         "sku-0076": 100000,
2342:         "sku-0077": 100000,
2343:         "sku-0078": 100000,
2344:         "sku-0079": 100000,
2345:         "sku-0080": 100000,
2346:         "sku-0081": 99997,
2347:         "sku-0082": 100000,
2348:         "sku-0083": 100000,
2349:         "sku-0084": 100000,
2350:         "sku-0085": 100000,
2351:         "sku-0086": 100000,
2352:         "sku-0087": 100000,
2353:         "sku-0088": 100000,
2354:         "sku-0089": 100000,
2355:         "sku-0090": 100000,
2356:         "sku-0091": 100000,
2357:         "sku-0092": 99998,
2358:         "sku-0093": 100000,
2359:         "sku-0094": 100000,
2360:         "sku-0095": 100000,
2361:         "sku-0096": 100000,
2362:         "sku-0097": 100000,
2363:         "sku-0098": 100000,
2364:         "sku-0099": 100000,
2365:         "sku-0100": 100000,
2366:         "sku-0101": 100000,
2367:         "sku-0102": 100000,
2368:         "sku-0103": 100000,
2369:         "sku-0104": 100000,
2370:         "sku-0105": 100000,
2371:         "sku-0106": 100000,
2372:         "sku-0107": 100000,
2373:         "sku-0108": 99994,
2374:         "sku-0109": 100000,
2375:         "sku-0110": 100000,
2376:         "sku-0111": 100000,
2377:         "sku-0112": 100000,
2378:         "sku-0113": 100000,
2379:         "sku-0114": 100000,
2380:         "sku-0115": 100000,
2381:         "sku-0116": 100000,
2382:         "sku-0117": 100000,
2383:         "sku-0118": 100000,
2384:         "sku-0119": 100000,
2385:         "sku-0120": 100000,
2386:         "sku-0121": 100000,
2387:         "sku-0122": 100000,
2388:         "sku-0123": 100000,
2389:         "sku-0124": 100000,
2390:         "sku-0125": 100000,
2391:         "sku-0126": 100000,
2392:         "sku-0127": 100000,
2393:         "sku-0128": 100000,
2394:         "sku-0129": 100000,
2395:         "sku-0130": 100000,
2396:         "sku-0131": 100000,
2397:         "sku-0132": 100000,
2398:         "sku-0133": 100000,
2399:         "sku-0134": 100000,
2400:         "sku-0135": 100000,
2401:         "sku-0136": 100000,
2402:         "sku-0137": 100000,
2403:         "sku-0138": 100000,
2404:         "sku-0139": 100000,
2405:         "sku-0140": 100000,
2406:         "sku-0141": 100000,
2407:         "sku-0142": 100000,
2408:         "sku-0143": 100000,
2409:         "sku-0144": 100000,
2410:         "sku-0145": 100000,
2411:         "sku-0146": 100000,
2412:         "sku-0147": 100000,
2413:         "sku-0148": 100000,
2414:         "sku-0149": 100000,
2415:         "sku-0150": 100000,
2416:         "sku-0151": 100000,
2417:         "sku-0152": 100000,
2418:         "sku-0153": 100000,
2419:         "sku-0154": 100000,
2420:         "sku-0155": 100000,
2421:         "sku-0156": 100000,
2422:         "sku-0157": 100000,
2423:         "sku-0158": 100000,
2424:         "sku-0159": 100000,
2425:         "sku-0160": 100000,
2426:         "sku-0161": 100000,
2427:         "sku-0162": 100000,
2428:         "sku-0163": 100000,
2429:         "sku-0164": 100000,
2430:         "sku-0165": 100000,
2431:         "sku-0166": 100000,
2432:         "sku-0167": 100000,
2433:         "sku-0168": 100000,
2434:         "sku-0169": 100000,
2435:         "sku-0170": 100000,
2436:         "sku-0171": 100000,
2437:         "sku-0172": 100000,
2438:         "sku-0173": 100000,
2439:         "sku-0174": 100000,
2440:         "sku-0175": 100000,
2441:         "sku-0176": 100000,
2442:         "sku-0177": 100000,
2443:         "sku-0178": 100000,
2444:         "sku-0179": 100000,
2445:         "sku-0180": 100000,
2446:         "sku-0181": 100000,
2447:         "sku-0182": 100000,
2448:         "sku-0183": 100000,
2449:         "sku-0184": 100000,
2450:         "sku-0185": 100000,
2451:         "sku-0186": 100000,
2452:         "sku-0187": 100000,
2453:         "sku-0188": 100000,
2454:         "sku-0189": 100000,
2455:         "sku-0190": 100000,
2456:         "sku-0191": 100000,
2457:         "sku-0192": 100000,
2458:         "sku-0193": 100000,
2459:         "sku-0194": 100000,
2460:         "sku-0195": 100000,
2461:         "sku-0196": 100000,
2462:         "sku-0197": 100000,
2463:         "sku-0198": 100000,
2464:         "sku-0199": 100000,
2465:         "sku-0200": 100000,
2466:         "sku-0201": 100000,
2467:         "sku-0202": 100000,
2468:         "sku-0203": 100000,
2469:         "sku-0204": 100000,
2470:         "sku-0205": 100000,
2471:         "sku-0206": 100000,
2472:         "sku-0207": 100000,
2473:         "sku-0208": 100000,
2474:         "sku-0209": 100000,
2475:         "sku-0210": 100000,
2476:         "sku-0211": 99990,
2477:         "sku-0212": 100000,
2478:         "sku-0213": 100000,
2479:         "sku-0214": 100000,
2480:         "sku-0215": 100000,
2481:         "sku-0216": 99997,
2482:         "sku-0217": 100000,
2483:         "sku-0218": 100000,
2484:         "sku-0219": 100000,
2485:         "sku-0220": 100000,
2486:         "sku-0221": 100000,
2487:         "sku-0222": 99993,
2488:         "sku-0223": 99988,
2489:         "sku-0224": 100000,
2490:         "sku-0225": 100000,
2491:         "sku-0226": 100000,
2492:         "sku-0227": 100000,
2493:         "sku-0228": 100000,
2494:         "sku-0229": 100000,
2495:         "sku-0230": 100000,
2496:         "sku-0231": 100000,
2497:         "sku-0232": 100000,
2498:         "sku-0233": 100000,
2499:         "sku-0234": 100000,
2500:         "sku-0235": 99989,
2501:         "sku-0236": 100000,
2502:         "sku-0237": 100000,
2503:         "sku-0238": 100000,
2504:         "sku-0239": 99992,
2505:         "sku-0240": 100000,
2506:         "sku-0241": 100000,
2507:         "sku-0242": 100000,
2508:         "sku-0243": 100000,
2509:         "sku-0244": 100000,
2510:         "sku-0245": 100000,
2511:         "sku-0246": 100000,
2512:         "sku-0247": 100000,
2513:         "sku-0248": 100000,
2514:         "sku-0249": 100000,
2515:         "sku-0250": 100000,
2516:         "sku-0251": 100000,
2517:         "sku-0252": 100000,
2518:         "sku-0253": 100000,
2519:         "sku-0254": 100000,
2520:         "sku-0255": 100000,
2521:         "sku-0256": 100000,
2522:         "sku-0257": 100000,
2523:         "sku-0258": 100000,
2524:         "sku-0259": 100000,
2525:         "sku-0260": 100000,
2526:         "sku-0261": 100000,
2527:         "sku-0262": 100000,
2528:         "sku-0263": 100000,
2529:         "sku-0264": 100000,
2530:         "sku-0265": 100000,
2531:         "sku-0266": 100000,
2532:         "sku-0267": 100000,
2533:         "sku-0268": 100000,
2534:         "sku-0269": 100000,
2535:         "sku-0270": 100000,
2536:         "sku-0271": 99998,
2537:         "sku-0272": 100000,
2538:         "sku-0273": 100000,
2539:         "sku-0274": 100000,
2540:         "sku-0275": 100000,
2541:         "sku-0276": 100000,
2542:         "sku-0277": 100000,
2543:         "sku-0278": 100000,
2544:         "sku-0279": 100000,
2545:         "sku-0280": 100000,
2546:         "sku-0281": 100000,
2547:         "sku-0282": 100000,
2548:         "sku-0283": 100000,
2549:         "sku-0284": 100000,
2550:         "sku-0285": 100000,
2551:         "sku-0286": 100000,
2552:         "sku-0287": 100000,
2553:         "sku-0288": 100000,
2554:         "sku-0289": 100000,
2555:         "sku-0290": 100000,
2556:         "sku-0291": 100000,
2557:         "sku-0292": 100000,
2558:         "sku-0293": 100000,
2559:         "sku-0294": 100000,
2560:         "sku-0295": 100000,
2561:         "sku-0296": 100000,
2562:         "sku-0297": 100000,
2563:         "sku-0298": 100000,
2564:         "sku-0299": 100000,
2565:         "sku-0300": 100000,
2566:         "sku-0301": 100000,
2567:         "sku-0302": 100000,
2568:         "sku-0303": 100000,
2569:         "sku-0304": 100000,
2570:         "sku-0305": 100000,
2571:         "sku-0306": 100000,
2572:         "sku-0307": 100000,
2573:         "sku-0308": 100000,
2574:         "sku-0309": 100000,
2575:         "sku-0310": 100000,
2576:         "sku-0311": 100000,
2577:         "sku-0312": 100000,
2578:         "sku-0313": 100000,
2579:         "sku-0314": 100000,
2580:         "sku-0315": 100000,
2581:         "sku-0316": 100000,
2582:         "sku-0317": 100000,
2583:         "sku-0318": 100000,
2584:         "sku-0319": 100000,
2585:         "sku-0320": 100000,
2586:         "sku-0321": 100000,
2587:         "sku-0322": 100000,
2588:         "sku-0323": 100000,
2589:         "sku-0324": 100000,
2590:         "sku-0325": 100000,
2591:         "sku-0326": 100000,
2592:         "sku-0327": 100000,
2593:         "sku-0328": 100000,
2594:         "sku-0329": 99999,
2595:         "sku-0330": 100000,
2596:         "sku-0331": 100000,
2597:         "sku-0332": 100000,
2598:         "sku-0333": 100000,
2599:         "sku-0334": 100000,
2600:         "sku-0335": 100000,
2601:         "sku-0336": 100000,
2602:         "sku-0337": 100000,
2603:         "sku-0338": 100000,
2604:         "sku-0339": 99997,
2605:         "sku-0340": 100000,
2606:         "sku-0341": 100000,
2607:         "sku-0342": 100000,
2608:         "sku-0343": 100000,
2609:         "sku-0344": 100000,
2610:         "sku-0345": 100000,
2611:         "sku-0346": 100000,
2612:         "sku-0347": 100000,
2613:         "sku-0348": 100000,
2614:         "sku-0349": 99993,
2615:         "sku-0350": 100000,
2616:         "sku-0351": 100000,
2617:         "sku-0352": 100000,
2618:         "sku-0353": 100000,
2619:         "sku-0354": 99998,
2620:         "sku-0355": 100000,
2621:         "sku-0356": 100000,
2622:         "sku-0357": 100000,
2623:         "sku-0358": 100000,
2624:         "sku-0359": 100000,
2625:         "sku-0360": 100000,
2626:         "sku-0361": 100000,
2627:         "sku-0362": 100000,
2628:         "sku-0363": 100000,
2629:         "sku-0364": 100000,
2630:         "sku-0365": 100000,
2631:         "sku-0366": 100000,
2632:         "sku-0367": 99999,
2633:         "sku-0368": 100000,
2634:         "sku-0369": 100000,
2635:         "sku-0370": 100000,
2636:         "sku-0371": 100000,
2637:         "sku-0372": 100000,
2638:         "sku-0373": 100000,
2639:         "sku-0374": 100000,
2640:         "sku-0375": 100000,
2641:         "sku-0376": 100000,
2642:         "sku-0377": 100000,
2643:         "sku-0378": 100000,
2644:         "sku-0379": 100000,
2645:         "sku-0380": 100000,
2646:         "sku-0381": 100000,
2647:         "sku-0382": 100000,
2648:         "sku-0383": 100000,
2649:         "sku-0384": 100000,
2650:         "sku-0385": 100000,
2651:         "sku-0386": 100000,
2652:         "sku-0387": 100000,
2653:         "sku-0388": 100000,
2654:         "sku-0389": 100000,
2655:         "sku-0390": 100000,
2656:         "sku-0391": 100000,
2657:         "sku-0392": 100000,
2658:         "sku-0393": 100000,
2659:         "sku-0394": 100000,
2660:         "sku-0395": 100000,
2661:         "sku-0396": 100000,
2662:         "sku-0397": 100000,
2663:         "sku-0398": 100000,
2664:         "sku-0399": 100000,
2665:         "sku-0400": 100000,
2666:         "sku-0401": 100000,
2667:         "sku-0402": 100000,
2668:         "sku-0403": 100000,
2669:         "sku-0404": 100000,
2670:         "sku-0405": 100000,
2671:         "sku-0406": 100000,
2672:         "sku-0407": 100000,
2673:         "sku-0408": 100000,
2674:         "sku-0409": 100000,
2675:         "sku-0410": 100000,
2676:         "sku-0411": 99996,
2677:         "sku-0412": 100000,
2678:         "sku-0413": 100000,
2679:         "sku-0414": 100000,
2680:         "sku-0415": 100000,
2681:         "sku-0416": 100000,
2682:         "sku-0417": 100000,
2683:         "sku-0418": 100000,
2684:         "sku-0419": 100000,
2685:         "sku-0420": 100000,
2686:         "sku-0421": 100000,
2687:         "sku-0422": 99992,
2688:         "sku-0423": 100000,
2689:         "sku-0424": 100000,
2690:         "sku-0425": 100000,
2691:         "sku-0426": 100000,
2692:         "sku-0427": 100000,
2693:         "sku-0428": 100000,
2694:         "sku-0429": 100000,
2695:         "sku-0430": 100000,
2696:         "sku-0431": 100000,
2697:         "sku-0432": 100000,
2698:         "sku-0433": 100000,
2699:         "sku-0434": 100000,
2700:         "sku-0435": 100000,
2701:         "sku-0436": 100000,
2702:         "sku-0437": 100000,
2703:         "sku-0438": 100000,
2704:         "sku-0439": 100000,
2705:         "sku-0440": 100000,
2706:         "sku-0441": 100000,
2707:         "sku-0442": 100000,
2708:         "sku-0443": 100000,
2709:         "sku-0444": 100000,
2710:         "sku-0445": 100000,
2711:         "sku-0446": 100000,
2712:         "sku-0447": 99991,
2713:         "sku-0448": 100000,
2714:         "sku-0449": 100000,
2715:         "sku-0450": 100000,
2716:         "sku-0451": 100000,
2717:         "sku-0452": 100000,
2718:         "sku-0453": 100000,
2719:         "sku-0454": 100000,
2720:         "sku-0455": 100000,
2721:         "sku-0456": 100000,
2722:         "sku-0457": 100000,
2723:         "sku-0458": 100000,
2724:         "sku-0459": 100000,
2725:         "sku-0460": 100000,
2726:         "sku-0461": 100000,
2727:         "sku-0462": 100000,
2728:         "sku-0463": 100000,
2729:         "sku-0464": 100000,
2730:         "sku-0465": 99999,
2731:         "sku-0466": 100000,
2732:         "sku-0467": 100000,
2733:         "sku-0468": 100000,
2734:         "sku-0469": 100000,
2735:         "sku-0470": 100000,
2736:         "sku-0471": 100000,
2737:         "sku-0472": 100000,
2738:         "sku-0473": 100000,
2739:         "sku-0474": 100000,
2740:         "sku-0475": 100000,
2741:         "sku-0476": 100000,
2742:         "sku-0477": 100000,
2743:         "sku-0478": 100000,
2744:         "sku-0479": 100000,
2745:         "sku-0480": 100000,
2746:         "sku-0481": 100000,
2747:         "sku-0482": 100000,
2748:         "sku-0483": 100000,
2749:         "sku-0484": 100000,
2750:         "sku-0485": 100000,
2751:         "sku-0486": 100000,
2752:         "sku-0487": 100000,
2753:         "sku-0488": 100000,
2754:         "sku-0489": 100000,
2755:         "sku-0490": 100000,
2756:         "sku-0491": 100000,
2757:         "sku-0492": 100000,
2758:         "sku-0493": 100000,
2759:         "sku-0494": 100000,
2760:         "sku-0495": 100000,
2761:         "sku-0496": 99988,
2762:         "sku-0497": 100000,
2763:         "sku-0498": 100000,
2764:         "sku-0499": 100000,
2765:         "sku-0500": 100000,
2766:         "sku-0501": 100000,
2767:         "sku-0502": 100000,
2768:         "sku-0503": 100000,
2769:         "sku-0504": 100000,
2770:         "sku-0505": 100000,
2771:         "sku-0506": 100000,
2772:         "sku-0507": 100000,
2773:         "sku-0508": 100000,
2774:         "sku-0509": 100000,
2775:         "sku-0510": 100000,
2776:         "sku-0511": 100000,
2777:         "sku-0512": 100000,
2778:         "sku-0513": 100000,
2779:         "sku-0514": 100000,
2780:         "sku-0515": 100000,
2781:         "sku-0516": 100000,
2782:         "sku-0517": 100000,
2783:         "sku-0518": 100000,
2784:         "sku-0519": 100000,
2785:         "sku-0520": 100000,
2786:         "sku-0521": 100000,
2787:         "sku-0522": 100000,
2788:         "sku-0523": 100000,
2789:         "sku-0524": 100000,
2790:         "sku-0525": 99990,
2791:         "sku-0526": 100000,
2792:         "sku-0527": 100000,
2793:         "sku-0528": 100000,
2794:         "sku-0529": 100000,
2795:         "sku-0530": 99989,
2796:         "sku-0531": 100000,
2797:         "sku-0532": 99994,
2798:         "sku-0533": 100000,
2799:         "sku-0534": 100000,
2800:         "sku-0535": 100000,
2801:         "sku-0536": 100000,
2802:         "sku-0537": 100000,
2803:         "sku-0538": 100000,
2804:         "sku-0539": 100000,
2805:         "sku-0540": 100000,
2806:         "sku-0541": 100000,
2807:         "sku-0542": 100000,
2808:         "sku-0543": 100000,
2809:         "sku-0544": 100000,
2810:         "sku-0545": 100000,
2811:         "sku-0546": 100000,
2812:         "sku-0547": 100000,
2813:         "sku-0548": 100000,
2814:         "sku-0549": 100000,
2815:         "sku-0550": 100000,
2816:         "sku-0551": 100000,
2817:         "sku-0552": 100000,
2818:         "sku-0553": 100000,
2819:         "sku-0554": 100000,
2820:         "sku-0555": 100000,
2821:         "sku-0556": 100000,
2822:         "sku-0557": 100000,
2823:         "sku-0558": 100000,
2824:         "sku-0559": 100000,
2825:         "sku-0560": 100000,
2826:         "sku-0561": 100000,
2827:         "sku-0562": 100000,
2828:         "sku-0563": 100000,
2829:         "sku-0564": 100000,
2830:         "sku-0565": 100000,
2831:         "sku-0566": 100000,
2832:         "sku-0567": 100000,
2833:         "sku-0568": 100000,
2834:         "sku-0569": 100000,
2835:         "sku-0570": 100000,
2836:         "sku-0571": 100000,
2837:         "sku-0572": 100000,
2838:         "sku-0573": 100000,
2839:         "sku-0574": 100000,
2840:         "sku-0575": 100000,
2841:         "sku-0576": 100000,
2842:         "sku-0577": 100000,
2843:         "sku-0578": 100000,
2844:         "sku-0579": 100000,
2845:         "sku-0580": 100000,
2846:         "sku-0581": 100000,
2847:         "sku-0582": 100000,
2848:         "sku-0583": 99988,
2849:         "sku-0584": 100000,
2850:         "sku-0585": 100000,
2851:         "sku-0586": 100000,
2852:         "sku-0587": 100000,
2853:         "sku-0588": 100000,
2854:         "sku-0589": 100000,
2855:         "sku-0590": 100000,
2856:         "sku-0591": 100000,
2857:         "sku-0592": 100000,
2858:         "sku-0593": 100000,
2859:         "sku-0594": 100000,
2860:         "sku-0595": 100000,
2861:         "sku-0596": 100000,
2862:         "sku-0597": 100000,
2863:         "sku-0598": 100000,
2864:         "sku-0599": 100000,
2865:         "sku-0600": 100000,
2866:         "sku-0601": 100000,
2867:         "sku-0602": 100000,
2868:         "sku-0603": 100000,
2869:         "sku-0604": 100000,
2870:         "sku-0605": 100000,
2871:         "sku-0606": 100000,
2872:         "sku-0607": 100000,
2873:         "sku-0608": 100000,
2874:         "sku-0609": 99998,
2875:         "sku-0610": 100000,
2876:         "sku-0611": 100000,
2877:         "sku-0612": 100000,
2878:         "sku-0613": 100000,
2879:         "sku-0614": 100000,
2880:         "sku-0615": 100000,
2881:         "sku-0616": 100000,
2882:         "sku-0617": 100000,
2883:         "sku-0618": 100000,
2884:         "sku-0619": 99991,
2885:         "sku-0620": 100000,
2886:         "sku-0621": 100000,
2887:         "sku-0622": 100000,
2888:         "sku-0623": 100000,
2889:         "sku-0624": 99998,
2890:         "sku-0625": 100000,
2891:         "sku-0626": 100000,
2892:         "sku-0627": 100000,
2893:         "sku-0628": 100000,
2894:         "sku-0629": 100000,
2895:         "sku-0630": 100000,
2896:         "sku-0631": 100000,
2897:         "sku-0632": 100000,
2898:         "sku-0633": 100000,
2899:         "sku-0634": 100000,
2900:         "sku-0635": 100000,
2901:         "sku-0636": 100000,
2902:         "sku-0637": 100000,
2903:         "sku-0638": 100000,
2904:         "sku-0639": 100000,
2905:         "sku-0640": 100000,
2906:         "sku-0641": 100000,
2907:         "sku-0642": 100000,
2908:         "sku-0643": 100000,
2909:         "sku-0644": 100000,
2910:         "sku-0645": 100000,
2911:         "sku-0646": 100000,
2912:         "sku-0647": 100000,
2913:         "sku-0648": 100000,
2914:         "sku-0649": 100000,
2915:         "sku-0650": 99998,
2916:         "sku-0651": 100000,
2917:         "sku-0652": 100000,
2918:         "sku-0653": 100000,
2919:         "sku-0654": 100000,
2920:         "sku-0655": 100000,
2921:         "sku-0656": 100000,
2922:         "sku-0657": 100000,
2923:         "sku-0658": 100000,
2924:         "sku-0659": 100000,
2925:         "sku-0660": 100000,
2926:         "sku-0661": 100000,
2927:         "sku-0662": 100000,
2928:         "sku-0663": 100000,
2929:         "sku-0664": 100000,
2930:         "sku-0665": 100000,
2931:         "sku-0666": 100000,
2932:         "sku-0667": 100000,
2933:         "sku-0668": 100000,
2934:         "sku-0669": 100000,
2935:         "sku-0670": 100000,
2936:         "sku-0671": 100000,
2937:         "sku-0672": 100000,
2938:         "sku-0673": 100000,
2939:         "sku-0674": 100000,
2940:         "sku-0675": 100000,
2941:         "sku-0676": 100000,
2942:         "sku-0677": 100000,
2943:         "sku-0678": 100000,
2944:         "sku-0679": 100000,
2945:         "sku-0680": 100000,
2946:         "sku-0681": 100000,
2947:         "sku-0682": 99992,
2948:         "sku-0683": 99999,
2949:         "sku-0684": 100000,
2950:         "sku-0685": 100000,
2951:         "sku-0686": 100000,
2952:         "sku-0687": 100000,
2953:         "sku-0688": 100000,
2954:         "sku-0689": 100000,
2955:         "sku-0690": 100000,
2956:         "sku-0691": 100000,
2957:         "sku-0692": 100000,
2958:         "sku-0693": 100000,
2959:         "sku-0694": 100000,
2960:         "sku-0695": 100000,
2961:         "sku-0696": 100000,
2962:         "sku-0697": 100000,
2963:         "sku-0698": 100000,
2964:         "sku-0699": 100000,
2965:         "sku-0700": 100000,
2966:         "sku-0701": 100000,
2967:         "sku-0702": 100000,
2968:         "sku-0703": 100000,
2969:         "sku-0704": 100000,
2970:         "sku-0705": 100000,
2971:         "sku-0706": 100000,
2972:         "sku-0707": 100000,
2973:         "sku-0708": 100000,
2974:         "sku-0709": 100000,
2975:         "sku-0710": 100000,
2976:         "sku-0711": 100000,
2977:         "sku-0712": 100000,
2978:         "sku-0713": 100000,
2979:         "sku-0714": 100000,
2980:         "sku-0715": 100000,
2981:         "sku-0716": 100000,
2982:         "sku-0717": 100000,
2983:         "sku-0718": 100000,
2984:         "sku-0719": 100000,
2985:         "sku-0720": 100000,
2986:         "sku-0721": 100000,
2987:         "sku-0722": 100000,
2988:         "sku-0723": 100000,
2989:         "sku-0724": 100000,
2990:         "sku-0725": 100000,
2991:         "sku-0726": 100000,
2992:         "sku-0727": 100000,
2993:         "sku-0728": 100000,
2994:         "sku-0729": 100000,
2995:         "sku-0730": 100000,
2996:         "sku-0731": 100000,
2997:         "sku-0732": 100000,
2998:         "sku-0733": 100000,
2999:         "sku-0734": 99997,
3000:         "sku-0735": 100000,
3001:         "sku-0736": 100000,
3002:         "sku-0737": 100000,
3003:         "sku-0738": 100000,
3004:         "sku-0739": 100000,
3005:         "sku-0740": 100000,
3006:         "sku-0741": 100000,
3007:         "sku-0742": 99991,
3008:         "sku-0743": 99992,
3009:         "sku-0744": 100000,
3010:         "sku-0745": 100000,
3011:         "sku-0746": 100000,
3012:         "sku-0747": 100000,
3013:         "sku-0748": 100000,
3014:         "sku-0749": 100000,
3015:         "sku-0750": 100000,
3016:         "sku-0751": 100000,
3017:         "sku-0752": 100000,
3018:         "sku-0753": 100000,
3019:         "sku-0754": 100000,
3020:         "sku-0755": 100000,
3021:         "sku-0756": 100000,
3022:         "sku-0757": 100000,
3023:         "sku-0758": 100000,
3024:         "sku-0759": 100000,
3025:         "sku-0760": 100000,
3026:         "sku-0761": 100000,
3027:         "sku-0762": 100000,
3028:         "sku-0763": 100000,
3029:         "sku-0764": 100000,
3030:         "sku-0765": 100000,
3031:         "sku-0766": 100000,
3032:         "sku-0767": 100000,
3033:         "sku-0768": 100000,
3034:         "sku-0769": 100000,
3035:         "sku-0770": 100000,
3036:         "sku-0771": 100000,
3037:         "sku-0772": 100000,
3038:         "sku-0773": 100000,
3039:         "sku-0774": 100000,
3040:         "sku-0775": 100000,
3041:         "sku-0776": 100000,
3042:         "sku-0777": 100000,
3043:         "sku-0778": 100000,
3044:         "sku-0779": 100000,
3045:         "sku-0780": 100000,
3046:         "sku-0781": 100000,
3047:         "sku-0782": 100000,
3048:         "sku-0783": 100000,
3049:         "sku-0784": 100000,
3050:         "sku-0785": 100000,
3051:         "sku-0786": 100000,
3052:         "sku-0787": 100000,
3053:         "sku-0788": 100000,
3054:         "sku-0789": 100000,
3055:         "sku-0790": 100000,
3056:         "sku-0791": 100000,
3057:         "sku-0792": 100000,
3058:         "sku-0793": 100000,
3059:         "sku-0794": 100000,
3060:         "sku-0795": 100000,
3061:         "sku-0796": 100000,
3062:         "sku-0797": 100000,
3063:         "sku-0798": 100000,
3064:         "sku-0799": 100000,
3065:         "sku-0800": 100000,
3066:         "sku-0801": 100000,
3067:         "sku-0802": 100000,
3068:         "sku-0803": 100000,
3069:         "sku-0804": 100000,
3070:         "sku-0805": 100000,
3071:         "sku-0806": 100000,
3072:         "sku-0807": 100000,
3073:         "sku-0808": 100000,
3074:         "sku-0809": 100000,
3075:         "sku-0810": 100000,
3076:         "sku-0811": 100000,
3077:         "sku-0812": 100000,
3078:         "sku-0813": 100000,
3079:         "sku-0814": 100000,
3080:         "sku-0815": 100000,
3081:         "sku-0816": 100000,
3082:         "sku-0817": 100000,
3083:         "sku-0818": 100000,
3084:         "sku-0819": 100000,
3085:         "sku-0820": 99999,
3086:         "sku-0821": 100000,
3087:         "sku-0822": 100000,
3088:         "sku-0823": 100000,
3089:         "sku-0824": 100000,
3090:         "sku-0825": 99988,
3091:         "sku-0826": 100000,
3092:         "sku-0827": 100000,
3093:         "sku-0828": 100000,
3094:         "sku-0829": 100000,
3095:         "sku-0830": 100000,
3096:         "sku-0831": 100000,
3097:         "sku-0832": 100000,
3098:         "sku-0833": 100000,
3099:         "sku-0834": 100000,
3100:         "sku-0835": 100000,
3101:         "sku-0836": 100000,
3102:         "sku-0837": 100000,
3103:         "sku-0838": 100000,
3104:         "sku-0839": 100000,
3105:         "sku-0840": 100000,
3106:         "sku-0841": 100000,
3107:         "sku-0842": 100000,
3108:         "sku-0843": 100000,
3109:         "sku-0844": 100000,
3110:         "sku-0845": 100000,
3111:         "sku-0846": 100000,
3112:         "sku-0847": 100000,
3113:         "sku-0848": 100000,
3114:         "sku-0849": 100000,
3115:         "sku-0850": 100000,
3116:         "sku-0851": 100000,
3117:         "sku-0852": 99999,
3118:         "sku-0853": 100000,
3119:         "sku-0854": 100000,
3120:         "sku-0855": 100000,
3121:         "sku-0856": 100000,
3122:         "sku-0857": 100000,
3123:         "sku-0858": 100000,
3124:         "sku-0859": 100000,
3125:         "sku-0860": 100000,
3126:         "sku-0861": 100000,
3127:         "sku-0862": 100000,
3128:         "sku-0863": 100000,
3129:         "sku-0864": 100000,
3130:         "sku-0865": 100000,
3131:         "sku-0866": 100000,
3132:         "sku-0867": 100000,
3133:         "sku-0868": 100000,
3134:         "sku-0869": 99997,
3135:         "sku-0870": 100000,
3136:         "sku-0871": 100000,
3137:         "sku-0872": 100000,
3138:         "sku-0873": 100000,
3139:         "sku-0874": 100000,
3140:         "sku-0875": 100000,
3141:         "sku-0876": 100000,
3142:         "sku-0877": 100000,
3143:         "sku-0878": 100000,
3144:         "sku-0879": 100000,
3145:         "sku-0880": 100000,
3146:         "sku-0881": 100000,
3147:         "sku-0882": 100000,
3148:         "sku-0883": 100000,
3149:         "sku-0884": 100000,
3150:         "sku-0885": 100000,
3151:         "sku-0886": 100000,
3152:         "sku-0887": 100000,
3153:         "sku-0888": 100000,
3154:         "sku-0889": 100000,
3155:         "sku-0890": 100000,
3156:         "sku-0891": 100000,
3157:         "sku-0892": 100000,
3158:         "sku-0893": 100000,
3159:         "sku-0894": 100000,
3160:         "sku-0895": 100000,
3161:         "sku-0896": 100000,
3162:         "sku-0897": 100000,
3163:         "sku-0898": 100000,
3164:         "sku-0899": 100000,
3165:         "sku-0900": 100000,
3166:         "sku-0901": 100000,
3167:         "sku-0902": 100000,
3168:         "sku-0903": 100000,
3169:         "sku-0904": 100000,
3170:         "sku-0905": 100000,
3171:         "sku-0906": 100000,
3172:         "sku-0907": 100000,
3173:         "sku-0908": 100000,
3174:         "sku-0909": 100000,
3175:         "sku-0910": 100000,
3176:         "sku-0911": 100000,
3177:         "sku-0912": 100000,
3178:         "sku-0913": 100000,
3179:         "sku-0914": 100000,
3180:         "sku-0915": 100000,
3181:         "sku-0916": 100000,
3182:         "sku-0917": 100000,
3183:         "sku-0918": 100000,
3184:         "sku-0919": 100000,
3185:         "sku-0920": 100000,
3186:         "sku-0921": 100000,
3187:         "sku-0922": 100000,
3188:         "sku-0923": 100000,
3189:         "sku-0924": 100000,
3190:         "sku-0925": 100000,
3191:         "sku-0926": 99988,
3192:         "sku-0927": 100000,
3193:         "sku-0928": 100000,
3194:         "sku-0929": 100000,
3195:         "sku-0930": 100000,
3196:         "sku-0931": 100000,
3197:         "sku-0932": 100000,
3198:         "sku-0933": 100000,
3199:         "sku-0934": 100000,
3200:         "sku-0935": 100000,
3201:         "sku-0936": 100000,
3202:         "sku-0937": 99988,
3203:         "sku-0938": 100000,
3204:         "sku-0939": 100000,
3205:         "sku-0940": 100000,
3206:         "sku-0941": 100000,
3207:         "sku-0942": 100000,
3208:         "sku-0943": 100000,
3209:         "sku-0944": 100000,
3210:         "sku-0945": 100000,
3211:         "sku-0946": 100000,
3212:         "sku-0947": 100000,
3213:         "sku-0948": 100000,
3214:         "sku-0949": 100000,
3215:         "sku-0950": 100000,
3216:         "sku-0951": 100000,
3217:         "sku-0952": 100000,
3218:         "sku-0953": 100000,
3219:         "sku-0954": 100000,
3220:         "sku-0955": 100000,
3221:         "sku-0956": 100000,
3222:         "sku-0957": 100000,
3223:         "sku-0958": 100000,
3224:         "sku-0959": 100000,
3225:         "sku-0960": 100000,
3226:         "sku-0961": 100000,
3227:         "sku-0962": 100000,
3228:         "sku-0963": 100000,
3229:         "sku-0964": 100000,
3230:         "sku-0965": 100000,
3231:         "sku-0966": 100000,
3232:         "sku-0967": 100000,
3233:         "sku-0968": 100000,
3234:         "sku-0969": 100000,
3235:         "sku-0970": 100000,
3236:         "sku-0971": 100000,
3237:         "sku-0972": 100000,
3238:         "sku-0973": 100000,
3239:         "sku-0974": 100000,
3240:         "sku-0975": 100000,
3241:         "sku-0976": 100000,
3242:         "sku-0977": 100000,
3243:         "sku-0978": 100000,
3244:         "sku-0979": 100000,
3245:         "sku-0980": 100000,
3246:         "sku-0981": 100000,
3247:         "sku-0982": 100000,
3248:         "sku-0983": 100000,
3249:         "sku-0984": 100000,
3250:         "sku-0985": 100000,
3251:         "sku-0986": 100000,
3252:         "sku-0987": 100000,
3253:         "sku-0988": 100000,
3254:         "sku-0989": 100000,
3255:         "sku-0990": 100000,
3256:         "sku-0991": 100000,
3257:         "sku-0992": 100000,
3258:         "sku-0993": 100000,
3259:         "sku-0994": 99988,
3260:         "sku-0995": 100000,
3261:         "sku-0996": 100000,
3262:         "sku-0997": 100000,
3263:         "sku-0998": 100000,
3264:         "sku-0999": 100000,
3265:         "sku-1000": 100000,
3266:         "sku-1001": 100000,
3267:         "sku-1002": 100000,
3268:         "sku-1003": 100000,
3269:         "sku-1004": 100000,
3270:         "sku-1005": 100000,
3271:         "sku-1006": 100000,
3272:         "sku-1007": 100000,
3273:         "sku-1008": 100000,
3274:         "sku-1009": 100000,
3275:         "sku-1010": 100000,
3276:         "sku-1011": 100000,
3277:         "sku-1012": 100000,
3278:         "sku-1013": 100000,
3279:         "sku-1014": 100000,
3280:         "sku-1015": 100000,
3281:         "sku-1016": 100000,
3282:         "sku-1017": 100000,
3283:         "sku-1018": 100000,
3284:         "sku-1019": 100000,
3285:         "sku-1020": 100000,
3286:         "sku-1021": 100000,
3287:         "sku-1022": 100000,
3288:         "sku-1023": 100000
3289:       },
3290:       "reservations": {
3291:         "r-0": "confirmed",
3292:         "r-10": "expired",
3293:         "r-13": "held",
3294:         "r-15": "expired",
3295:         "r-16": "confirmed",
3296:         "r-17": "held",
3297:         "r-18": "expired",
3298:         "r-23": "expired",
3299:         "r-24": "held",
3300:         "r-28": "held",
3301:         "r-29": "expired",
3302:         "r-3": "expired",
3303:         "r-4": "expired",
3304:         "r-5": "held",
3305:         "r-7": "confirmed",
3306:         "r-8": "held"
3307:       },
3308:       "results": [
3309:         {
3310:           "status": "held"
3311:         },
3312:         {
3313:           "available": 100000
3314:         },
3315:         {
3316:           "status": "confirmed"
3317:         },
3318:         {
3319:           "status": "expired"
3320:         },
3321:         {
3322:           "status": "expired"
3323:         },
3324:         {
3325:           "status": "held"
3326:         },
3327:         {
3328:           "available": 100000
3329:         },
3330:         {
3331:           "status": "held"
3332:         },
3333:         {
3334:           "status": "held"
3335:         },
3336:         {
3337:           "status": "held"
3338:         },
3339:         {
3340:           "status": "held"
3341:         },
3342:         {
3343:           "available": 100000
3344:         },
3345:         {
3346:           "status": "confirmed"
3347:         },
3348:         {
3349:           "status": "held"
3350:         },
3351:         {
3352:           "status": "expired"
3353:         },
3354:         {
3355:           "status": "expired"
3356:         },
3357:         {
3358:           "status": "held"
3359:         },
3360:         {
3361:           "status": "held"
3362:         },
3363:         {
3364:           "status": "expired"
3365:         },
3366:         {
3367:           "status": "missing"
3368:         },
3369:         {
3370:           "available": 100000
3371:         },
3372:         {
3373:           "status": "confirmed"
3374:         },
3375:         {
3376:           "available": 100000
3377:         },
3378:         {
3379:           "status": "held"
3380:         },
3381:         {
3382:           "status": "held"
3383:         },
3384:         {
3385:           "status": "confirmed"
3386:         },
3387:         {
3388:           "status": "missing"
3389:         },
3390:         {
3391:           "status": "missing"
3392:         },
3393:         {
3394:           "status": "held"
3395:         },
3396:         {
3397:           "status": "expired"
3398:         },
3399:         {
3400:           "status": "expired"
3401:         },
3402:         {
3403:           "status": "confirmed"
3404:         }
3405:       ]
3406:     },
3407:     "input": {
3408:       "initial": {
3409:         "sku-0000": 100000,
3410:         "sku-0001": 100000,
3411:         "sku-0002": 100000,
3412:         "sku-0003": 100000,
3413:         "sku-0004": 100000,
3414:         "sku-0005": 100000,
3415:         "sku-0006": 100000,
3416:         "sku-0007": 100000,
3417:         "sku-0008": 100000,
3418:         "sku-0009": 100000,
3419:         "sku-0010": 100000,
3420:         "sku-0011": 100000,
3421:         "sku-0012": 100000,
3422:         "sku-0013": 100000,
3423:         "sku-0014": 100000,
3424:         "sku-0015": 100000,
3425:         "sku-0016": 100000,
3426:         "sku-0017": 100000,
3427:         "sku-0018": 100000,
3428:         "sku-0019": 100000,
3429:         "sku-0020": 100000,
3430:         "sku-0021": 100000,
3431:         "sku-0022": 100000,
3432:         "sku-0023": 100000,
3433:         "sku-0024": 100000,
3434:         "sku-0025": 100000,
3435:         "sku-0026": 100000,
3436:         "sku-0027": 100000,
3437:         "sku-0028": 100000,
3438:         "sku-0029": 100000,
3439:         "sku-0030": 100000,
3440:         "sku-0031": 100000,
3441:         "sku-0032": 100000,
3442:         "sku-0033": 100000,
3443:         "sku-0034": 100000,
3444:         "sku-0035": 100000,
3445:         "sku-0036": 100000,
3446:         "sku-0037": 100000,
3447:         "sku-0038": 100000,
3448:         "sku-0039": 100000,
3449:         "sku-0040": 100000,
3450:         "sku-0041": 100000,
3451:         "sku-0042": 100000,
3452:         "sku-0043": 100000,
3453:         "sku-0044": 100000,
3454:         "sku-0045": 100000,
3455:         "sku-0046": 100000,
3456:         "sku-0047": 100000,
3457:         "sku-0048": 100000,
3458:         "sku-0049": 100000,
3459:         "sku-0050": 100000,
3460:         "sku-0051": 100000,
3461:         "sku-0052": 100000,
3462:         "sku-0053": 100000,
3463:         "sku-0054": 100000,
3464:         "sku-0055": 100000,
3465:         "sku-0056": 100000,
3466:         "sku-0057": 100000,
3467:         "sku-0058": 100000,
3468:         "sku-0059": 100000,
3469:         "sku-0060": 100000,
3470:         "sku-0061": 100000,
3471:         "sku-0062": 100000,
3472:         "sku-0063": 100000,
3473:         "sku-0064": 100000,
3474:         "sku-0065": 100000,
3475:         "sku-0066": 100000,
3476:         "sku-0067": 100000,
3477:         "sku-0068": 100000,
3478:         "sku-0069": 100000,
3479:         "sku-0070": 100000,
3480:         "sku-0071": 100000,
3481:         "sku-0072": 100000,
3482:         "sku-0073": 100000,
3483:         "sku-0074": 100000,
3484:         "sku-0075": 100000,
3485:         "sku-0076": 100000,
3486:         "sku-0077": 100000,
3487:         "sku-0078": 100000,
3488:         "sku-0079": 100000,
3489:         "sku-0080": 100000,
3490:         "sku-0081": 100000,
3491:         "sku-0082": 100000,
3492:         "sku-0083": 100000,
3493:         "sku-0084": 100000,
3494:         "sku-0085": 100000,
3495:         "sku-0086": 100000,
3496:         "sku-0087": 100000,
3497:         "sku-0088": 100000,
3498:         "sku-0089": 100000,
3499:         "sku-0090": 100000,
3500:         "sku-0091": 100000,
3501:         "sku-0092": 100000,
3502:         "sku-0093": 100000,
3503:         "sku-0094": 100000,
3504:         "sku-0095": 100000,
3505:         "sku-0096": 100000,
3506:         "sku-0097": 100000,
3507:         "sku-0098": 100000,
3508:         "sku-0099": 100000,
3509:         "sku-0100": 100000,
3510:         "sku-0101": 100000,
3511:         "sku-0102": 100000,
3512:         "sku-0103": 100000,
3513:         "sku-0104": 100000,
3514:         "sku-0105": 100000,
3515:         "sku-0106": 100000,
3516:         "sku-0107": 100000,
3517:         "sku-0108": 100000,
3518:         "sku-0109": 100000,
3519:         "sku-0110": 100000,
3520:         "sku-0111": 100000,
3521:         "sku-0112": 100000,
3522:         "sku-0113": 100000,
3523:         "sku-0114": 100000,
3524:         "sku-0115": 100000,
3525:         "sku-0116": 100000,
3526:         "sku-0117": 100000,
3527:         "sku-0118": 100000,
3528:         "sku-0119": 100000,
3529:         "sku-0120": 100000,
3530:         "sku-0121": 100000,
3531:         "sku-0122": 100000,
3532:         "sku-0123": 100000,
3533:         "sku-0124": 100000,
3534:         "sku-0125": 100000,
3535:         "sku-0126": 100000,
3536:         "sku-0127": 100000,
3537:         "sku-0128": 100000,
3538:         "sku-0129": 100000,
3539:         "sku-0130": 100000,
3540:         "sku-0131": 100000,
3541:         "sku-0132": 100000,
3542:         "sku-0133": 100000,
3543:         "sku-0134": 100000,
3544:         "sku-0135": 100000,
3545:         "sku-0136": 100000,
3546:         "sku-0137": 100000,
3547:         "sku-0138": 100000,
3548:         "sku-0139": 100000,
3549:         "sku-0140": 100000,
3550:         "sku-0141": 100000,
3551:         "sku-0142": 100000,
3552:         "sku-0143": 100000,
3553:         "sku-0144": 100000,
3554:         "sku-0145": 100000,
3555:         "sku-0146": 100000,
3556:         "sku-0147": 100000,
3557:         "sku-0148": 100000,
3558:         "sku-0149": 100000,
3559:         "sku-0150": 100000,
3560:         "sku-0151": 100000,
3561:         "sku-0152": 100000,
3562:         "sku-0153": 100000,
3563:         "sku-0154": 100000,
3564:         "sku-0155": 100000,
3565:         "sku-0156": 100000,
3566:         "sku-0157": 100000,
3567:         "sku-0158": 100000,
3568:         "sku-0159": 100000,
3569:         "sku-0160": 100000,
3570:         "sku-0161": 100000,
3571:         "sku-0162": 100000,
3572:         "sku-0163": 100000,
3573:         "sku-0164": 100000,
3574:         "sku-0165": 100000,
3575:         "sku-0166": 100000,
3576:         "sku-0167": 100000,
3577:         "sku-0168": 100000,
3578:         "sku-0169": 100000,
3579:         "sku-0170": 100000,
3580:         "sku-0171": 100000,
3581:         "sku-0172": 100000,
3582:         "sku-0173": 100000,
3583:         "sku-0174": 100000,
3584:         "sku-0175": 100000,
3585:         "sku-0176": 100000,
3586:         "sku-0177": 100000,
3587:         "sku-0178": 100000,
3588:         "sku-0179": 100000,
3589:         "sku-0180": 100000,
3590:         "sku-0181": 100000,
3591:         "sku-0182": 100000,
3592:         "sku-0183": 100000,
3593:         "sku-0184": 100000,
3594:         "sku-0185": 100000,
3595:         "sku-0186": 100000,
3596:         "sku-0187": 100000,
3597:         "sku-0188": 100000,
3598:         "sku-0189": 100000,
3599:         "sku-0190": 100000,
3600:         "sku-0191": 100000,
3601:         "sku-0192": 100000,
3602:         "sku-0193": 100000,
3603:         "sku-0194": 100000,
3604:         "sku-0195": 100000,
3605:         "sku-0196": 100000,
3606:         "sku-0197": 100000,
3607:         "sku-0198": 100000,
3608:         "sku-0199": 100000,
3609:         "sku-0200": 100000,
3610:         "sku-0201": 100000,
3611:         "sku-0202": 100000,
3612:         "sku-0203": 100000,
3613:         "sku-0204": 100000,
3614:         "sku-0205": 100000,
3615:         "sku-0206": 100000,
3616:         "sku-0207": 100000,
3617:         "sku-0208": 100000,
3618:         "sku-0209": 100000,
3619:         "sku-0210": 100000,
3620:         "sku-0211": 100000,
3621:         "sku-0212": 100000,
3622:         "sku-0213": 100000,
3623:         "sku-0214": 100000,
3624:         "sku-0215": 100000,
3625:         "sku-0216": 100000,
3626:         "sku-0217": 100000,
3627:         "sku-0218": 100000,
3628:         "sku-0219": 100000,
3629:         "sku-0220": 100000,
3630:         "sku-0221": 100000,
3631:         "sku-0222": 100000,
3632:         "sku-0223": 100000,
3633:         "sku-0224": 100000,
3634:         "sku-0225": 100000,
3635:         "sku-0226": 100000,
3636:         "sku-0227": 100000,
3637:         "sku-0228": 100000,
3638:         "sku-0229": 100000,
3639:         "sku-0230": 100000,
3640:         "sku-0231": 100000,
3641:         "sku-0232": 100000,
3642:         "sku-0233": 100000,
3643:         "sku-0234": 100000,
3644:         "sku-0235": 100000,
3645:         "sku-0236": 100000,
3646:         "sku-0237": 100000,
3647:         "sku-0238": 100000,
3648:         "sku-0239": 100000,
3649:         "sku-0240": 100000,
3650:         "sku-0241": 100000,
3651:         "sku-0242": 100000,
3652:         "sku-0243": 100000,
3653:         "sku-0244": 100000,
3654:         "sku-0245": 100000,
3655:         "sku-0246": 100000,
3656:         "sku-0247": 100000,
3657:         "sku-0248": 100000,
3658:         "sku-0249": 100000,
3659:         "sku-0250": 100000,
3660:         "sku-0251": 100000,
3661:         "sku-0252": 100000,
3662:         "sku-0253": 100000,
3663:         "sku-0254": 100000,
3664:         "sku-0255": 100000,
3665:         "sku-0256": 100000,
3666:         "sku-0257": 100000,
3667:         "sku-0258": 100000,
3668:         "sku-0259": 100000,
3669:         "sku-0260": 100000,
3670:         "sku-0261": 100000,
3671:         "sku-0262": 100000,
3672:         "sku-0263": 100000,
3673:         "sku-0264": 100000,
3674:         "sku-0265": 100000,
3675:         "sku-0266": 100000,
3676:         "sku-0267": 100000,
3677:         "sku-0268": 100000,
3678:         "sku-0269": 100000,
3679:         "sku-0270": 100000,
3680:         "sku-0271": 100000,
3681:         "sku-0272": 100000,
3682:         "sku-0273": 100000,
3683:         "sku-0274": 100000,
3684:         "sku-0275": 100000,
3685:         "sku-0276": 100000,
3686:         "sku-0277": 100000,
3687:         "sku-0278": 100000,
3688:         "sku-0279": 100000,
3689:         "sku-0280": 100000,
3690:         "sku-0281": 100000,
3691:         "sku-0282": 100000,
3692:         "sku-0283": 100000,
3693:         "sku-0284": 100000,
3694:         "sku-0285": 100000,
3695:         "sku-0286": 100000,
3696:         "sku-0287": 100000,
3697:         "sku-0288": 100000,
3698:         "sku-0289": 100000,
3699:         "sku-0290": 100000,
3700:         "sku-0291": 100000,
3701:         "sku-0292": 100000,
3702:         "sku-0293": 100000,
3703:         "sku-0294": 100000,
3704:         "sku-0295": 100000,
3705:         "sku-0296": 100000,
3706:         "sku-0297": 100000,
3707:         "sku-0298": 100000,
3708:         "sku-0299": 100000,
3709:         "sku-0300": 100000,
3710:         "sku-0301": 100000,
3711:         "sku-0302": 100000,
3712:         "sku-0303": 100000,
3713:         "sku-0304": 100000,
3714:         "sku-0305": 100000,
3715:         "sku-0306": 100000,
3716:         "sku-0307": 100000,
3717:         "sku-0308": 100000,
3718:         "sku-0309": 100000,
3719:         "sku-0310": 100000,
3720:         "sku-0311": 100000,
3721:         "sku-0312": 100000,
3722:         "sku-0313": 100000,
3723:         "sku-0314": 100000,
3724:         "sku-0315": 100000,
3725:         "sku-0316": 100000,
3726:         "sku-0317": 100000,
3727:         "sku-0318": 100000,
3728:         "sku-0319": 100000,
3729:         "sku-0320": 100000,
3730:         "sku-0321": 100000,
3731:         "sku-0322": 100000,
3732:         "sku-0323": 100000,
3733:         "sku-0324": 100000,
3734:         "sku-0325": 100000,
3735:         "sku-0326": 100000,
3736:         "sku-0327": 100000,
3737:         "sku-0328": 100000,
3738:         "sku-0329": 100000,
3739:         "sku-0330": 100000,
3740:         "sku-0331": 100000,
3741:         "sku-0332": 100000,
3742:         "sku-0333": 100000,
3743:         "sku-0334": 100000,
3744:         "sku-0335": 100000,
3745:         "sku-0336": 100000,
3746:         "sku-0337": 100000,
3747:         "sku-0338": 100000,
3748:         "sku-0339": 100000,
3749:         "sku-0340": 100000,
3750:         "sku-0341": 100000,
3751:         "sku-0342": 100000,
3752:         "sku-0343": 100000,
3753:         "sku-0344": 100000,
3754:         "sku-0345": 100000,
3755:         "sku-0346": 100000,
3756:         "sku-0347": 100000,
3757:         "sku-0348": 100000,
3758:         "sku-0349": 100000,
3759:         "sku-0350": 100000,
3760:         "sku-0351": 100000,
3761:         "sku-0352": 100000,
3762:         "sku-0353": 100000,
3763:         "sku-0354": 100000,
3764:         "sku-0355": 100000,
3765:         "sku-0356": 100000,
3766:         "sku-0357": 100000,
3767:         "sku-0358": 100000,
3768:         "sku-0359": 100000,
3769:         "sku-0360": 100000,
3770:         "sku-0361": 100000,
3771:         "sku-0362": 100000,
3772:         "sku-0363": 100000,
3773:         "sku-0364": 100000,
3774:         "sku-0365": 100000,
3775:         "sku-0366": 100000,
3776:         "sku-0367": 100000,
3777:         "sku-0368": 100000,
3778:         "sku-0369": 100000,
3779:         "sku-0370": 100000,
3780:         "sku-0371": 100000,
3781:         "sku-0372": 100000,
3782:         "sku-0373": 100000,
3783:         "sku-0374": 100000,
3784:         "sku-0375": 100000,
3785:         "sku-0376": 100000,
3786:         "sku-0377": 100000,
3787:         "sku-0378": 100000,
3788:         "sku-0379": 100000,
3789:         "sku-0380": 100000,
3790:         "sku-0381": 100000,
3791:         "sku-0382": 100000,
3792:         "sku-0383": 100000,
3793:         "sku-0384": 100000,
3794:         "sku-0385": 100000,
3795:         "sku-0386": 100000,
3796:         "sku-0387": 100000,
3797:         "sku-0388": 100000,
3798:         "sku-0389": 100000,
3799:         "sku-0390": 100000,
3800:         "sku-0391": 100000,
3801:         "sku-0392": 100000,
3802:         "sku-0393": 100000,
3803:         "sku-0394": 100000,
3804:         "sku-0395": 100000,
3805:         "sku-0396": 100000,
3806:         "sku-0397": 100000,
3807:         "sku-0398": 100000,
3808:         "sku-0399": 100000,
3809:         "sku-0400": 100000,
3810:         "sku-0401": 100000,
3811:         "sku-0402": 100000,
3812:         "sku-0403": 100000,
3813:         "sku-0404": 100000,
3814:         "sku-0405": 100000,
3815:         "sku-0406": 100000,
3816:         "sku-0407": 100000,
3817:         "sku-0408": 100000,
3818:         "sku-0409": 100000,
3819:         "sku-0410": 100000,
3820:         "sku-0411": 100000,
3821:         "sku-0412": 100000,
3822:         "sku-0413": 100000,
3823:         "sku-0414": 100000,
3824:         "sku-0415": 100000,
3825:         "sku-0416": 100000,
3826:         "sku-0417": 100000,
3827:         "sku-0418": 100000,
3828:         "sku-0419": 100000,
3829:         "sku-0420": 100000,
3830:         "sku-0421": 100000,
3831:         "sku-0422": 100000,
3832:         "sku-0423": 100000,
3833:         "sku-0424": 100000,
3834:         "sku-0425": 100000,
3835:         "sku-0426": 100000,
3836:         "sku-0427": 100000,
3837:         "sku-0428": 100000,
3838:         "sku-0429": 100000,
3839:         "sku-0430": 100000,
3840:         "sku-0431": 100000,
3841:         "sku-0432": 100000,
3842:         "sku-0433": 100000,
3843:         "sku-0434": 100000,
3844:         "sku-0435": 100000,
3845:         "sku-0436": 100000,
3846:         "sku-0437": 100000,
3847:         "sku-0438": 100000,
3848:         "sku-0439": 100000,
3849:         "sku-0440": 100000,
3850:         "sku-0441": 100000,
3851:         "sku-0442": 100000,
3852:         "sku-0443": 100000,
3853:         "sku-0444": 100000,
3854:         "sku-0445": 100000,
3855:         "sku-0446": 100000,
3856:         "sku-0447": 100000,
3857:         "sku-0448": 100000,
3858:         "sku-0449": 100000,
3859:         "sku-0450": 100000,
3860:         "sku-0451": 100000,
3861:         "sku-0452": 100000,
3862:         "sku-0453": 100000,
3863:         "sku-0454": 100000,
3864:         "sku-0455": 100000,
3865:         "sku-0456": 100000,
3866:         "sku-0457": 100000,
3867:         "sku-0458": 100000,
3868:         "sku-0459": 100000,
3869:         "sku-0460": 100000,
3870:         "sku-0461": 100000,
3871:         "sku-0462": 100000,
3872:         "sku-0463": 100000,
3873:         "sku-0464": 100000,
3874:         "sku-0465": 100000,
3875:         "sku-0466": 100000,
3876:         "sku-0467": 100000,
3877:         "sku-0468": 100000,
3878:         "sku-0469": 100000,
3879:         "sku-0470": 100000,
3880:         "sku-0471": 100000,
3881:         "sku-0472": 100000,
3882:         "sku-0473": 100000,
3883:         "sku-0474": 100000,
3884:         "sku-0475": 100000,
3885:         "sku-0476": 100000,
3886:         "sku-0477": 100000,
3887:         "sku-0478": 100000,
3888:         "sku-0479": 100000,
3889:         "sku-0480": 100000,
3890:         "sku-0481": 100000,
3891:         "sku-0482": 100000,
3892:         "sku-0483": 100000,
3893:         "sku-0484": 100000,
3894:         "sku-0485": 100000,
3895:         "sku-0486": 100000,
3896:         "sku-0487": 100000,
3897:         "sku-0488": 100000,
3898:         "sku-0489": 100000,
3899:         "sku-0490": 100000,
3900:         "sku-0491": 100000,
3901:         "sku-0492": 100000,
3902:         "sku-0493": 100000,
3903:         "sku-0494": 100000,
3904:         "sku-0495": 100000,
3905:         "sku-0496": 100000,
3906:         "sku-0497": 100000,
3907:         "sku-0498": 100000,
3908:         "sku-0499": 100000,
3909:         "sku-0500": 100000,
3910:         "sku-0501": 100000,
3911:         "sku-0502": 100000,
3912:         "sku-0503": 100000,
3913:         "sku-0504": 100000,
3914:         "sku-0505": 100000,
3915:         "sku-0506": 100000,
3916:         "sku-0507": 100000,
3917:         "sku-0508": 100000,
3918:         "sku-0509": 100000,
3919:         "sku-0510": 100000,
3920:         "sku-0511": 100000,
3921:         "sku-0512": 100000,

(Output capped at 50 KB. Showing lines 2001-3921. Use offset=3922 to continue.)
</content>
~~~~

</details>

<details><summary>Step 29 · read</summary>

**Input**

~~~~
{
  "limit": 2000,
  "offset": 4001,
  "filePath": "/workspace/sample_cases.json"
}
~~~~

**Output**

~~~~
<path>/project/path>
<type>file</type>
<content>
4001:         "sku-0592": 100000,
4002:         "sku-0593": 100000,
4003:         "sku-0594": 100000,
4004:         "sku-0595": 100000,
4005:         "sku-0596": 100000,
4006:         "sku-0597": 100000,
4007:         "sku-0598": 100000,
4008:         "sku-0599": 100000,
4009:         "sku-0600": 100000,
4010:         "sku-0601": 100000,
4011:         "sku-0602": 100000,
4012:         "sku-0603": 100000,
4013:         "sku-0604": 100000,
4014:         "sku-0605": 100000,
4015:         "sku-0606": 100000,
4016:         "sku-0607": 100000,
4017:         "sku-0608": 100000,
4018:         "sku-0609": 100000,
4019:         "sku-0610": 100000,
4020:         "sku-0611": 100000,
4021:         "sku-0612": 100000,
4022:         "sku-0613": 100000,
4023:         "sku-0614": 100000,
4024:         "sku-0615": 100000,
4025:         "sku-0616": 100000,
4026:         "sku-0617": 100000,
4027:         "sku-0618": 100000,
4028:         "sku-0619": 100000,
4029:         "sku-0620": 100000,
4030:         "sku-0621": 100000,
4031:         "sku-0622": 100000,
4032:         "sku-0623": 100000,
4033:         "sku-0624": 100000,
4034:         "sku-0625": 100000,
4035:         "sku-0626": 100000,
4036:         "sku-0627": 100000,
4037:         "sku-0628": 100000,
4038:         "sku-0629": 100000,
4039:         "sku-0630": 100000,
4040:         "sku-0631": 100000,
4041:         "sku-0632": 100000,
4042:         "sku-0633": 100000,
4043:         "sku-0634": 100000,
4044:         "sku-0635": 100000,
4045:         "sku-0636": 100000,
4046:         "sku-0637": 100000,
4047:         "sku-0638": 100000,
4048:         "sku-0639": 100000,
4049:         "sku-0640": 100000,
4050:         "sku-0641": 100000,
4051:         "sku-0642": 100000,
4052:         "sku-0643": 100000,
4053:         "sku-0644": 100000,
4054:         "sku-0645": 100000,
4055:         "sku-0646": 100000,
4056:         "sku-0647": 100000,
4057:         "sku-0648": 100000,
4058:         "sku-0649": 100000,
4059:         "sku-0650": 100000,
4060:         "sku-0651": 100000,
4061:         "sku-0652": 100000,
4062:         "sku-0653": 100000,
4063:         "sku-0654": 100000,
4064:         "sku-0655": 100000,
4065:         "sku-0656": 100000,
4066:         "sku-0657": 100000,
4067:         "sku-0658": 100000,
4068:         "sku-0659": 100000,
4069:         "sku-0660": 100000,
4070:         "sku-0661": 100000,
4071:         "sku-0662": 100000,
4072:         "sku-0663": 100000,
4073:         "sku-0664": 100000,
4074:         "sku-0665": 100000,
4075:         "sku-0666": 100000,
4076:         "sku-0667": 100000,
4077:         "sku-0668": 100000,
4078:         "sku-0669": 100000,
4079:         "sku-0670": 100000,
4080:         "sku-0671": 100000,
4081:         "sku-0672": 100000,
4082:         "sku-0673": 100000,
4083:         "sku-0674": 100000,
4084:         "sku-0675": 100000,
4085:         "sku-0676": 100000,
4086:         "sku-0677": 100000,
4087:         "sku-0678": 100000,
4088:         "sku-0679": 100000,
4089:         "sku-0680": 100000,
4090:         "sku-0681": 100000,
4091:         "sku-0682": 100000,
4092:         "sku-0683": 100000,
4093:         "sku-0684": 100000,
4094:         "sku-0685": 100000,
4095:         "sku-0686": 100000,
4096:         "sku-0687": 100000,
4097:         "sku-0688": 100000,
4098:         "sku-0689": 100000,
4099:         "sku-0690": 100000,
4100:         "sku-0691": 100000,
4101:         "sku-0692": 100000,
4102:         "sku-0693": 100000,
4103:         "sku-0694": 100000,
4104:         "sku-0695": 100000,
4105:         "sku-0696": 100000,
4106:         "sku-0697": 100000,
4107:         "sku-0698": 100000,
4108:         "sku-0699": 100000,
4109:         "sku-0700": 100000,
4110:         "sku-0701": 100000,
4111:         "sku-0702": 100000,
4112:         "sku-0703": 100000,
4113:         "sku-0704": 100000,
4114:         "sku-0705": 100000,
4115:         "sku-0706": 100000,
4116:         "sku-0707": 100000,
4117:         "sku-0708": 100000,
4118:         "sku-0709": 100000,
4119:         "sku-0710": 100000,
4120:         "sku-0711": 100000,
4121:         "sku-0712": 100000,
4122:         "sku-0713": 100000,
4123:         "sku-0714": 100000,
4124:         "sku-0715": 100000,
4125:         "sku-0716": 100000,
4126:         "sku-0717": 100000,
4127:         "sku-0718": 100000,
4128:         "sku-0719": 100000,
4129:         "sku-0720": 100000,
4130:         "sku-0721": 100000,
4131:         "sku-0722": 100000,
4132:         "sku-0723": 100000,
4133:         "sku-0724": 100000,
4134:         "sku-0725": 100000,
4135:         "sku-0726": 100000,
4136:         "sku-0727": 100000,
4137:         "sku-0728": 100000,
4138:         "sku-0729": 100000,
4139:         "sku-0730": 100000,
4140:         "sku-0731": 100000,
4141:         "sku-0732": 100000,
4142:         "sku-0733": 100000,
4143:         "sku-0734": 100000,
4144:         "sku-0735": 100000,
4145:         "sku-0736": 100000,
4146:         "sku-0737": 100000,
4147:         "sku-0738": 100000,
4148:         "sku-0739": 100000,
4149:         "sku-0740": 100000,
4150:         "sku-0741": 100000,
4151:         "sku-0742": 100000,
4152:         "sku-0743": 100000,
4153:         "sku-0744": 100000,
4154:         "sku-0745": 100000,
4155:         "sku-0746": 100000,
4156:         "sku-0747": 100000,
4157:         "sku-0748": 100000,
4158:         "sku-0749": 100000,
4159:         "sku-0750": 100000,
4160:         "sku-0751": 100000,
4161:         "sku-0752": 100000,
4162:         "sku-0753": 100000,
4163:         "sku-0754": 100000,
4164:         "sku-0755": 100000,
4165:         "sku-0756": 100000,
4166:         "sku-0757": 100000,
4167:         "sku-0758": 100000,
4168:         "sku-0759": 100000,
4169:         "sku-0760": 100000,
4170:         "sku-0761": 100000,
4171:         "sku-0762": 100000,
4172:         "sku-0763": 100000,
4173:         "sku-0764": 100000,
4174:         "sku-0765": 100000,
4175:         "sku-0766": 100000,
4176:         "sku-0767": 100000,
4177:         "sku-0768": 100000,
4178:         "sku-0769": 100000,
4179:         "sku-0770": 100000,
4180:         "sku-0771": 100000,
4181:         "sku-0772": 100000,
4182:         "sku-0773": 100000,
4183:         "sku-0774": 100000,
4184:         "sku-0775": 100000,
4185:         "sku-0776": 100000,
4186:         "sku-0777": 100000,
4187:         "sku-0778": 100000,
4188:         "sku-0779": 100000,
4189:         "sku-0780": 100000,
4190:         "sku-0781": 100000,
4191:         "sku-0782": 100000,
4192:         "sku-0783": 100000,
4193:         "sku-0784": 100000,
4194:         "sku-0785": 100000,
4195:         "sku-0786": 100000,
4196:         "sku-0787": 100000,
4197:         "sku-0788": 100000,
4198:         "sku-0789": 100000,
4199:         "sku-0790": 100000,
4200:         "sku-0791": 100000,
4201:         "sku-0792": 100000,
4202:         "sku-0793": 100000,
4203:         "sku-0794": 100000,
4204:         "sku-0795": 100000,
4205:         "sku-0796": 100000,
4206:         "sku-0797": 100000,
4207:         "sku-0798": 100000,
4208:         "sku-0799": 100000,
4209:         "sku-0800": 100000,
4210:         "sku-0801": 100000,
4211:         "sku-0802": 100000,
4212:         "sku-0803": 100000,
4213:         "sku-0804": 100000,
4214:         "sku-0805": 100000,
4215:         "sku-0806": 100000,
4216:         "sku-0807": 100000,
4217:         "sku-0808": 100000,
4218:         "sku-0809": 100000,
4219:         "sku-0810": 100000,
4220:         "sku-0811": 100000,
4221:         "sku-0812": 100000,
4222:         "sku-0813": 100000,
4223:         "sku-0814": 100000,
4224:         "sku-0815": 100000,
4225:         "sku-0816": 100000,
4226:         "sku-0817": 100000,
4227:         "sku-0818": 100000,
4228:         "sku-0819": 100000,
4229:         "sku-0820": 100000,
4230:         "sku-0821": 100000,
4231:         "sku-0822": 100000,
4232:         "sku-0823": 100000,
4233:         "sku-0824": 100000,
4234:         "sku-0825": 100000,
4235:         "sku-0826": 100000,
4236:         "sku-0827": 100000,
4237:         "sku-0828": 100000,
4238:         "sku-0829": 100000,
4239:         "sku-0830": 100000,
4240:         "sku-0831": 100000,
4241:         "sku-0832": 100000,
4242:         "sku-0833": 100000,
4243:         "sku-0834": 100000,
4244:         "sku-0835": 100000,
4245:         "sku-0836": 100000,
4246:         "sku-0837": 100000,
4247:         "sku-0838": 100000,
4248:         "sku-0839": 100000,
4249:         "sku-0840": 100000,
4250:         "sku-0841": 100000,
4251:         "sku-0842": 100000,
4252:         "sku-0843": 100000,
4253:         "sku-0844": 100000,
4254:         "sku-0845": 100000,
4255:         "sku-0846": 100000,
4256:         "sku-0847": 100000,
4257:         "sku-0848": 100000,
4258:         "sku-0849": 100000,
4259:         "sku-0850": 100000,
4260:         "sku-0851": 100000,
4261:         "sku-0852": 100000,
4262:         "sku-0853": 100000,
4263:         "sku-0854": 100000,
4264:         "sku-0855": 100000,
4265:         "sku-0856": 100000,
4266:         "sku-0857": 100000,
4267:         "sku-0858": 100000,
4268:         "sku-0859": 100000,
4269:         "sku-0860": 100000,
4270:         "sku-0861": 100000,
4271:         "sku-0862": 100000,
4272:         "sku-0863": 100000,
4273:         "sku-0864": 100000,
4274:         "sku-0865": 100000,
4275:         "sku-0866": 100000,
4276:         "sku-0867": 100000,
4277:         "sku-0868": 100000,
4278:         "sku-0869": 100000,
4279:         "sku-0870": 100000,
4280:         "sku-0871": 100000,
4281:         "sku-0872": 100000,
4282:         "sku-0873": 100000,
4283:         "sku-0874": 100000,
4284:         "sku-0875": 100000,
4285:         "sku-0876": 100000,
4286:         "sku-0877": 100000,
4287:         "sku-0878": 100000,
4288:         "sku-0879": 100000,
4289:         "sku-0880": 100000,
4290:         "sku-0881": 100000,
4291:         "sku-0882": 100000,
4292:         "sku-0883": 100000,
4293:         "sku-0884": 100000,
4294:         "sku-0885": 100000,
4295:         "sku-0886": 100000,
4296:         "sku-0887": 100000,
4297:         "sku-0888": 100000,
4298:         "sku-0889": 100000,
4299:         "sku-0890": 100000,
4300:         "sku-0891": 100000,
4301:         "sku-0892": 100000,
4302:         "sku-0893": 100000,
4303:         "sku-0894": 100000,
4304:         "sku-0895": 100000,
4305:         "sku-0896": 100000,
4306:         "sku-0897": 100000,
4307:         "sku-0898": 100000,
4308:         "sku-0899": 100000,
4309:         "sku-0900": 100000,
4310:         "sku-0901": 100000,
4311:         "sku-0902": 100000,
4312:         "sku-0903": 100000,
4313:         "sku-0904": 100000,
4314:         "sku-0905": 100000,
4315:         "sku-0906": 100000,
4316:         "sku-0907": 100000,
4317:         "sku-0908": 100000,
4318:         "sku-0909": 100000,
4319:         "sku-0910": 100000,
4320:         "sku-0911": 100000,
4321:         "sku-0912": 100000,
4322:         "sku-0913": 100000,
4323:         "sku-0914": 100000,
4324:         "sku-0915": 100000,
4325:         "sku-0916": 100000,
4326:         "sku-0917": 100000,
4327:         "sku-0918": 100000,
4328:         "sku-0919": 100000,
4329:         "sku-0920": 100000,
4330:         "sku-0921": 100000,
4331:         "sku-0922": 100000,
4332:         "sku-0923": 100000,
4333:         "sku-0924": 100000,
4334:         "sku-0925": 100000,
4335:         "sku-0926": 100000,
4336:         "sku-0927": 100000,
4337:         "sku-0928": 100000,
4338:         "sku-0929": 100000,
4339:         "sku-0930": 100000,
4340:         "sku-0931": 100000,
4341:         "sku-0932": 100000,
4342:         "sku-0933": 100000,
4343:         "sku-0934": 100000,
4344:         "sku-0935": 100000,
4345:         "sku-0936": 100000,
4346:         "sku-0937": 100000,
4347:         "sku-0938": 100000,
4348:         "sku-0939": 100000,
4349:         "sku-0940": 100000,
4350:         "sku-0941": 100000,
4351:         "sku-0942": 100000,
4352:         "sku-0943": 100000,
4353:         "sku-0944": 100000,
4354:         "sku-0945": 100000,
4355:         "sku-0946": 100000,
4356:         "sku-0947": 100000,
4357:         "sku-0948": 100000,
4358:         "sku-0949": 100000,
4359:         "sku-0950": 100000,
4360:         "sku-0951": 100000,
4361:         "sku-0952": 100000,
4362:         "sku-0953": 100000,
4363:         "sku-0954": 100000,
4364:         "sku-0955": 100000,
4365:         "sku-0956": 100000,
4366:         "sku-0957": 100000,
4367:         "sku-0958": 100000,
4368:         "sku-0959": 100000,
4369:         "sku-0960": 100000,
4370:         "sku-0961": 100000,
4371:         "sku-0962": 100000,
4372:         "sku-0963": 100000,
4373:         "sku-0964": 100000,
4374:         "sku-0965": 100000,
4375:         "sku-0966": 100000,
4376:         "sku-0967": 100000,
4377:         "sku-0968": 100000,
4378:         "sku-0969": 100000,
4379:         "sku-0970": 100000,
4380:         "sku-0971": 100000,
4381:         "sku-0972": 100000,
4382:         "sku-0973": 100000,
4383:         "sku-0974": 100000,
4384:         "sku-0975": 100000,
4385:         "sku-0976": 100000,
4386:         "sku-0977": 100000,
4387:         "sku-0978": 100000,
4388:         "sku-0979": 100000,
4389:         "sku-0980": 100000,
4390:         "sku-0981": 100000,
4391:         "sku-0982": 100000,
4392:         "sku-0983": 100000,
4393:         "sku-0984": 100000,
4394:         "sku-0985": 100000,
4395:         "sku-0986": 100000,
4396:         "sku-0987": 100000,
4397:         "sku-0988": 100000,
4398:         "sku-0989": 100000,
4399:         "sku-0990": 100000,
4400:         "sku-0991": 100000,
4401:         "sku-0992": 100000,
4402:         "sku-0993": 100000,
4403:         "sku-0994": 100000,
4404:         "sku-0995": 100000,
4405:         "sku-0996": 100000,
4406:         "sku-0997": 100000,
4407:         "sku-0998": 100000,
4408:         "sku-0999": 100000,
4409:         "sku-1000": 100000,
4410:         "sku-1001": 100000,
4411:         "sku-1002": 100000,
4412:         "sku-1003": 100000,
4413:         "sku-1004": 100000,
4414:         "sku-1005": 100000,
4415:         "sku-1006": 100000,
4416:         "sku-1007": 100000,
4417:         "sku-1008": 100000,
4418:         "sku-1009": 100000,
4419:         "sku-1010": 100000,
4420:         "sku-1011": 100000,
4421:         "sku-1012": 100000,
4422:         "sku-1013": 100000,
4423:         "sku-1014": 100000,
4424:         "sku-1015": 100000,
4425:         "sku-1016": 100000,
4426:         "sku-1017": 100000,
4427:         "sku-1018": 100000,
4428:         "sku-1019": 100000,
4429:         "sku-1020": 100000,
4430:         "sku-1021": 100000,
4431:         "sku-1022": 100000,
4432:         "sku-1023": 100000
4433:       },
4434:       "operations": [
4435:         {
4436:           "items": {
4437:             "sku-0001": 10,
4438:             "sku-0049": 8,
4439:             "sku-0852": 1
4440:           },
4441:           "now": 0,
4442:           "op": "reserve",
4443:           "request_id": "request-0",
4444:           "reservation_id": "r-0",
4445:           "ttl": 100000
4446:         },
4447:         {
4448:           "now": 2,
4449:           "op": "available",
4450:           "sku": "sku-0368"
4451:         },
4452:         {
4453:           "now": 4,
4454:           "op": "confirm",
4455:           "request_id": "request-2",
4456:           "reservation_id": "r-0"
4457:         },
4458:         {
4459:           "items": {
4460:             "sku-0437": 8
4461:           },
4462:           "now": 4,
4463:           "op": "reserve",
4464:           "request_id": "request-3",
4465:           "reservation_id": "r-3",
4466:           "ttl": 0
4467:         },
4468:         {
4469:           "items": {
4470:             "sku-0303": 3,
4471:             "sku-0621": 3,
4472:             "sku-0711": 4,
4473:             "sku-0725": 11
4474:           },
4475:           "now": 4,
4476:           "op": "reserve",
4477:           "request_id": "request-4",
4478:           "reservation_id": "r-4",
4479:           "ttl": 0
4480:         },
4481:         {
4482:           "items": {
4483:             "sku-0108": 6,
4484:             "sku-0354": 2,
4485:             "sku-0650": 2
4486:           },
4487:           "now": 6,
4488:           "op": "reserve",
4489:           "request_id": "request-5",
4490:           "reservation_id": "r-5",
4491:           "ttl": null
4492:         },
4493:         {
4494:           "now": 8,
4495:           "op": "available",
4496:           "sku": "sku-0210"
4497:         },
4498:         {
4499:           "items": {
4500:             "sku-0216": 3,
4501:             "sku-0271": 2,
4502:             "sku-0619": 9
4503:           },
4504:           "now": 10,
4505:           "op": "reserve",
4506:           "request_id": "request-7",
4507:           "reservation_id": "r-7",
4508:           "ttl": null
4509:         },
4510:         {
4511:           "items": {
4512:             "sku-0014": 9,
4513:             "sku-0081": 3,
4514:             "sku-0496": 12,
4515:             "sku-0734": 3,
4516:             "sku-0742": 9,
4517:             "sku-0926": 12
4518:           },
4519:           "now": 12,
4520:           "op": "reserve",
4521:           "request_id": "request-8",
4522:           "reservation_id": "r-8",
4523:           "ttl": 100000
4524:         },
4525:         {
4526:           "items": {
4527:             "sku-0001": 10,
4528:             "sku-0049": 8,
4529:             "sku-0852": 1
4530:           },
4531:           "now": 13,
4532:           "op": "reserve",
4533:           "request_id": "request-0",
4534:           "reservation_id": "r-0",
4535:           "ttl": 100000
4536:         },
4537:         {
4538:           "items": {
4539:             "sku-0785": 3
4540:           },
4541:           "now": 14,
4542:           "op": "reserve",
4543:           "request_id": "request-10",
4544:           "reservation_id": "r-10",
4545:           "ttl": 8
4546:         },
4547:         {
4548:           "now": 15,
4549:           "op": "available",
4550:           "sku": "sku-0752"
4551:         },
4552:         {
4553:           "now": 17,
4554:           "op": "confirm",
4555:           "request_id": "request-12",
4556:           "reservation_id": "r-7"
4557:         },
4558:         {
4559:           "items": {
4560:             "sku-0007": 9,
4561:             "sku-0092": 2,
4562:             "sku-0239": 8,
4563:             "sku-0329": 1,
4564:             "sku-0339": 3,
4565:             "sku-0447": 9,
4566:             "sku-0682": 8,
4567:             "sku-0869": 3
4568:           },
4569:           "now": 17,
4570:           "op": "reserve",
4571:           "request_id": "request-13",
4572:           "reservation_id": "r-13",
4573:           "ttl": 100000
4574:         },
4575:         {
4576:           "now": 17,
4577:           "op": "confirm",
4578:           "request_id": "request-14",
4579:           "reservation_id": "r-3"
4580:         },
4581:         {
4582:           "items": {
4583:             "sku-0080": 7,
4584:             "sku-0274": 9,
4585:             "sku-0516": 4,
4586:             "sku-0577": 12,
4587:             "sku-0646": 8,
4588:             "sku-0859": 4
4589:           },
4590:           "now": 19,
4591:           "op": "reserve",
4592:           "request_id": "request-15",
4593:           "reservation_id": "r-15",
4594:           "ttl": 0
4595:         },
4596:         {
4597:           "items": {
4598:             "sku-0223": 12,
4599:             "sku-0349": 7,
4600:             "sku-0367": 1,
4601:             "sku-0411": 4,
4602:             "sku-0525": 10,
4603:             "sku-0530": 11,
4604:             "sku-0532": 5,
4605:             "sku-0743": 8
4606:           },
4607:           "now": 19,
4608:           "op": "reserve",
4609:           "request_id": "request-16",
4610:           "reservation_id": "r-16",
4611:           "ttl": 100000
4612:         },
4613:         {
4614:           "items": {
4615:             "sku-0825": 12
4616:           },
4617:           "now": 19,
4618:           "op": "reserve",
4619:           "request_id": "request-17",
4620:           "reservation_id": "r-17",
4621:           "ttl": 64
4622:         },
4623:         {
4624:           "items": {
4625:             "sku-0089": 8
4626:           },
4627:           "now": 19,
4628:           "op": "reserve",
4629:           "request_id": "request-18",
4630:           "reservation_id": "r-18",
4631:           "ttl": 0
4632:         },
4633:         {
4634:           "now": 21,
4635:           "op": "cancel",
4636:           "request_id": "request-19",
4637:           "reservation_id": "missing-19"
4638:         },
4639:         {
4640:           "now": 22,
4641:           "op": "available",
4642:           "sku": "sku-0900"
4643:         },
4644:         {
4645:           "now": 24,
4646:           "op": "confirm",
4647:           "request_id": "request-21",
4648:           "reservation_id": "r-7"
4649:         },
4650:         {
4651:           "now": 25,
4652:           "op": "available",
4653:           "sku": "sku-0748"
4654:         },
4655:         {
4656:           "items": {
4657:             "sku-0249": 2,
4658:             "sku-0258": 12,
4659:             "sku-0573": 11,
4660:             "sku-0621": 12,
4661:             "sku-0842": 3,
4662:             "sku-0980": 6
4663:           },
4664:           "now": 26,
4665:           "op": "reserve",
4666:           "request_id": "request-23",
4667:           "reservation_id": "r-23",
4668:           "ttl": 1
4669:         },
4670:         {
4671:           "items": {
4672:             "sku-0211": 10,
4673:             "sku-0422": 8,
4674:             "sku-0465": 1,
4675:             "sku-0532": 1,
4676:             "sku-0583": 12,
4677:             "sku-0683": 1,
4678:             "sku-0994": 12
4679:           },
4680:           "now": 27,
4681:           "op": "reserve",
4682:           "request_id": "request-24",
4683:           "reservation_id": "r-24",
4684:           "ttl": 100000
4685:         },
4686:         {
4687:           "now": 27,
4688:           "op": "confirm",
4689:           "request_id": "request-25",
4690:           "reservation_id": "r-16"
4691:         },
4692:         {
4693:           "now": 28,
4694:           "op": "cancel",
4695:           "request_id": "request-19",
4696:           "reservation_id": "missing-19"
4697:         },
4698:         {
4699:           "now": 30,
4700:           "op": "cancel",
4701:           "request_id": "request-27",
4702:           "reservation_id": "missing-27"
4703:         },
4704:         {
4705:           "items": {
4706:             "sku-0222": 7,
4707:             "sku-0235": 11,
4708:             "sku-0609": 2,
4709:             "sku-0624": 2,
4710:             "sku-0820": 1,
4711:             "sku-0937": 12
4712:           },
4713:           "now": 31,
4714:           "op": "reserve",
4715:           "request_id": "request-28",
4716:           "reservation_id": "r-28",
4717:           "ttl": 8
4718:         },
4719:         {
4720:           "items": {
4721:             "sku-0017": 1,
4722:             "sku-0160": 11,
4723:             "sku-0685": 2,
4724:             "sku-0865": 8
4725:           },
4726:           "now": 33,
4727:           "op": "reserve",
4728:           "request_id": "request-29",
4729:           "reservation_id": "r-29",
4730:           "ttl": 0
4731:         },
4732:         {
4733:           "now": 35,
4734:           "op": "confirm",
4735:           "request_id": "request-30",
4736:           "reservation_id": "r-3"
4737:         },
4738:         {
4739:           "now": 37,
4740:           "op": "confirm",
4741:           "request_id": "request-25",
4742:           "reservation_id": "r-16"
4743:         }
4744:       ]
4745:     }
4746:   },
4747:   {
4748:     "expected": {
4749:       "available": {
4750:         "sku-0000": 219,
4751:         "sku-0001": 108,
4752:         "sku-0002": 204,
4753:         "sku-0003": 76,
4754:         "sku-0004": 248,
4755:         "sku-0005": 244,
4756:         "sku-0006": 208,
4757:         "sku-0007": 227,
4758:         "sku-0008": 155,
4759:         "sku-0009": 83,
4760:         "sku-0010": 91,
4761:         "sku-0011": 109,
4762:         "sku-0012": 78,
4763:         "sku-0013": 191,
4764:         "sku-0014": 197,
4765:         "sku-0015": 194,
4766:         "sku-0016": 123,
4767:         "sku-0017": 73,
4768:         "sku-0018": 58,
4769:         "sku-0019": 199,
4770:         "sku-0020": 165,
4771:         "sku-0021": 75,
4772:         "sku-0022": 66,
4773:         "sku-0023": 204,
4774:         "sku-0024": 98,
4775:         "sku-0025": 77,
4776:         "sku-0026": 156,
4777:         "sku-0027": 188,
4778:         "sku-0028": 86,
4779:         "sku-0029": 172,
4780:         "sku-0030": 171,
4781:         "sku-0031": 138,
4782:         "sku-0032": 223,
4783:         "sku-0033": 206,
4784:         "sku-0034": 236,
4785:         "sku-0035": 176,
4786:         "sku-0036": 207,
4787:         "sku-0037": 183,
4788:         "sku-0038": 185,
4789:         "sku-0039": 250,
4790:         "sku-0040": 226,
4791:         "sku-0041": 166,
4792:         "sku-0042": 113,
4793:         "sku-0043": 207,
4794:         "sku-0044": 238,
4795:         "sku-0045": 73,
4796:         "sku-0046": 156,
4797:         "sku-0047": 198,
4798:         "sku-0048": 198,
4799:         "sku-0049": 152,
4800:         "sku-0050": 110,
4801:         "sku-0051": 194,
4802:         "sku-0052": 190,
4803:         "sku-0053": 50,
4804:         "sku-0054": 96,
4805:         "sku-0055": 109,
4806:         "sku-0056": 205,
4807:         "sku-0057": 87,
4808:         "sku-0058": 229,
4809:         "sku-0059": 238,
4810:         "sku-0060": 69,
4811:         "sku-0061": 138,
4812:         "sku-0062": 239,
4813:         "sku-0063": 155,
4814:         "sku-0064": 234,
4815:         "sku-0065": 218,
4816:         "sku-0066": 114,
4817:         "sku-0067": 177,
4818:         "sku-0068": 66,
4819:         "sku-0069": 59,
4820:         "sku-0070": 128,
4821:         "sku-0071": 148,
4822:         "sku-0072": 158,
4823:         "sku-0073": 174,
4824:         "sku-0074": 164,
4825:         "sku-0075": 198,
4826:         "sku-0076": 178,
4827:         "sku-0077": 93,
4828:         "sku-0078": 130,
4829:         "sku-0079": 193,
4830:         "sku-0080": 107,
4831:         "sku-0081": 239,
4832:         "sku-0082": 168,
4833:         "sku-0083": 60,
4834:         "sku-0084": 69,
4835:         "sku-0085": 232,
4836:         "sku-0086": 180,
4837:         "sku-0087": 142,
4838:         "sku-0088": 219,
4839:         "sku-0089": 78,
4840:         "sku-0090": 115,
4841:         "sku-0091": 154,
4842:         "sku-0092": 150,
4843:         "sku-0093": 103,
4844:         "sku-0094": 202,
4845:         "sku-0095": 248,
4846:         "sku-0096": 108,
4847:         "sku-0097": 180,
4848:         "sku-0098": 83,
4849:         "sku-0099": 149,
4850:         "sku-0100": 172,
4851:         "sku-0101": 62,
4852:         "sku-0102": 221,
4853:         "sku-0103": 201,
4854:         "sku-0104": 72,
4855:         "sku-0105": 82,
4856:         "sku-0106": 213,
4857:         "sku-0107": 202,
4858:         "sku-0108": 201,
4859:         "sku-0109": 136,
4860:         "sku-0110": 221,
4861:         "sku-0111": 103,
4862:         "sku-0112": 205,
4863:         "sku-0113": 225,
4864:         "sku-0114": 85,
4865:         "sku-0115": 140,
4866:         "sku-0116": 77,
4867:         "sku-0117": 128,
4868:         "sku-0118": 162,
4869:         "sku-0119": 170,
4870:         "sku-0120": 250,
4871:         "sku-0121": 161,
4872:         "sku-0122": 207,
4873:         "sku-0123": 207,
4874:         "sku-0124": 213,
4875:         "sku-0125": 54,
4876:         "sku-0126": 239,
4877:         "sku-0127": 141,
4878:         "sku-0128": 165,
4879:         "sku-0129": 125,
4880:         "sku-0130": 88,
4881:         "sku-0131": 73,
4882:         "sku-0132": 89,
4883:         "sku-0133": 145,
4884:         "sku-0134": 229,
4885:         "sku-0135": 182,
4886:         "sku-0136": 214,
4887:         "sku-0137": 141,
4888:         "sku-0138": 141,
4889:         "sku-0139": 140,
4890:         "sku-0140": 80,
4891:         "sku-0141": 160,
4892:         "sku-0142": 244,
4893:         "sku-0143": 101,
4894:         "sku-0144": 65,
4895:         "sku-0145": 126,
4896:         "sku-0146": 133,
4897:         "sku-0147": 50,
4898:         "sku-0148": 231,
4899:         "sku-0149": 243,
4900:         "sku-0150": 174,
4901:         "sku-0151": 179,
4902:         "sku-0152": 171,
4903:         "sku-0153": 242,
4904:         "sku-0154": 128,
4905:         "sku-0155": 246,
4906:         "sku-0156": 179,
4907:         "sku-0157": 68,
4908:         "sku-0158": 157,
4909:         "sku-0159": 181,
4910:         "sku-0160": 201,
4911:         "sku-0161": 179,
4912:         "sku-0162": 77,
4913:         "sku-0163": 131,
4914:         "sku-0164": 139,
4915:         "sku-0165": 183,
4916:         "sku-0166": 228,
4917:         "sku-0167": 165,
4918:         "sku-0168": 191,
4919:         "sku-0169": 223,
4920:         "sku-0170": 177,
4921:         "sku-0171": 176,
4922:         "sku-0172": 169,
4923:         "sku-0173": 171,
4924:         "sku-0174": 197,
4925:         "sku-0175": 124,
4926:         "sku-0176": 215,
4927:         "sku-0177": 130,
4928:         "sku-0178": 187,
4929:         "sku-0179": 135,
4930:         "sku-0180": 212,
4931:         "sku-0181": 110,
4932:         "sku-0182": 123,
4933:         "sku-0183": 219,
4934:         "sku-0184": 85,
4935:         "sku-0185": 205,
4936:         "sku-0186": 229,
4937:         "sku-0187": 173,
4938:         "sku-0188": 158,
4939:         "sku-0189": 158,
4940:         "sku-0190": 115,
4941:         "sku-0191": 152,
4942:         "sku-0192": 147,
4943:         "sku-0193": 122,
4944:         "sku-0194": 202,
4945:         "sku-0195": 151,
4946:         "sku-0196": 215,
4947:         "sku-0197": 129,
4948:         "sku-0198": 167,
4949:         "sku-0199": 83,
4950:         "sku-0200": 98,
4951:         "sku-0201": 132,
4952:         "sku-0202": 95,
4953:         "sku-0203": 207,
4954:         "sku-0204": 66,
4955:         "sku-0205": 229,
4956:         "sku-0206": 219,
4957:         "sku-0207": 180,
4958:         "sku-0208": 243,
4959:         "sku-0209": 249,
4960:         "sku-0210": 76,
4961:         "sku-0211": 128,
4962:         "sku-0212": 159,
4963:         "sku-0213": 62,
4964:         "sku-0214": 71,
4965:         "sku-0215": 85,
4966:         "sku-0216": 57,
4967:         "sku-0217": 211,
4968:         "sku-0218": 155,
4969:         "sku-0219": 202,
4970:         "sku-0220": 106,
4971:         "sku-0221": 82,
4972:         "sku-0222": 175,
4973:         "sku-0223": 100,
4974:         "sku-0224": 129,
4975:         "sku-0225": 99,
4976:         "sku-0226": 98,
4977:         "sku-0227": 238,
4978:         "sku-0228": 137,
4979:         "sku-0229": 209,
4980:         "sku-0230": 80,
4981:         "sku-0231": 64,
4982:         "sku-0232": 244,
4983:         "sku-0233": 190,
4984:         "sku-0234": 209,
4985:         "sku-0235": 137,
4986:         "sku-0236": 146,
4987:         "sku-0237": 201,
4988:         "sku-0238": 139,
4989:         "sku-0239": 215,
4990:         "sku-0240": 56,
4991:         "sku-0241": 73,
4992:         "sku-0242": 100,
4993:         "sku-0243": 136,
4994:         "sku-0244": 119,
4995:         "sku-0245": 217,
4996:         "sku-0246": 101,
4997:         "sku-0247": 71,
4998:         "sku-0248": 169,
4999:         "sku-0249": 168,
5000:         "sku-0250": 120,
5001:         "sku-0251": 70,
5002:         "sku-0252": 87,
5003:         "sku-0253": 94,
5004:         "sku-0254": 112,
5005:         "sku-0255": 169,
5006:         "sku-0256": 173,
5007:         "sku-0257": 135,
5008:         "sku-0258": 92,
5009:         "sku-0259": 177,
5010:         "sku-0260": 59,
5011:         "sku-0261": 194,
5012:         "sku-0262": 139,
5013:         "sku-0263": 237,
5014:         "sku-0264": 197,
5015:         "sku-0265": 149,
5016:         "sku-0266": 161,
5017:         "sku-0267": 93,
5018:         "sku-0268": 52,
5019:         "sku-0269": 177,
5020:         "sku-0270": 241,
5021:         "sku-0271": 55,
5022:         "sku-0272": 83,
5023:         "sku-0273": 74,
5024:         "sku-0274": 153,
5025:         "sku-0275": 191,
5026:         "sku-0276": 170,
5027:         "sku-0277": 162,
5028:         "sku-0278": 104,
5029:         "sku-0279": 95,
5030:         "sku-0280": 111,
5031:         "sku-0281": 215,
5032:         "sku-0282": 90,
5033:         "sku-0283": 242,
5034:         "sku-0284": 110,
5035:         "sku-0285": 74,
5036:         "sku-0286": 51,
5037:         "sku-0287": 163,
5038:         "sku-0288": 125,
5039:         "sku-0289": 117,
5040:         "sku-0290": 66,
5041:         "sku-0291": 249,
5042:         "sku-0292": 151,
5043:         "sku-0293": 137,
5044:         "sku-0294": 203,
5045:         "sku-0295": 237,
5046:         "sku-0296": 140,
5047:         "sku-0297": 203,
5048:         "sku-0298": 231,
5049:         "sku-0299": 187,
5050:         "sku-0300": 100,
5051:         "sku-0301": 195,
5052:         "sku-0302": 209,
5053:         "sku-0303": 177,
5054:         "sku-0304": 157,
5055:         "sku-0305": 52,
5056:         "sku-0306": 117,
5057:         "sku-0307": 93,
5058:         "sku-0308": 234,
5059:         "sku-0309": 115,
5060:         "sku-0310": 222,
5061:         "sku-0311": 109,
5062:         "sku-0312": 91,
5063:         "sku-0313": 227,
5064:         "sku-0314": 100,
5065:         "sku-0315": 178,
5066:         "sku-0316": 238,
5067:         "sku-0317": 186,
5068:         "sku-0318": 81,
5069:         "sku-0319": 52,
5070:         "sku-0320": 179,
5071:         "sku-0321": 164,
5072:         "sku-0322": 68,
5073:         "sku-0323": 80,
5074:         "sku-0324": 138,
5075:         "sku-0325": 165,
5076:         "sku-0326": 172,
5077:         "sku-0327": 113,
5078:         "sku-0328": 130,
5079:         "sku-0329": 235,
5080:         "sku-0330": 221,
5081:         "sku-0331": 152,
5082:         "sku-0332": 181,
5083:         "sku-0333": 227,
5084:         "sku-0334": 193,
5085:         "sku-0335": 201,
5086:         "sku-0336": 172,
5087:         "sku-0337": 215,
5088:         "sku-0338": 160,
5089:         "sku-0339": 212,
5090:         "sku-0340": 165,
5091:         "sku-0341": 76,
5092:         "sku-0342": 90,
5093:         "sku-0343": 151,
5094:         "sku-0344": 224,
5095:         "sku-0345": 139,
5096:         "sku-0346": 59,
5097:         "sku-0347": 119,
5098:         "sku-0348": 247,
5099:         "sku-0349": 68,
5100:         "sku-0350": 64,
5101:         "sku-0351": 144,
5102:         "sku-0352": 122,
5103:         "sku-0353": 148,
5104:         "sku-0354": 64,
5105:         "sku-0355": 191,
5106:         "sku-0356": 90,
5107:         "sku-0357": 193,
5108:         "sku-0358": 211,
5109:         "sku-0359": 64,
5110:         "sku-0360": 196,
5111:         "sku-0361": 138,
5112:         "sku-0362": 86,
5113:         "sku-0363": 58,
5114:         "sku-0364": 173,
5115:         "sku-0365": 113,
5116:         "sku-0366": 153,
5117:         "sku-0367": 154,
5118:         "sku-0368": 139,
5119:         "sku-0369": 161,
5120:         "sku-0370": 168,
5121:         "sku-0371": 134,
5122:         "sku-0372": 146,
5123:         "sku-0373": 226,
5124:         "sku-0374": 183,
5125:         "sku-0375": 66,
5126:         "sku-0376": 108,
5127:         "sku-0377": 98,
5128:         "sku-0378": 60,
5129:         "sku-0379": 209,
5130:         "sku-0380": 102,
5131:         "sku-0381": 231,
5132:         "sku-0382": 188,
5133:         "sku-0383": 75,
5134:         "sku-0384": 165,
5135:         "sku-0385": 184,
5136:         "sku-0386": 215,
5137:         "sku-0387": 124,
5138:         "sku-0388": 216,
5139:         "sku-0389": 246,
5140:         "sku-0390": 180,
5141:         "sku-0391": 130,
5142:         "sku-0392": 175,
5143:         "sku-0393": 187,
5144:         "sku-0394": 196,
5145:         "sku-0395": 87,
5146:         "sku-0396": 77,
5147:         "sku-0397": 230,
5148:         "sku-0398": 193,
5149:         "sku-0399": 116,
5150:         "sku-0400": 194,
5151:         "sku-0401": 231,
5152:         "sku-0402": 144,
5153:         "sku-0403": 93,
5154:         "sku-0404": 139,
5155:         "sku-0405": 140,
5156:         "sku-0406": 144,
5157:         "sku-0407": 201,
5158:         "sku-0408": 189,
5159:         "sku-0409": 82,
5160:         "sku-0410": 74,
5161:         "sku-0411": 95,
5162:         "sku-0412": 212,
5163:         "sku-0413": 145,
5164:         "sku-0414": 118,
5165:         "sku-0415": 247,
5166:         "sku-0416": 144,
5167:         "sku-0417": 156,
5168:         "sku-0418": 133,
5169:         "sku-0419": 241,
5170:         "sku-0420": 176,
5171:         "sku-0421": 53,
5172:         "sku-0422": 158,
5173:         "sku-0423": 76,
5174:         "sku-0424": 59,
5175:         "sku-0425": 163,
5176:         "sku-0426": 236,
5177:         "sku-0427": 245,
5178:         "sku-0428": 122,
5179:         "sku-0429": 202,
5180:         "sku-0430": 153,
5181:         "sku-0431": 167,
5182:         "sku-0432": 55,
5183:         "sku-0433": 210,
5184:         "sku-0434": 103,
5185:         "sku-0435": 66,
5186:         "sku-0436": 68,
5187:         "sku-0437": 107,
5188:         "sku-0438": 158,
5189:         "sku-0439": 188,
5190:         "sku-0440": 68,
5191:         "sku-0441": 197,
5192:         "sku-0442": 179,
5193:         "sku-0443": 71,
5194:         "sku-0444": 209,
5195:         "sku-0445": 105,
5196:         "sku-0446": 109,
5197:         "sku-0447": 65,
5198:         "sku-0448": 93,
5199:         "sku-0449": 121,
5200:         "sku-0450": 119,
5201:         "sku-0451": 157,
5202:         "sku-0452": 203,
5203:         "sku-0453": 176,
5204:         "sku-0454": 213,
5205:         "sku-0455": 210,
5206:         "sku-0456": 75,
5207:         "sku-0457": 55,
5208:         "sku-0458": 205,
5209:         "sku-0459": 70,
5210:         "sku-0460": 193,
5211:         "sku-0461": 112,
5212:         "sku-0462": 50,
5213:         "sku-0463": 97,
5214:         "sku-0464": 206,
5215:         "sku-0465": 169,
5216:         "sku-0466": 250,
5217:         "sku-0467": 199,
5218:         "sku-0468": 148,
5219:         "sku-0469": 146,
5220:         "sku-0470": 144,
5221:         "sku-0471": 227,
5222:         "sku-0472": 196,
5223:         "sku-0473": 66,
5224:         "sku-0474": 192,
5225:         "sku-0475": 174,
5226:         "sku-0476": 130,
5227:         "sku-0477": 54,
5228:         "sku-0478": 139,
5229:         "sku-0479": 129,
5230:         "sku-0480": 79,
5231:         "sku-0481": 189,
5232:         "sku-0482": 188,
5233:         "sku-0483": 196,
5234:         "sku-0484": 167,
5235:         "sku-0485": 164,
5236:         "sku-0486": 146,
5237:         "sku-0487": 167,
5238:         "sku-0488": 81,
5239:         "sku-0489": 154,
5240:         "sku-0490": 148,
5241:         "sku-0491": 148,
5242:         "sku-0492": 183,
5243:         "sku-0493": 196,
5244:         "sku-0494": 166,
5245:         "sku-0495": 156,
5246:         "sku-0496": 158,
5247:         "sku-0497": 102,
5248:         "sku-0498": 95,
5249:         "sku-0499": 181,
5250:         "sku-0500": 181,
5251:         "sku-0501": 133,
5252:         "sku-0502": 110,
5253:         "sku-0503": 130,
5254:         "sku-0504": 201,
5255:         "sku-0505": 168,
5256:         "sku-0506": 72,
5257:         "sku-0507": 96,
5258:         "sku-0508": 246,
5259:         "sku-0509": 227,
5260:         "sku-0510": 204,
5261:         "sku-0511": 146,
5262:         "sku-0512": 234,
5263:         "sku-0513": 149,
5264:         "sku-0514": 167,
5265:         "sku-0515": 240,
5266:         "sku-0516": 139,
5267:         "sku-0517": 105,
5268:         "sku-0518": 237,
5269:         "sku-0519": 91,
5270:         "sku-0520": 233,
5271:         "sku-0521": 200,
5272:         "sku-0522": 225,
5273:         "sku-0523": 92,
5274:         "sku-0524": 248,
5275:         "sku-0525": 48,
5276:         "sku-0526": 65,
5277:         "sku-0527": 233,
5278:         "sku-0528": 101,
5279:         "sku-0529": 203,
5280:         "sku-0530": 122,
5281:         "sku-0531": 95,
5282:         "sku-0532": 207,
5283:         "sku-0533": 77,
5284:         "sku-0534": 198,
5285:         "sku-0535": 81,
5286:         "sku-0536": 228,
5287:         "sku-0537": 108,
5288:         "sku-0538": 204,
5289:         "sku-0539": 218,
5290:         "sku-0540": 195,
5291:         "sku-0541": 127,
5292:         "sku-0542": 90,
5293:         "sku-0543": 104,
5294:         "sku-0544": 177,
5295:         "sku-0545": 231,
5296:         "sku-0546": 144,
5297:         "sku-0547": 238,
5298:         "sku-0548": 105,
5299:         "sku-0549": 166,
5300:         "sku-0550": 69,
5301:         "sku-0551": 118,
5302:         "sku-0552": 190,
5303:         "sku-0553": 188,
5304:         "sku-0554": 230,
5305:         "sku-0555": 210,
5306:         "sku-0556": 132,
5307:         "sku-0557": 81,
5308:         "sku-0558": 192,
5309:         "sku-0559": 169,
5310:         "sku-0560": 194,
5311:         "sku-0561": 74,
5312:         "sku-0562": 66,
5313:         "sku-0563": 206,
5314:         "sku-0564": 122,
5315:         "sku-0565": 222,
5316:         "sku-0566": 65,
5317:         "sku-0567": 80,
5318:         "sku-0568": 182,
5319:         "sku-0569": 153,
5320:         "sku-0570": 210,
5321:         "sku-0571": 154,
5322:         "sku-0572": 175,
5323:         "sku-0573": 83,
5324:         "sku-0574": 213,
5325:         "sku-0575": 57,
5326:         "sku-0576": 215,
5327:         "sku-0577": 132,
5328:         "sku-0578": 87,
5329:         "sku-0579": 131,
5330:         "sku-0580": 117,
5331:         "sku-0581": 248,
5332:         "sku-0582": 232,
5333:         "sku-0583": 157,
5334:         "sku-0584": 56,
5335:         "sku-0585": 130,
5336:         "sku-0586": 177,
5337:         "sku-0587": 77,
5338:         "sku-0588": 194,
5339:         "sku-0589": 160,
5340:         "sku-0590": 68,
5341:         "sku-0591": 176,
5342:         "sku-0592": 173,
5343:         "sku-0593": 200,
5344:         "sku-0594": 95,
5345:         "sku-0595": 121,
5346:         "sku-0596": 82,
5347:         "sku-0597": 219,
5348:         "sku-0598": 223,
5349:         "sku-0599": 179,
5350:         "sku-0600": 176,
5351:         "sku-0601": 69,
5352:         "sku-0602": 75,
5353:         "sku-0603": 96,
5354:         "sku-0604": 66,
5355:         "sku-0605": 62,
5356:         "sku-0606": 158,
5357:         "sku-0607": 57,
5358:         "sku-0608": 205,
5359:         "sku-0609": 190,
5360:         "sku-0610": 98,
5361:         "sku-0611": 143,
5362:         "sku-0612": 175,
5363:         "sku-0613": 119,
5364:         "sku-0614": 217,
5365:         "sku-0615": 224,
5366:         "sku-0616": 84,
5367:         "sku-0617": 94,
5368:         "sku-0618": 58,
5369:         "sku-0619": 124,
5370:         "sku-0620": 189,
5371:         "sku-0621": 180,
5372:         "sku-0622": 223,
5373:         "sku-0623": 246,
5374:         "sku-0624": 176,
5375:         "sku-0625": 66,
5376:         "sku-0626": 77,
5377:         "sku-0627": 208,
5378:         "sku-0628": 159,
5379:         "sku-0629": 211,
5380:         "sku-0630": 80,
5381:         "sku-0631": 54,
5382:         "sku-0632": 157,
5383:         "sku-0633": 98,
5384:         "sku-0634": 229,
5385:         "sku-0635": 163,
5386:         "sku-0636": 214,
5387:         "sku-0637": 229,
5388:         "sku-0638": 155,
5389:         "sku-0639": 206,
5390:         "sku-0640": 188,
5391:         "sku-0641": 232,
5392:         "sku-0642": 205,
5393:         "sku-0643": 151,
5394:         "sku-0644": 52,
5395:         "sku-0645": 151,
5396:         "sku-0646": 153,
5397:         "sku-0647": 100,
5398:         "sku-0648": 169,
5399:         "sku-0649": 138,
5400:         "sku-0650": 121,
5401:         "sku-0651": 100,
5402:         "sku-0652": 85,
5403:         "sku-0653": 67,
5404:         "sku-0654": 92,
5405:         "sku-0655": 84,
5406:         "sku-0656": 162,
5407:         "sku-0657": 131,
5408:         "sku-0658": 57,
5409:         "sku-0659": 132,
5410:         "sku-0660": 143,
5411:         "sku-0661": 55,
5412:         "sku-0662": 83,
5413:         "sku-0663": 210,
5414:         "sku-0664": 153,
5415:         "sku-0665": 138,
5416:         "sku-0666": 63,
5417:         "sku-0667": 130,
5418:         "sku-0668": 171,
5419:         "sku-0669": 122,
5420:         "sku-0670": 115,
5421:         "sku-0671": 238,
5422:         "sku-0672": 100,
5423:         "sku-0673": 249,
5424:         "sku-0674": 152,
5425:         "sku-0675": 229,
5426:         "sku-0676": 188,
5427:         "sku-0677": 191,
5428:         "sku-0678": 242,
5429:         "sku-0679": 95,
5430:         "sku-0680": 110,
5431:         "sku-0681": 87,
5432:         "sku-0682": 121,
5433:         "sku-0683": 237,
5434:         "sku-0684": 112,
5435:         "sku-0685": 116,
5436:         "sku-0686": 152,
5437:         "sku-0687": 60,
5438:         "sku-0688": 135,
5439:         "sku-0689": 171,
5440:         "sku-0690": 172,
5441:         "sku-0691": 168,
5442:         "sku-0692": 117,
5443:         "sku-0693": 240,
5444:         "sku-0694": 100,
5445:         "sku-0695": 132,
5446:         "sku-0696": 217,
5447:         "sku-0697": 80,
5448:         "sku-0698": 234,
5449:         "sku-0699": 203,
5450:         "sku-0700": 135,
5451:         "sku-0701": 209,
5452:         "sku-0702": 223,
5453:         "sku-0703": 120,
5454:         "sku-0704": 225,
5455:         "sku-0705": 211,
5456:         "sku-0706": 189,
5457:         "sku-0707": 70,
5458:         "sku-0708": 241,
5459:         "sku-0709": 126,
5460:         "sku-0710": 243,
5461:         "sku-0711": 228,
5462:         "sku-0712": 194,
5463:         "sku-0713": 122,
5464:         "sku-0714": 162,
5465:         "sku-0715": 61,
5466:         "sku-0716": 118,
5467:         "sku-0717": 122,
5468:         "sku-0718": 218,
5469:         "sku-0719": 93,
5470:         "sku-0720": 180,
5471:         "sku-0721": 136,
5472:         "sku-0722": 182,
5473:         "sku-0723": 104,
5474:         "sku-0724": 198,
5475:         "sku-0725": 118,
5476:         "sku-0726": 229,
5477:         "sku-0727": 239,
5478:         "sku-0728": 59,
5479:         "sku-0729": 198,
5480:         "sku-0730": 64,
5481:         "sku-0731": 182,
5482:         "sku-0732": 228,
5483:         "sku-0733": 101,
5484:         "sku-0734": 178,
5485:         "sku-0735": 220,
5486:         "sku-0736": 90,
5487:         "sku-0737": 200,
5488:         "sku-0738": 126,
5489:         "sku-0739": 165,
5490:         "sku-0740": 53,
5491:         "sku-0741": 175,
5492:         "sku-0742": 225,
5493:         "sku-0743": 222,
5494:         "sku-0744": 53,
5495:         "sku-0745": 63,
5496:         "sku-0746": 130,
5497:         "sku-0747": 248,
5498:         "sku-0748": 78,
5499:         "sku-0749": 89,
5500:         "sku-0750": 212,
5501:         "sku-0751": 129,
5502:         "sku-0752": 80,
5503:         "sku-0753": 77,
5504:         "sku-0754": 193,
5505:         "sku-0755": 81,
5506:         "sku-0756": 152,
5507:         "sku-0757": 206,
5508:         "sku-0758": 171,
5509:         "sku-0759": 89,
5510:         "sku-0760": 223,
5511:         "sku-0761": 194,
5512:         "sku-0762": 134,
5513:         "sku-0763": 114,
5514:         "sku-0764": 56,
5515:         "sku-0765": 84,
5516:         "sku-0766": 188,
5517:         "sku-0767": 52,
5518:         "sku-0768": 63,
5519:         "sku-0769": 240,
5520:         "sku-0770": 108,
5521:         "sku-0771": 126,
5522:         "sku-0772": 144,
5523:         "sku-0773": 212,
5524:         "sku-0774": 117,
5525:         "sku-0775": 241,
5526:         "sku-0776": 228,
5527:         "sku-0777": 175,
5528:         "sku-0778": 124,
5529:         "sku-0779": 102,
5530:         "sku-0780": 65,
5531:         "sku-0781": 174,
5532:         "sku-0782": 69,
5533:         "sku-0783": 207,
5534:         "sku-0784": 59,
5535:         "sku-0785": 123,
5536:         "sku-0786": 97,
5537:         "sku-0787": 183,
5538:         "sku-0788": 101,
5539:         "sku-0789": 105,
5540:         "sku-0790": 163,
5541:         "sku-0791": 149,
5542:         "sku-0792": 202,
5543:         "sku-0793": 108,
5544:         "sku-0794": 169,
5545:         "sku-0795": 178,
5546:         "sku-0796": 118,
5547:         "sku-0797": 142,
5548:         "sku-0798": 115,
5549:         "sku-0799": 221,
5550:         "sku-0800": 51,
5551:         "sku-0801": 82,
5552:         "sku-0802": 59,
5553:         "sku-0803": 240,
5554:         "sku-0804": 124,
5555:         "sku-0805": 213,
5556:         "sku-0806": 141,
5557:         "sku-0807": 50,
5558:         "sku-0808": 182,
5559:         "sku-0809": 97,
5560:         "sku-0810": 146,
5561:         "sku-0811": 202,
5562:         "sku-0812": 232,
5563:         "sku-0813": 75,
5564:         "sku-0814": 165,
5565:         "sku-0815": 244,
5566:         "sku-0816": 101,
5567:         "sku-0817": 81,
5568:         "sku-0818": 209,
5569:         "sku-0819": 116,
5570:         "sku-0820": 197,
5571:         "sku-0821": 212,
5572:         "sku-0822": 207,
5573:         "sku-0823": 109,
5574:         "sku-0824": 233,
5575:         "sku-0825": 215,
5576:         "sku-0826": 51,
5577:         "sku-0827": 134,
5578:         "sku-0828": 175,
5579:         "sku-0829": 147,
5580:         "sku-0830": 203,
5581:         "sku-0831": 142,
5582:         "sku-0832": 66,
5583:         "sku-0833": 232,
5584:         "sku-0834": 143,
5585:         "sku-0835": 237,
5586:         "sku-0836": 248,
5587:         "sku-0837": 106,
5588:         "sku-0838": 51,
5589:         "sku-0839": 150,
5590:         "sku-0840": 108,
5591:         "sku-0841": 105,
5592:         "sku-0842": 177,
5593:         "sku-0843": 218,
5594:         "sku-0844": 55,
5595:         "sku-0845": 104,
5596:         "sku-0846": 82,
5597:         "sku-0847": 110,
5598:         "sku-0848": 57,
5599:         "sku-0849": 93,
5600:         "sku-0850": 77,
5601:         "sku-0851": 167,
5602:         "sku-0852": 167,
5603:         "sku-0853": 57,
5604:         "sku-0854": 80,
5605:         "sku-0855": 182,
5606:         "sku-0856": 162,
5607:         "sku-0857": 190,
5608:         "sku-0858": 123,
5609:         "sku-0859": 209,
5610:         "sku-0860": 149,
5611:         "sku-0861": 199,
5612:         "sku-0862": 200,
5613:         "sku-0863": 115,
5614:         "sku-0864": 186,
5615:         "sku-0865": 56,
5616:         "sku-0866": 208,
5617:         "sku-0867": 64,
5618:         "sku-0868": 147,
5619:         "sku-0869": 244,
5620:         "sku-0870": 130,
5621:         "sku-0871": 159,
5622:         "sku-0872": 226,
5623:         "sku-0873": 121,
5624:         "sku-0874": 71,
5625:         "sku-0875": 234,
5626:         "sku-0876": 54,
5627:         "sku-0877": 50,
5628:         "sku-0878": 197,
5629:         "sku-0879": 109,
5630:         "sku-0880": 162,
5631:         "sku-0881": 228,
5632:         "sku-0882": 137,
5633:         "sku-0883": 177,
5634:         "sku-0884": 155,
5635:         "sku-0885": 232,
5636:         "sku-0886": 206,
5637:         "sku-0887": 229,
5638:         "sku-0888": 238,
5639:         "sku-0889": 155,
5640:         "sku-0890": 194,
5641:         "sku-0891": 54,
5642:         "sku-0892": 125,
5643:         "sku-0893": 197,
5644:         "sku-0894": 237,
5645:         "sku-0895": 118,
5646:         "sku-0896": 148,
5647:         "sku-0897": 211,
5648:         "sku-0898": 58,
5649:         "sku-0899": 209,
5650:         "sku-0900": 91,
5651:         "sku-0901": 203,
5652:         "sku-0902": 81,
5653:         "sku-0903": 72,
5654:         "sku-0904": 200,
5655:         "sku-0905": 215,
5656:         "sku-0906": 200,
5657:         "sku-0907": 232,
5658:         "sku-0908": 117,
5659:         "sku-0909": 177,
5660:         "sku-0910": 102,
5661:         "sku-0911": 81,
5662:         "sku-0912": 205,
5663:         "sku-0913": 77,
5664:         "sku-0914": 89,
5665:         "sku-0915": 196,
5666:         "sku-0916": 50,
5667:         "sku-0917": 50,
5668:         "sku-0918": 52,
5669:         "sku-0919": 155,
5670:         "sku-0920": 119,
5671:         "sku-0921": 53,
5672:         "sku-0922": 67,
5673:         "sku-0923": 242,
5674:         "sku-0924": 60,
5675:         "sku-0925": 100,
5676:         "sku-0926": 212,
5677:         "sku-0927": 91,
5678:         "sku-0928": 227,
5679:         "sku-0929": 54,
5680:         "sku-0930": 126,
5681:         "sku-0931": 187,
5682:         "sku-0932": 240,
5683:         "sku-0933": 225,
5684:         "sku-0934": 168,
5685:         "sku-0935": 248,
5686:         "sku-0936": 223,
5687:         "sku-0937": 224,
5688:         "sku-0938": 193,
5689:         "sku-0939": 138,
5690:         "sku-0940": 196,
5691:         "sku-0941": 125,
5692:         "sku-0942": 128,
5693:         "sku-0943": 136,
5694:         "sku-0944": 206,
5695:         "sku-0945": 208,
5696:         "sku-0946": 205,
5697:         "sku-0947": 185,
5698:         "sku-0948": 241,
5699:         "sku-0949": 97,
5700:         "sku-0950": 188,
5701:         "sku-0951": 137,
5702:         "sku-0952": 218,
5703:         "sku-0953": 87,
5704:         "sku-0954": 108,
5705:         "sku-0955": 164,
5706:         "sku-0956": 56,
5707:         "sku-0957": 216,
5708:         "sku-0958": 233,
5709:         "sku-0959": 141,
5710:         "sku-0960": 112,
5711:         "sku-0961": 245,
5712:         "sku-0962": 94,
5713:         "sku-0963": 154,
5714:         "sku-0964": 52,
5715:         "sku-0965": 229,
5716:         "sku-0966": 137,
5717:         "sku-0967": 129,
5718:         "sku-0968": 215,
5719:         "sku-0969": 121,
5720:         "sku-0970": 145,
5721:         "sku-0971": 131,
5722:         "sku-0972": 140,
5723:         "sku-0973": 218,
5724:         "sku-0974": 112,
5725:         "sku-0975": 71,
5726:         "sku-0976": 102,
5727:         "sku-0977": 219,
5728:         "sku-0978": 230,
5729:         "sku-0979": 226,
5730:         "sku-0980": 240,
5731:         "sku-0981": 159,
5732:         "sku-0982": 128,
5733:         "sku-0983": 91,
5734:         "sku-0984": 162,
5735:         "sku-0985": 217,
5736:         "sku-0986": 211,
5737:         "sku-0987": 242,
5738:         "sku-0988": 189,
5739:         "sku-0989": 78,
5740:         "sku-0990": 177,
5741:         "sku-0991": 77,
5742:         "sku-0992": 221,
5743:         "sku-0993": 53,
5744:         "sku-0994": 121,
5745:         "sku-0995": 223,
5746:         "sku-0996": 153,
5747:         "sku-0997": 215,
5748:         "sku-0998": 66,
5749:         "sku-0999": 219,
5750:         "sku-1000": 209,
5751:         "sku-1001": 207,
5752:         "sku-1002": 193,
5753:         "sku-1003": 196,
5754:         "sku-1004": 229,
5755:         "sku-1005": 123,
5756:         "sku-1006": 72,
5757:         "sku-1007": 205,
5758:         "sku-1008": 249,
5759:         "sku-1009": 81,
5760:         "sku-1010": 167,
5761:         "sku-1011": 114,
5762:         "sku-1012": 169,
5763:         "sku-1013": 55,
5764:         "sku-1014": 68,
5765:         "sku-1015": 236,
5766:         "sku-1016": 134,
5767:         "sku-1017": 195,
5768:         "sku-1018": 140,
5769:         "sku-1019": 142,
5770:         "sku-1020": 107,
5771:         "sku-1021": 143,
5772:         "sku-1022": 188,
5773:         "sku-1023": 145
5774:       },
5775:       "reservations": {
5776:         "r-13": "confirmed",
5777:         "r-14": "cancelled",
5778:         "r-15": "held",
5779:         "r-19": "held",
5780:         "r-30": "held",
5781:         "r-8": "expired"
5782:       },
5783:       "results": [
5784:         {
5785:           "status": "missing"
5786:         },
5787:         {
5788:           "status": "idempotency_conflict"
5789:         },
5790:         {
5791:           "status": "missing"
5792:         },
5793:         {
5794:           "status": "missing"
5795:         },
5796:         {
5797:           "status": "missing"
5798:         },
5799:         {
5800:           "status": "missing"
5801:         },
5802:         {
5803:           "status": "missing"
5804:         },
5805:         {
5806:           "available": 77
5807:         },
5808:         {
5809:           "status": "expired"
5810:         },
5811:         {
5812:           "available": 89
5813:         },
5814:         {
5815:           "status": "missing"
5816:         },
5817:         {
5818:           "status": "missing"
5819:         },
5820:         {
5821:           "status": "missing"
5822:         },
5823:         {
5824:           "status": "held"
5825:         },
5826:         {
5827:           "status": "held"
5828:         },
5829:         {
5830:           "status": "held"
5831:         },
5832:         {
5833:           "status": "idempotency_conflict"
5834:         },
5835:         {
5836:           "status": "cancelled"
5837:         },
5838:         {
5839:           "status": "confirmed"
5840:         },
5841:         {
5842:           "status": "held"
5843:         },
5844:         {
5845:           "status": "confirmed"
5846:         },
5847:         {
5848:           "status": "missing"
5849:         },
5850:         {
5851:           "status": "cancelled"
5852:         },
5853:         {
5854:           "status": "confirmed"
5855:         },
5856:         {
5857:           "status": "cancelled"
5858:         },
5859:         {
5860:           "status": "idempotency_conflict"
5861:         },
5862:         {
5863:           "available": 92
5864:         },
5865:         {
5866:           "available": 222
5867:         },
5868:         {
5869:           "available": 125
5870:         },
5871:         {
5872:           "status": "held"
5873:         },
5874:         {
5875:           "status": "held"
5876:         },
5877:         {
5878:           "available": 122
5879:         }
5880:       ]
5881:     },
5882:     "input": {
5883:       "initial": {
5884:         "sku-0000": 219,
5885:         "sku-0001": 108,
5886:         "sku-0002": 204,
5887:         "sku-0003": 76,
5888:         "sku-0004": 248,
5889:         "sku-0005": 244,
5890:         "sku-0006": 208,
5891:         "sku-0007": 227,
5892:         "sku-0008": 155,
5893:         "sku-0009": 83,
5894:         "sku-0010": 91,
5895:         "sku-0011": 109,
5896:         "sku-0012": 78,
5897:         "sku-0013": 191,
5898:         "sku-0014": 197,
5899:         "sku-0015": 194,
5900:         "sku-0016": 123,
5901:         "sku-0017": 73,
5902:         "sku-0018": 58,
5903:         "sku-0019": 199,
5904:         "sku-0020": 165,
5905:         "sku-0021": 75,
5906:         "sku-0022": 66,
5907:         "sku-0023": 210,
5908:         "sku-0024": 98,
5909:         "sku-0025": 77,
5910:         "sku-0026": 156,
5911:         "sku-0027": 188,
5912:         "sku-0028": 86,
5913:         "sku-0029": 172,
5914:         "sku-0030": 171,
5915:         "sku-0031": 138,
5916:         "sku-0032": 223,
5917:         "sku-0033": 206,
5918:         "sku-0034": 236,
5919:         "sku-0035": 176,
5920:         "sku-0036": 207,
5921:         "sku-0037": 183,
5922:         "sku-0038": 185,
5923:         "sku-0039": 250,
5924:         "sku-0040": 226,
5925:         "sku-0041": 166,
5926:         "sku-0042": 113,
5927:         "sku-0043": 207,
5928:         "sku-0044": 238,
5929:         "sku-0045": 73,
5930:         "sku-0046": 156,
5931:         "sku-0047": 198,
5932:         "sku-0048": 198,
5933:         "sku-0049": 152,
5934:         "sku-0050": 110,
5935:         "sku-0051": 194,
5936:         "sku-0052": 190,
5937:         "sku-0053": 50,
5938:         "sku-0054": 96,
5939:         "sku-0055": 109,
5940:         "sku-0056": 205,
5941:         "sku-0057": 87,
5942:         "sku-0058": 229,
5943:         "sku-0059": 238,
5944:         "sku-0060": 69,
5945:         "sku-0061": 138,
5946:         "sku-0062": 239,
5947:         "sku-0063": 155,
5948:         "sku-0064": 234,
5949:         "sku-0065": 218,
5950:         "sku-0066": 114,
5951:         "sku-0067": 177,
5952:         "sku-0068": 66,
5953:         "sku-0069": 59,
5954:         "sku-0070": 128,
5955:         "sku-0071": 148,
5956:         "sku-0072": 158,
5957:         "sku-0073": 174,
5958:         "sku-0074": 164,
5959:         "sku-0075": 198,
5960:         "sku-0076": 178,
5961:         "sku-0077": 93,
5962:         "sku-0078": 130,
5963:         "sku-0079": 193,
5964:         "sku-0080": 107,
5965:         "sku-0081": 239,
5966:         "sku-0082": 168,
5967:         "sku-0083": 60,
5968:         "sku-0084": 69,
5969:         "sku-0085": 232,
5970:         "sku-0086": 180,
5971:         "sku-0087": 142,
5972:         "sku-0088": 219,
5973:         "sku-0089": 78,
5974:         "sku-0090": 115,
5975:         "sku-0091": 154,
5976:         "sku-0092": 150,
5977:         "sku-0093": 103,
5978:         "sku-0094": 202,
5979:         "sku-0095": 248,
5980:         "sku-0096": 108,
5981:         "sku-0097": 180,
5982:         "sku-0098": 83,
5983:         "sku-0099": 149,
5984:         "sku-0100": 172,
5985:         "sku-0101": 62,
5986:         "sku-0102": 221,
5987:         "sku-0103": 201,
5988:         "sku-0104": 72,
5989:         "sku-0105": 82,
5990:         "sku-0106": 213,
5991:         "sku-0107": 202,
5992:         "sku-0108": 201,
5993:         "sku-0109": 136,
5994:         "sku-0110": 221,
5995:         "sku-0111": 103,
5996:         "sku-0112": 205,
5997:         "sku-0113": 225,
5998:         "sku-0114": 85,
5999:         "sku-0115": 140,
6000:         "sku-0116": 77,

(Showing lines 4001-6000 of 7145. Use offset=6001 to continue.)
</content>
~~~~

</details>

<details><summary>Step 31 · read</summary>

**Input**

~~~~
{
  "filePath": "/workspace/sample_cases.json",
  "offset": 6001,
  "limit": 2000
}
~~~~

**Output**

~~~~
<path>/project/path>
<type>file</type>
<content>
6001:         "sku-0117": 128,
6002:         "sku-0118": 162,
6003:         "sku-0119": 170,
6004:         "sku-0120": 250,
6005:         "sku-0121": 161,
6006:         "sku-0122": 207,
6007:         "sku-0123": 207,
6008:         "sku-0124": 213,
6009:         "sku-0125": 54,
6010:         "sku-0126": 239,
6011:         "sku-0127": 141,
6012:         "sku-0128": 165,
6013:         "sku-0129": 125,
6014:         "sku-0130": 88,
6015:         "sku-0131": 73,
6016:         "sku-0132": 89,
6017:         "sku-0133": 145,
6018:         "sku-0134": 229,
6019:         "sku-0135": 182,
6020:         "sku-0136": 214,
6021:         "sku-0137": 141,
6022:         "sku-0138": 141,
6023:         "sku-0139": 140,
6024:         "sku-0140": 80,
6025:         "sku-0141": 160,
6026:         "sku-0142": 244,
6027:         "sku-0143": 101,
6028:         "sku-0144": 65,
6029:         "sku-0145": 126,
6030:         "sku-0146": 133,
6031:         "sku-0147": 50,
6032:         "sku-0148": 231,
6033:         "sku-0149": 243,
6034:         "sku-0150": 174,
6035:         "sku-0151": 179,
6036:         "sku-0152": 171,
6037:         "sku-0153": 242,
6038:         "sku-0154": 128,
6039:         "sku-0155": 246,
6040:         "sku-0156": 179,
6041:         "sku-0157": 68,
6042:         "sku-0158": 157,
6043:         "sku-0159": 181,
6044:         "sku-0160": 201,
6045:         "sku-0161": 179,
6046:         "sku-0162": 77,
6047:         "sku-0163": 131,
6048:         "sku-0164": 139,
6049:         "sku-0165": 183,
6050:         "sku-0166": 228,
6051:         "sku-0167": 165,
6052:         "sku-0168": 191,
6053:         "sku-0169": 223,
6054:         "sku-0170": 177,
6055:         "sku-0171": 176,
6056:         "sku-0172": 169,
6057:         "sku-0173": 171,
6058:         "sku-0174": 197,
6059:         "sku-0175": 124,
6060:         "sku-0176": 215,
6061:         "sku-0177": 130,
6062:         "sku-0178": 187,
6063:         "sku-0179": 135,
6064:         "sku-0180": 212,
6065:         "sku-0181": 110,
6066:         "sku-0182": 123,
6067:         "sku-0183": 219,
6068:         "sku-0184": 85,
6069:         "sku-0185": 205,
6070:         "sku-0186": 229,
6071:         "sku-0187": 173,
6072:         "sku-0188": 158,
6073:         "sku-0189": 158,
6074:         "sku-0190": 115,
6075:         "sku-0191": 152,
6076:         "sku-0192": 147,
6077:         "sku-0193": 122,
6078:         "sku-0194": 202,
6079:         "sku-0195": 151,
6080:         "sku-0196": 215,
6081:         "sku-0197": 129,
6082:         "sku-0198": 167,
6083:         "sku-0199": 83,
6084:         "sku-0200": 98,
6085:         "sku-0201": 132,
6086:         "sku-0202": 95,
6087:         "sku-0203": 207,
6088:         "sku-0204": 66,
6089:         "sku-0205": 229,
6090:         "sku-0206": 219,
6091:         "sku-0207": 180,
6092:         "sku-0208": 243,
6093:         "sku-0209": 249,
6094:         "sku-0210": 76,
6095:         "sku-0211": 128,
6096:         "sku-0212": 159,
6097:         "sku-0213": 62,
6098:         "sku-0214": 71,
6099:         "sku-0215": 85,
6100:         "sku-0216": 57,
6101:         "sku-0217": 211,
6102:         "sku-0218": 155,
6103:         "sku-0219": 202,
6104:         "sku-0220": 106,
6105:         "sku-0221": 82,
6106:         "sku-0222": 175,
6107:         "sku-0223": 100,
6108:         "sku-0224": 129,
6109:         "sku-0225": 99,
6110:         "sku-0226": 98,
6111:         "sku-0227": 238,
6112:         "sku-0228": 137,
6113:         "sku-0229": 209,
6114:         "sku-0230": 80,
6115:         "sku-0231": 64,
6116:         "sku-0232": 244,
6117:         "sku-0233": 190,
6118:         "sku-0234": 209,
6119:         "sku-0235": 137,
6120:         "sku-0236": 146,
6121:         "sku-0237": 201,
6122:         "sku-0238": 139,
6123:         "sku-0239": 215,
6124:         "sku-0240": 67,
6125:         "sku-0241": 73,
6126:         "sku-0242": 100,
6127:         "sku-0243": 136,
6128:         "sku-0244": 119,
6129:         "sku-0245": 217,
6130:         "sku-0246": 101,
6131:         "sku-0247": 71,
6132:         "sku-0248": 169,
6133:         "sku-0249": 168,
6134:         "sku-0250": 120,
6135:         "sku-0251": 70,
6136:         "sku-0252": 87,
6137:         "sku-0253": 94,
6138:         "sku-0254": 112,
6139:         "sku-0255": 169,
6140:         "sku-0256": 173,
6141:         "sku-0257": 135,
6142:         "sku-0258": 92,
6143:         "sku-0259": 177,
6144:         "sku-0260": 59,
6145:         "sku-0261": 194,
6146:         "sku-0262": 139,
6147:         "sku-0263": 237,
6148:         "sku-0264": 197,
6149:         "sku-0265": 149,
6150:         "sku-0266": 168,
6151:         "sku-0267": 93,
6152:         "sku-0268": 52,
6153:         "sku-0269": 177,
6154:         "sku-0270": 241,
6155:         "sku-0271": 55,
6156:         "sku-0272": 83,
6157:         "sku-0273": 74,
6158:         "sku-0274": 153,
6159:         "sku-0275": 191,
6160:         "sku-0276": 170,
6161:         "sku-0277": 162,
6162:         "sku-0278": 104,
6163:         "sku-0279": 95,
6164:         "sku-0280": 111,
6165:         "sku-0281": 215,
6166:         "sku-0282": 90,
6167:         "sku-0283": 242,
6168:         "sku-0284": 110,
6169:         "sku-0285": 74,
6170:         "sku-0286": 51,
6171:         "sku-0287": 163,
6172:         "sku-0288": 125,
6173:         "sku-0289": 117,
6174:         "sku-0290": 66,
6175:         "sku-0291": 249,
6176:         "sku-0292": 151,
6177:         "sku-0293": 137,
6178:         "sku-0294": 203,
6179:         "sku-0295": 237,
6180:         "sku-0296": 140,
6181:         "sku-0297": 204,
6182:         "sku-0298": 231,
6183:         "sku-0299": 187,
6184:         "sku-0300": 100,
6185:         "sku-0301": 195,
6186:         "sku-0302": 209,
6187:         "sku-0303": 177,
6188:         "sku-0304": 157,
6189:         "sku-0305": 52,
6190:         "sku-0306": 117,
6191:         "sku-0307": 93,
6192:         "sku-0308": 234,
6193:         "sku-0309": 115,
6194:         "sku-0310": 222,
6195:         "sku-0311": 109,
6196:         "sku-0312": 91,
6197:         "sku-0313": 227,
6198:         "sku-0314": 100,
6199:         "sku-0315": 178,
6200:         "sku-0316": 238,
6201:         "sku-0317": 186,
6202:         "sku-0318": 81,
6203:         "sku-0319": 52,
6204:         "sku-0320": 179,
6205:         "sku-0321": 164,
6206:         "sku-0322": 68,
6207:         "sku-0323": 80,
6208:         "sku-0324": 138,
6209:         "sku-0325": 165,
6210:         "sku-0326": 172,
6211:         "sku-0327": 113,
6212:         "sku-0328": 130,
6213:         "sku-0329": 245,
6214:         "sku-0330": 221,
6215:         "sku-0331": 152,
6216:         "sku-0332": 181,
6217:         "sku-0333": 227,
6218:         "sku-0334": 193,
6219:         "sku-0335": 201,
6220:         "sku-0336": 172,
6221:         "sku-0337": 215,
6222:         "sku-0338": 160,
6223:         "sku-0339": 212,
6224:         "sku-0340": 165,
6225:         "sku-0341": 76,
6226:         "sku-0342": 92,
6227:         "sku-0343": 151,
6228:         "sku-0344": 224,
6229:         "sku-0345": 139,
6230:         "sku-0346": 59,
6231:         "sku-0347": 119,
6232:         "sku-0348": 247,
6233:         "sku-0349": 68,
6234:         "sku-0350": 64,
6235:         "sku-0351": 144,
6236:         "sku-0352": 122,
6237:         "sku-0353": 148,
6238:         "sku-0354": 64,
6239:         "sku-0355": 191,
6240:         "sku-0356": 90,
6241:         "sku-0357": 193,
6242:         "sku-0358": 211,
6243:         "sku-0359": 64,
6244:         "sku-0360": 196,
6245:         "sku-0361": 138,
6246:         "sku-0362": 86,
6247:         "sku-0363": 58,
6248:         "sku-0364": 173,
6249:         "sku-0365": 113,
6250:         "sku-0366": 153,
6251:         "sku-0367": 154,
6252:         "sku-0368": 139,
6253:         "sku-0369": 161,
6254:         "sku-0370": 168,
6255:         "sku-0371": 134,
6256:         "sku-0372": 146,
6257:         "sku-0373": 226,
6258:         "sku-0374": 183,
6259:         "sku-0375": 66,
6260:         "sku-0376": 108,
6261:         "sku-0377": 98,
6262:         "sku-0378": 60,
6263:         "sku-0379": 209,
6264:         "sku-0380": 102,
6265:         "sku-0381": 231,
6266:         "sku-0382": 188,
6267:         "sku-0383": 75,
6268:         "sku-0384": 165,
6269:         "sku-0385": 184,
6270:         "sku-0386": 215,
6271:         "sku-0387": 124,
6272:         "sku-0388": 216,
6273:         "sku-0389": 246,
6274:         "sku-0390": 180,
6275:         "sku-0391": 140,
6276:         "sku-0392": 175,
6277:         "sku-0393": 187,
6278:         "sku-0394": 196,
6279:         "sku-0395": 87,
6280:         "sku-0396": 77,
6281:         "sku-0397": 230,
6282:         "sku-0398": 193,
6283:         "sku-0399": 116,
6284:         "sku-0400": 194,
6285:         "sku-0401": 231,
6286:         "sku-0402": 144,
6287:         "sku-0403": 104,
6288:         "sku-0404": 139,
6289:         "sku-0405": 140,
6290:         "sku-0406": 144,
6291:         "sku-0407": 209,
6292:         "sku-0408": 189,
6293:         "sku-0409": 82,
6294:         "sku-0410": 74,
6295:         "sku-0411": 95,
6296:         "sku-0412": 212,
6297:         "sku-0413": 145,
6298:         "sku-0414": 118,
6299:         "sku-0415": 247,
6300:         "sku-0416": 144,
6301:         "sku-0417": 156,
6302:         "sku-0418": 133,
6303:         "sku-0419": 241,
6304:         "sku-0420": 176,
6305:         "sku-0421": 53,
6306:         "sku-0422": 158,
6307:         "sku-0423": 76,
6308:         "sku-0424": 59,
6309:         "sku-0425": 174,
6310:         "sku-0426": 236,
6311:         "sku-0427": 245,
6312:         "sku-0428": 122,
6313:         "sku-0429": 208,
6314:         "sku-0430": 153,
6315:         "sku-0431": 167,
6316:         "sku-0432": 55,
6317:         "sku-0433": 210,
6318:         "sku-0434": 103,
6319:         "sku-0435": 66,
6320:         "sku-0436": 68,
6321:         "sku-0437": 107,
6322:         "sku-0438": 158,
6323:         "sku-0439": 188,
6324:         "sku-0440": 74,
6325:         "sku-0441": 197,
6326:         "sku-0442": 179,
6327:         "sku-0443": 71,
6328:         "sku-0444": 209,
6329:         "sku-0445": 105,
6330:         "sku-0446": 109,
6331:         "sku-0447": 65,
6332:         "sku-0448": 93,
6333:         "sku-0449": 121,
6334:         "sku-0450": 119,
6335:         "sku-0451": 157,
6336:         "sku-0452": 203,
6337:         "sku-0453": 176,
6338:         "sku-0454": 213,
6339:         "sku-0455": 210,
6340:         "sku-0456": 75,
6341:         "sku-0457": 55,
6342:         "sku-0458": 205,
6343:         "sku-0459": 70,
6344:         "sku-0460": 193,
6345:         "sku-0461": 112,
6346:         "sku-0462": 50,
6347:         "sku-0463": 97,
6348:         "sku-0464": 206,
6349:         "sku-0465": 169,
6350:         "sku-0466": 250,
6351:         "sku-0467": 199,
6352:         "sku-0468": 148,
6353:         "sku-0469": 146,
6354:         "sku-0470": 144,
6355:         "sku-0471": 227,
6356:         "sku-0472": 196,
6357:         "sku-0473": 66,
6358:         "sku-0474": 192,
6359:         "sku-0475": 174,
6360:         "sku-0476": 130,
6361:         "sku-0477": 54,
6362:         "sku-0478": 139,
6363:         "sku-0479": 129,
6364:         "sku-0480": 79,
6365:         "sku-0481": 189,
6366:         "sku-0482": 188,
6367:         "sku-0483": 196,
6368:         "sku-0484": 167,
6369:         "sku-0485": 164,
6370:         "sku-0486": 146,
6371:         "sku-0487": 167,
6372:         "sku-0488": 81,
6373:         "sku-0489": 154,
6374:         "sku-0490": 148,
6375:         "sku-0491": 148,
6376:         "sku-0492": 183,
6377:         "sku-0493": 196,
6378:         "sku-0494": 166,
6379:         "sku-0495": 156,
6380:         "sku-0496": 158,
6381:         "sku-0497": 102,
6382:         "sku-0498": 95,
6383:         "sku-0499": 181,
6384:         "sku-0500": 181,
6385:         "sku-0501": 133,
6386:         "sku-0502": 110,
6387:         "sku-0503": 130,
6388:         "sku-0504": 201,
6389:         "sku-0505": 168,
6390:         "sku-0506": 72,
6391:         "sku-0507": 96,
6392:         "sku-0508": 246,
6393:         "sku-0509": 227,
6394:         "sku-0510": 204,
6395:         "sku-0511": 146,
6396:         "sku-0512": 234,
6397:         "sku-0513": 149,
6398:         "sku-0514": 167,
6399:         "sku-0515": 240,
6400:         "sku-0516": 139,
6401:         "sku-0517": 105,
6402:         "sku-0518": 237,
6403:         "sku-0519": 91,
6404:         "sku-0520": 233,
6405:         "sku-0521": 200,
6406:         "sku-0522": 225,
6407:         "sku-0523": 92,
6408:         "sku-0524": 248,
6409:         "sku-0525": 54,
6410:         "sku-0526": 65,
6411:         "sku-0527": 233,
6412:         "sku-0528": 101,
6413:         "sku-0529": 203,
6414:         "sku-0530": 122,
6415:         "sku-0531": 95,
6416:         "sku-0532": 207,
6417:         "sku-0533": 77,
6418:         "sku-0534": 198,
6419:         "sku-0535": 81,
6420:         "sku-0536": 228,
6421:         "sku-0537": 108,
6422:         "sku-0538": 204,
6423:         "sku-0539": 218,
6424:         "sku-0540": 195,
6425:         "sku-0541": 127,
6426:         "sku-0542": 90,
6427:         "sku-0543": 104,
6428:         "sku-0544": 177,
6429:         "sku-0545": 231,
6430:         "sku-0546": 144,
6431:         "sku-0547": 238,
6432:         "sku-0548": 105,
6433:         "sku-0549": 166,
6434:         "sku-0550": 69,
6435:         "sku-0551": 118,
6436:         "sku-0552": 190,
6437:         "sku-0553": 188,
6438:         "sku-0554": 230,
6439:         "sku-0555": 210,
6440:         "sku-0556": 132,
6441:         "sku-0557": 81,
6442:         "sku-0558": 192,
6443:         "sku-0559": 169,
6444:         "sku-0560": 194,
6445:         "sku-0561": 74,
6446:         "sku-0562": 66,
6447:         "sku-0563": 206,
6448:         "sku-0564": 122,
6449:         "sku-0565": 222,
6450:         "sku-0566": 65,
6451:         "sku-0567": 80,
6452:         "sku-0568": 182,
6453:         "sku-0569": 153,
6454:         "sku-0570": 210,
6455:         "sku-0571": 154,
6456:         "sku-0572": 175,
6457:         "sku-0573": 83,
6458:         "sku-0574": 213,
6459:         "sku-0575": 57,
6460:         "sku-0576": 215,
6461:         "sku-0577": 132,
6462:         "sku-0578": 87,
6463:         "sku-0579": 131,
6464:         "sku-0580": 117,
6465:         "sku-0581": 248,
6466:         "sku-0582": 232,
6467:         "sku-0583": 157,
6468:         "sku-0584": 56,
6469:         "sku-0585": 130,
6470:         "sku-0586": 177,
6471:         "sku-0587": 77,
6472:         "sku-0588": 194,
6473:         "sku-0589": 160,
6474:         "sku-0590": 68,
6475:         "sku-0591": 176,
6476:         "sku-0592": 173,
6477:         "sku-0593": 200,
6478:         "sku-0594": 95,
6479:         "sku-0595": 121,
6480:         "sku-0596": 82,
6481:         "sku-0597": 219,
6482:         "sku-0598": 223,
6483:         "sku-0599": 179,
6484:         "sku-0600": 176,
6485:         "sku-0601": 69,
6486:         "sku-0602": 75,
6487:         "sku-0603": 96,
6488:         "sku-0604": 66,
6489:         "sku-0605": 62,
6490:         "sku-0606": 158,
6491:         "sku-0607": 57,
6492:         "sku-0608": 205,
6493:         "sku-0609": 190,
6494:         "sku-0610": 98,
6495:         "sku-0611": 143,
6496:         "sku-0612": 175,
6497:         "sku-0613": 119,
6498:         "sku-0614": 217,
6499:         "sku-0615": 224,
6500:         "sku-0616": 84,
6501:         "sku-0617": 94,
6502:         "sku-0618": 58,
6503:         "sku-0619": 124,
6504:         "sku-0620": 189,
6505:         "sku-0621": 180,
6506:         "sku-0622": 223,
6507:         "sku-0623": 246,
6508:         "sku-0624": 176,
6509:         "sku-0625": 66,
6510:         "sku-0626": 77,
6511:         "sku-0627": 208,
6512:         "sku-0628": 159,
6513:         "sku-0629": 211,
6514:         "sku-0630": 80,
6515:         "sku-0631": 54,
6516:         "sku-0632": 157,
6517:         "sku-0633": 98,
6518:         "sku-0634": 229,
6519:         "sku-0635": 163,
6520:         "sku-0636": 214,
6521:         "sku-0637": 229,
6522:         "sku-0638": 155,
6523:         "sku-0639": 206,
6524:         "sku-0640": 188,
6525:         "sku-0641": 232,
6526:         "sku-0642": 205,
6527:         "sku-0643": 151,
6528:         "sku-0644": 52,
6529:         "sku-0645": 151,
6530:         "sku-0646": 153,
6531:         "sku-0647": 100,
6532:         "sku-0648": 169,
6533:         "sku-0649": 139,
6534:         "sku-0650": 121,
6535:         "sku-0651": 100,
6536:         "sku-0652": 85,
6537:         "sku-0653": 67,
6538:         "sku-0654": 92,
6539:         "sku-0655": 84,
6540:         "sku-0656": 162,
6541:         "sku-0657": 131,
6542:         "sku-0658": 57,
6543:         "sku-0659": 132,
6544:         "sku-0660": 143,
6545:         "sku-0661": 55,
6546:         "sku-0662": 83,
6547:         "sku-0663": 210,
6548:         "sku-0664": 153,
6549:         "sku-0665": 138,
6550:         "sku-0666": 63,
6551:         "sku-0667": 130,
6552:         "sku-0668": 171,
6553:         "sku-0669": 122,
6554:         "sku-0670": 115,
6555:         "sku-0671": 238,
6556:         "sku-0672": 100,
6557:         "sku-0673": 249,
6558:         "sku-0674": 152,
6559:         "sku-0675": 229,
6560:         "sku-0676": 188,
6561:         "sku-0677": 191,
6562:         "sku-0678": 242,
6563:         "sku-0679": 95,
6564:         "sku-0680": 110,
6565:         "sku-0681": 87,
6566:         "sku-0682": 121,
6567:         "sku-0683": 237,
6568:         "sku-0684": 112,
6569:         "sku-0685": 116,
6570:         "sku-0686": 152,
6571:         "sku-0687": 60,
6572:         "sku-0688": 135,
6573:         "sku-0689": 171,
6574:         "sku-0690": 172,
6575:         "sku-0691": 168,
6576:         "sku-0692": 117,
6577:         "sku-0693": 240,
6578:         "sku-0694": 100,
6579:         "sku-0695": 132,
6580:         "sku-0696": 217,
6581:         "sku-0697": 80,
6582:         "sku-0698": 234,
6583:         "sku-0699": 203,
6584:         "sku-0700": 135,
6585:         "sku-0701": 209,
6586:         "sku-0702": 223,
6587:         "sku-0703": 120,
6588:         "sku-0704": 225,
6589:         "sku-0705": 211,
6590:         "sku-0706": 189,
6591:         "sku-0707": 70,
6592:         "sku-0708": 241,
6593:         "sku-0709": 126,
6594:         "sku-0710": 243,
6595:         "sku-0711": 228,
6596:         "sku-0712": 194,
6597:         "sku-0713": 122,
6598:         "sku-0714": 162,
6599:         "sku-0715": 61,
6600:         "sku-0716": 118,
6601:         "sku-0717": 122,
6602:         "sku-0718": 218,
6603:         "sku-0719": 93,
6604:         "sku-0720": 180,
6605:         "sku-0721": 136,
6606:         "sku-0722": 182,
6607:         "sku-0723": 104,
6608:         "sku-0724": 198,
6609:         "sku-0725": 118,
6610:         "sku-0726": 229,
6611:         "sku-0727": 239,
6612:         "sku-0728": 59,
6613:         "sku-0729": 198,
6614:         "sku-0730": 64,
6615:         "sku-0731": 182,
6616:         "sku-0732": 228,
6617:         "sku-0733": 101,
6618:         "sku-0734": 178,
6619:         "sku-0735": 220,
6620:         "sku-0736": 90,
6621:         "sku-0737": 200,
6622:         "sku-0738": 126,
6623:         "sku-0739": 165,
6624:         "sku-0740": 53,
6625:         "sku-0741": 175,
6626:         "sku-0742": 225,
6627:         "sku-0743": 222,
6628:         "sku-0744": 53,
6629:         "sku-0745": 63,
6630:         "sku-0746": 130,
6631:         "sku-0747": 248,
6632:         "sku-0748": 78,
6633:         "sku-0749": 89,
6634:         "sku-0750": 212,
6635:         "sku-0751": 129,
6636:         "sku-0752": 80,
6637:         "sku-0753": 77,
6638:         "sku-0754": 193,
6639:         "sku-0755": 81,
6640:         "sku-0756": 152,
6641:         "sku-0757": 206,
6642:         "sku-0758": 171,
6643:         "sku-0759": 89,
6644:         "sku-0760": 223,
6645:         "sku-0761": 194,
6646:         "sku-0762": 134,
6647:         "sku-0763": 114,
6648:         "sku-0764": 56,
6649:         "sku-0765": 84,
6650:         "sku-0766": 188,
6651:         "sku-0767": 52,
6652:         "sku-0768": 63,
6653:         "sku-0769": 240,
6654:         "sku-0770": 108,
6655:         "sku-0771": 126,
6656:         "sku-0772": 144,
6657:         "sku-0773": 212,
6658:         "sku-0774": 117,
6659:         "sku-0775": 241,
6660:         "sku-0776": 228,
6661:         "sku-0777": 175,
6662:         "sku-0778": 124,
6663:         "sku-0779": 102,
6664:         "sku-0780": 65,
6665:         "sku-0781": 174,
6666:         "sku-0782": 69,
6667:         "sku-0783": 207,
6668:         "sku-0784": 59,
6669:         "sku-0785": 123,
6670:         "sku-0786": 97,
6671:         "sku-0787": 183,
6672:         "sku-0788": 105,
6673:         "sku-0789": 105,
6674:         "sku-0790": 163,
6675:         "sku-0791": 149,
6676:         "sku-0792": 202,
6677:         "sku-0793": 108,
6678:         "sku-0794": 169,
6679:         "sku-0795": 178,
6680:         "sku-0796": 118,
6681:         "sku-0797": 142,
6682:         "sku-0798": 115,
6683:         "sku-0799": 221,
6684:         "sku-0800": 51,
6685:         "sku-0801": 82,
6686:         "sku-0802": 59,
6687:         "sku-0803": 240,
6688:         "sku-0804": 124,
6689:         "sku-0805": 213,
6690:         "sku-0806": 141,
6691:         "sku-0807": 50,
6692:         "sku-0808": 182,
6693:         "sku-0809": 97,
6694:         "sku-0810": 146,
6695:         "sku-0811": 202,
6696:         "sku-0812": 232,
6697:         "sku-0813": 75,
6698:         "sku-0814": 165,
6699:         "sku-0815": 244,
6700:         "sku-0816": 101,
6701:         "sku-0817": 81,
6702:         "sku-0818": 209,
6703:         "sku-0819": 116,
6704:         "sku-0820": 197,
6705:         "sku-0821": 212,
6706:         "sku-0822": 207,
6707:         "sku-0823": 109,
6708:         "sku-0824": 239,
6709:         "sku-0825": 215,
6710:         "sku-0826": 51,
6711:         "sku-0827": 134,
6712:         "sku-0828": 175,
6713:         "sku-0829": 147,
6714:         "sku-0830": 203,
6715:         "sku-0831": 142,
6716:         "sku-0832": 66,
6717:         "sku-0833": 232,
6718:         "sku-0834": 143,
6719:         "sku-0835": 237,
6720:         "sku-0836": 248,
6721:         "sku-0837": 106,
6722:         "sku-0838": 51,
6723:         "sku-0839": 150,
6724:         "sku-0840": 108,
6725:         "sku-0841": 105,
6726:         "sku-0842": 177,
6727:         "sku-0843": 218,
6728:         "sku-0844": 55,
6729:         "sku-0845": 104,
6730:         "sku-0846": 82,
6731:         "sku-0847": 110,
6732:         "sku-0848": 57,
6733:         "sku-0849": 93,
6734:         "sku-0850": 77,
6735:         "sku-0851": 167,
6736:         "sku-0852": 167,
6737:         "sku-0853": 57,
6738:         "sku-0854": 80,
6739:         "sku-0855": 182,
6740:         "sku-0856": 162,
6741:         "sku-0857": 196,
6742:         "sku-0858": 123,
6743:         "sku-0859": 209,
6744:         "sku-0860": 149,
6745:         "sku-0861": 199,
6746:         "sku-0862": 200,
6747:         "sku-0863": 115,
6748:         "sku-0864": 186,
6749:         "sku-0865": 56,
6750:         "sku-0866": 208,
6751:         "sku-0867": 64,
6752:         "sku-0868": 147,
6753:         "sku-0869": 244,
6754:         "sku-0870": 130,
6755:         "sku-0871": 159,
6756:         "sku-0872": 226,
6757:         "sku-0873": 121,
6758:         "sku-0874": 71,
6759:         "sku-0875": 234,
6760:         "sku-0876": 54,
6761:         "sku-0877": 50,
6762:         "sku-0878": 197,
6763:         "sku-0879": 109,
6764:         "sku-0880": 162,
6765:         "sku-0881": 228,
6766:         "sku-0882": 137,
6767:         "sku-0883": 177,
6768:         "sku-0884": 155,
6769:         "sku-0885": 232,
6770:         "sku-0886": 206,
6771:         "sku-0887": 229,
6772:         "sku-0888": 238,
6773:         "sku-0889": 155,
6774:         "sku-0890": 194,
6775:         "sku-0891": 54,
6776:         "sku-0892": 125,
6777:         "sku-0893": 197,
6778:         "sku-0894": 237,
6779:         "sku-0895": 118,
6780:         "sku-0896": 148,
6781:         "sku-0897": 211,
6782:         "sku-0898": 58,
6783:         "sku-0899": 209,
6784:         "sku-0900": 91,
6785:         "sku-0901": 203,
6786:         "sku-0902": 81,
6787:         "sku-0903": 72,
6788:         "sku-0904": 200,
6789:         "sku-0905": 215,
6790:         "sku-0906": 200,
6791:         "sku-0907": 232,
6792:         "sku-0908": 117,
6793:         "sku-0909": 177,
6794:         "sku-0910": 102,
6795:         "sku-0911": 81,
6796:         "sku-0912": 205,
6797:         "sku-0913": 77,
6798:         "sku-0914": 89,
6799:         "sku-0915": 196,
6800:         "sku-0916": 50,
6801:         "sku-0917": 50,
6802:         "sku-0918": 52,
6803:         "sku-0919": 155,
6804:         "sku-0920": 119,
6805:         "sku-0921": 53,
6806:         "sku-0922": 67,
6807:         "sku-0923": 242,
6808:         "sku-0924": 60,
6809:         "sku-0925": 100,
6810:         "sku-0926": 212,
6811:         "sku-0927": 91,
6812:         "sku-0928": 227,
6813:         "sku-0929": 54,
6814:         "sku-0930": 126,
6815:         "sku-0931": 187,
6816:         "sku-0932": 240,
6817:         "sku-0933": 225,
6818:         "sku-0934": 168,
6819:         "sku-0935": 248,
6820:         "sku-0936": 223,
6821:         "sku-0937": 224,
6822:         "sku-0938": 193,
6823:         "sku-0939": 138,
6824:         "sku-0940": 196,
6825:         "sku-0941": 125,
6826:         "sku-0942": 128,
6827:         "sku-0943": 136,
6828:         "sku-0944": 206,
6829:         "sku-0945": 218,
6830:         "sku-0946": 205,
6831:         "sku-0947": 185,
6832:         "sku-0948": 241,
6833:         "sku-0949": 97,
6834:         "sku-0950": 188,
6835:         "sku-0951": 137,
6836:         "sku-0952": 218,
6837:         "sku-0953": 87,
6838:         "sku-0954": 108,
6839:         "sku-0955": 164,
6840:         "sku-0956": 56,
6841:         "sku-0957": 216,
6842:         "sku-0958": 233,
6843:         "sku-0959": 141,
6844:         "sku-0960": 112,
6845:         "sku-0961": 245,
6846:         "sku-0962": 94,
6847:         "sku-0963": 154,
6848:         "sku-0964": 52,
6849:         "sku-0965": 229,
6850:         "sku-0966": 137,
6851:         "sku-0967": 129,
6852:         "sku-0968": 215,
6853:         "sku-0969": 121,
6854:         "sku-0970": 145,
6855:         "sku-0971": 131,
6856:         "sku-0972": 140,
6857:         "sku-0973": 218,
6858:         "sku-0974": 122,
6859:         "sku-0975": 71,
6860:         "sku-0976": 102,
6861:         "sku-0977": 219,
6862:         "sku-0978": 230,
6863:         "sku-0979": 226,
6864:         "sku-0980": 240,
6865:         "sku-0981": 159,
6866:         "sku-0982": 128,
6867:         "sku-0983": 91,
6868:         "sku-0984": 162,
6869:         "sku-0985": 217,
6870:         "sku-0986": 211,
6871:         "sku-0987": 242,
6872:         "sku-0988": 189,
6873:         "sku-0989": 78,
6874:         "sku-0990": 177,
6875:         "sku-0991": 77,
6876:         "sku-0992": 221,
6877:         "sku-0993": 53,
6878:         "sku-0994": 121,
6879:         "sku-0995": 223,
6880:         "sku-0996": 153,
6881:         "sku-0997": 215,
6882:         "sku-0998": 66,
6883:         "sku-0999": 219,
6884:         "sku-1000": 209,
6885:         "sku-1001": 207,
6886:         "sku-1002": 193,
6887:         "sku-1003": 196,
6888:         "sku-1004": 229,
6889:         "sku-1005": 123,
6890:         "sku-1006": 72,
6891:         "sku-1007": 205,
6892:         "sku-1008": 249,
6893:         "sku-1009": 81,
6894:         "sku-1010": 167,
6895:         "sku-1011": 114,
6896:         "sku-1012": 169,
6897:         "sku-1013": 55,
6898:         "sku-1014": 68,
6899:         "sku-1015": 236,
6900:         "sku-1016": 134,
6901:         "sku-1017": 195,
6902:         "sku-1018": 140,
6903:         "sku-1019": 142,
6904:         "sku-1020": 107,
6905:         "sku-1021": 143,
6906:         "sku-1022": 188,
6907:         "sku-1023": 145
6908:       },
6909:       "operations": [
6910:         {
6911:           "now": 64,
6912:           "op": "confirm",
6913:           "request_id": "request-0",
6914:           "reservation_id": "missing-0"
6915:         },
6916:         {
6917:           "now": 64,
6918:           "op": "confirm",
6919:           "request_id": "request-0",
6920:           "reservation_id": "missing-0-conflict"
6921:         },
6922:         {
6923:           "now": 64,
6924:           "op": "confirm",
6925:           "request_id": "request-0",
6926:           "reservation_id": "missing-0"
6927:         },
6928:         {
6929:           "now": 64,
6930:           "op": "confirm",
6931:           "request_id": "request-0",
6932:           "reservation_id": "missing-0"
6933:         },
6934:         {
6935:           "now": 64,
6936:           "op": "confirm",
6937:           "request_id": "request-0",
6938:           "reservation_id": "missing-0"
6939:         },
6940:         {
6941:           "now": 64,
6942:           "op": "cancel",
6943:           "request_id": "request-5",
6944:           "reservation_id": "missing-5"
6945:         },
6946:         {
6947:           "now": 64,
6948:           "op": "confirm",
6949:           "request_id": "request-6",
6950:           "reservation_id": "missing-6"
6951:         },
6952:         {
6953:           "now": 64,
6954:           "op": "available",
6955:           "sku": "sku-0025"
6956:         },
6957:         {
6958:           "items": {
6959:             "sku-0954": 11
6960:           },
6961:           "now": 64,
6962:           "op": "reserve",
6963:           "request_id": "request-8",
6964:           "reservation_id": "r-8",
6965:           "ttl": 0
6966:         },
6967:         {
6968:           "now": 64,
6969:           "op": "available",
6970:           "sku": "sku-0914"
6971:         },
6972:         {
6973:           "now": 64,
6974:           "op": "confirm",
6975:           "request_id": "request-6",
6976:           "reservation_id": "missing-6"
6977:         },
6978:         {
6979:           "now": 64,
6980:           "op": "cancel",
6981:           "request_id": "request-11",
6982:           "reservation_id": "missing-11"
6983:         },
6984:         {
6985:           "now": 64,
6986:           "op": "cancel",
6987:           "request_id": "request-11",
6988:           "reservation_id": "missing-11"
6989:         },
6990:         {
6991:           "items": {
6992:             "sku-0240": 11,
6993:             "sku-0440": 6,
6994:             "sku-0525": 6,
6995:             "sku-0945": 10
6996:           },
6997:           "now": 64,
6998:           "op": "reserve",
6999:           "request_id": "request-13",
7000:           "reservation_id": "r-13",
7001:           "ttl": 100000
7002:         },
7003:         {
7004:           "items": {
7005:             "sku-0364": 1
7006:           },
7007:           "now": 64,
7008:           "op": "reserve",
7009:           "request_id": "request-14",
7010:           "reservation_id": "r-14",
7011:           "ttl": 1
7012:         },
7013:         {
7014:           "items": {
7015:             "sku-0266": 7,
7016:             "sku-0824": 6
7017:           },
7018:           "now": 64,
7019:           "op": "reserve",
7020:           "request_id": "request-15",
7021:           "reservation_id": "r-15",
7022:           "ttl": 64
7023:         },
7024:         {
7025:           "now": 64,
7026:           "op": "cancel",
7027:           "request_id": "request-11",
7028:           "reservation_id": "missing-11-conflict"
7029:         },
7030:         {
7031:           "now": 64,
7032:           "op": "cancel",
7033:           "request_id": "request-17",
7034:           "reservation_id": "r-14"
7035:         },
7036:         {
7037:           "now": 64,
7038:           "op": "confirm",
7039:           "request_id": "request-18",
7040:           "reservation_id": "r-13"
7041:         },
7042:         {
7043:           "items": {
7044:             "sku-0023": 6,
7045:             "sku-0297": 1,
7046:             "sku-0329": 10,
7047:             "sku-0403": 11,
7048:             "sku-0425": 11,
7049:             "sku-0649": 1
7050:           },
7051:           "now": 64,
7052:           "op": "reserve",
7053:           "request_id": "request-19",
7054:           "reservation_id": "r-19",
7055:           "ttl": 8
7056:         },
7057:         {
7058:           "now": 64,
7059:           "op": "cancel",
7060:           "request_id": "request-20",
7061:           "reservation_id": "r-13"
7062:         },
7063:         {
7064:           "now": 64,
7065:           "op": "cancel",
7066:           "request_id": "request-5",
7067:           "reservation_id": "missing-5"
7068:         },
7069:         {
7070:           "now": 64,
7071:           "op": "cancel",
7072:           "request_id": "request-22",
7073:           "reservation_id": "r-14"
7074:         },
7075:         {
7076:           "now": 64,
7077:           "op": "confirm",
7078:           "request_id": "request-18",
7079:           "reservation_id": "r-13"
7080:         },
7081:         {
7082:           "now": 64,
7083:           "op": "cancel",
7084:           "request_id": "request-24",
7085:           "reservation_id": "r-14"
7086:         },
7087:         {
7088:           "now": 64,
7089:           "op": "confirm",
7090:           "request_id": "request-18",
7091:           "reservation_id": "r-13-conflict"
7092:         },
7093:         {
7094:           "now": 64,
7095:           "op": "available",
7096:           "sku": "sku-0342"
7097:         },
7098:         {
7099:           "now": 64,
7100:           "op": "available",
7101:           "sku": "sku-0565"
7102:         },
7103:         {
7104:           "now": 64,
7105:           "op": "available",
7106:           "sku": "sku-0941"
7107:         },
7108:         {
7109:           "items": {
7110:             "sku-0240": 11,
7111:             "sku-0440": 6,
7112:             "sku-0525": 6,
7113:             "sku-0945": 10
7114:           },
7115:           "now": 64,
7116:           "op": "reserve",
7117:           "request_id": "request-13",
7118:           "reservation_id": "r-13",
7119:           "ttl": 100000
7120:         },
7121:         {
7122:           "items": {
7123:             "sku-0342": 2,
7124:             "sku-0391": 10,
7125:             "sku-0407": 8,
7126:             "sku-0429": 6,
7127:             "sku-0788": 4,
7128:             "sku-0857": 6,
7129:             "sku-0974": 10
7130:           },
7131:           "now": 64,
7132:           "op": "reserve",
7133:           "request_id": "request-30",
7134:           "reservation_id": "r-30",
7135:           "ttl": 64
7136:         },
7137:         {
7138:           "now": 64,
7139:           "op": "available",
7140:           "sku": "sku-0713"
7141:         }
7142:       ]
7143:     }
7144:   }
7145: ]

(End of file - total 7145 lines)
</content>
~~~~

</details>

<details><summary>Step 35 · edit</summary>

**Input**

~~~~
{
  "oldString": "import gc\nimport json\nimport sys\nfrom json.encoder import encode_basestring_ascii\n\n\nSTATUS_JSON = {\n    state: '{\"status\":\"' + state + '\"}'\n    for state in (\"held\", \"confirmed\", \"cancelled\", \"rejected\", \"missing\", \"conflict\",\n                  \"idempotency_conflict\")\n}\nLEDGER_ENCODER = json.JSONEncoder(separators=(\",\", \":\"))\n\n\ndef reply(line):\n    request = json.loads(line)\n    trace = request[\"input\"]\n    available = trace[\"initial\"]\n    states = {}\n    held_items = {}\n    requests = {}\n    results = []\n    append = results.append\n\n    for operation in trace[\"operations\"]:\n        kind = operation[\"op\"]\n        if kind == \"available\":\n            amount = available[operation[\"sku\"]]\n            append('{\"available\":' + str(amount) + '}')\n            continue\n\n        key = operation.get(\"request_id\")\n        if key is not None:\n            saved = requests.get(key)\n            if saved is not None:\n                original, response = saved\n                # Parsed command and basket dictionaries compare independent of key order.\n                append(response if original == operation else STATUS_JSON[\"idempotency_conflict\"])\n                continue\n\n        rid = operation[\"reservation_id\"]\n        if kind == \"reserve\":\n            if rid in states:\n                state = \"conflict\"\n            else:\n                basket = operation[\"items\"].items()\n                for sku, quantity in basket:\n                    if available[sku] < quantity:\n                        state = \"rejected\"\n                        break\n                else:\n                    for sku, quantity in basket:\n                        available[sku] -= quantity\n                    held_items[rid] = basket\n                    state = \"held\"\n                states[rid] = state\n        else:\n            state = states.get(rid, \"missing\")\n            if state == \"held\":\n                basket = held_items.pop(rid)\n                if kind == \"cancel\":\n                    for sku, quantity in basket:\n                        available[sku] += quantity\n                    state = \"cancelled\"\n                else:\n                    state = \"confirmed\"\n                states[rid] = state\n        response = STATUS_JSON[state]\n        if key is not None:\n            requests[key] = operation, response\n        append(response)",
  "filePath": "/workspace/solution.py",
  "newString": "import gc\nfrom heapq import heappop, heappush\nimport json\nimport sys\nfrom json.encoder import encode_basestring_ascii\n\n\nSTATUS_JSON = {\n    state: '{\"status\":\"' + state + '\"}'\n    for state in (\"held\", \"confirmed\", \"cancelled\", \"rejected\", \"expired\", \"missing\",\n                  \"conflict\", \"idempotency_conflict\")\n}\nLEDGER_ENCODER = json.JSONEncoder(separators=(\",\", \":\"))\n\n\ndef reply(line):\n    request = json.loads(line)\n    trace = request[\"input\"]\n    available = trace[\"initial\"]\n    states = {}\n    held_items = {}\n    deadlines = []\n    requests = {}\n    results = []\n    append = results.append\n\n    for operation in trace[\"operations\"]:\n        if deadlines:\n            now = operation.get(\"now\", 0)\n            while deadlines and deadlines[0][0] <= now:\n                _, expired_rid = heappop(deadlines)\n                basket = held_items.pop(expired_rid, None)\n                if basket is not None:\n                    for sku, quantity in basket:\n                        available[sku] += quantity\n                    states[expired_rid] = \"expired\"\n\n        kind = operation[\"op\"]\n        if kind == \"available\":\n            amount = available[operation[\"sku\"]]\n            append('{\"available\":' + str(amount) + '}')\n            continue\n\n        rid = operation[\"reservation_id\"]\n        key = operation.get(\"request_id\")\n        if key is not None:\n            command = (kind, rid, operation.get(\"items\"), operation.get(\"ttl\"))\n            saved = requests.get(key)\n            if saved is not None:\n                original, response = saved\n                # Parsed basket dictionaries compare independent of key order.\n                append(response if original == command else STATUS_JSON[\"idempotency_conflict\"])\n                continue\n\n        if kind == \"reserve\":\n            if rid in states:\n                state = \"conflict\"\n            else:\n                basket = operation[\"items\"].items()\n                for sku, quantity in basket:\n                    if available[sku] < quantity:\n                        state = \"rejected\"\n                        break\n                else:\n                    ttl = operation.get(\"ttl\")\n                    if ttl == 0:\n                        state = \"expired\"\n                    else:\n                        for sku, quantity in basket:\n                            available[sku] -= quantity\n                        held_items[rid] = basket\n                        if ttl is not None:\n                            heappush(deadlines, (operation.get(\"now\", 0) + ttl, rid))\n                        state = \"held\"\n                states[rid] = state\n        else:\n            state = states.get(rid, \"missing\")\n            if state == \"held\":\n                basket = held_items.pop(rid)\n                if kind == \"cancel\":\n                    for sku, quantity in basket:\n                        available[sku] += quantity\n                    state = \"cancelled\"\n                else:\n                    state = \"confirmed\"\n                states[rid] = state\n        response = STATUS_JSON[state]\n        if key is not None:\n            requests[key] = command, response\n        append(response)"
}
~~~~

**Output**

~~~~
Edit applied successfully.
~~~~

</details>

<details><summary>Step 39 · bash</summary>

**Input**

~~~~
{
  "command": "python3 test_dev.py"
}
~~~~

**Output**

~~~~
Passed 10 examples. Hidden cases and prompt limits still apply.
~~~~

</details>

<details><summary>Step 41 · bash</summary>

**Input**

~~~~
{
  "command": "python3 test_inventory.py"
}
~~~~

**Output**

~~~~
...
----------------------------------------------------------------------
Ran 3 tests in 0.135s

OK
~~~~

</details>

<details><summary>Step 45 · edit</summary>

**Input**

~~~~
{
  "filePath": "/workspace/test_inventory.py",
  "oldString": "def reference(initial, operations):\n    states = {}\n    items = {}\n\n    def stock(sku):\n        return initial[sku] - sum(\n            basket.get(sku, 0) for rid, basket in items.items()\n            if states[rid] in (\"held\", \"confirmed\")\n        )\n\n    results = []\n    for operation in operations:\n        kind = operation[\"op\"]\n        if kind == \"available\":\n            results.append({\"available\": stock(operation[\"sku\"])})\n            continue\n\n        rid = operation[\"reservation_id\"]\n        state = states.get(rid, \"missing\")\n        if kind == \"reserve\":\n            if rid in states:\n                state = \"conflict\"\n            else:\n                basket = operation[\"items\"]\n                fits = all(quantity <= stock(sku) for sku, quantity in basket.items())\n                state = \"held\" if fits else \"rejected\"\n                items[rid] = basket\n                states[rid] = state\n        elif state == \"held\":\n            state = \"confirmed\" if kind == \"confirm\" else \"cancelled\"\n            states[rid] = state\n        results.append({\"status\": state})\n    return {\"results\": results, \"available\": {k: stock(k) for k in initial},\n            \"reservations\": states}\n\n\nclass InventoryTests(unittest.TestCase):",
  "newString": "def reference(initial, operations):\n    states = {}\n    items = {}\n    deadlines = {}\n    seen = {}\n\n    def stock(sku):\n        return initial[sku] - sum(\n            basket.get(sku, 0) for rid, basket in items.items()\n            if states[rid] in (\"held\", \"confirmed\")\n        )\n\n    results = []\n    for operation in operations:\n        now = operation.get(\"now\", 0)\n        for rid, deadline in list(deadlines.items()):\n            if states.get(rid) == \"held\" and deadline <= now:\n                states[rid] = \"expired\"\n\n        kind = operation[\"op\"]\n        if kind == \"available\":\n            results.append({\"available\": stock(operation[\"sku\"])})\n            continue\n\n        rid = operation[\"reservation_id\"]\n        signature = (kind, rid, operation.get(\"items\"), operation.get(\"ttl\"))\n        key = operation.get(\"request_id\")\n        if key is not None and key in seen:\n            saved_sig, saved_result = seen[key]\n            results.append(saved_result if saved_sig == signature else\n                           {\"status\": \"idempotency_conflict\"})\n            continue\n\n        state = states.get(rid, \"missing\")\n        if kind == \"reserve\":\n            if rid in states:\n                state = \"conflict\"\n            else:\n                basket = operation[\"items\"]\n                fits = all(quantity <= stock(sku) for sku, quantity in basket.items())\n                ttl = operation.get(\"ttl\")\n                if not fits:\n                    state = \"rejected\"\n                elif ttl == 0:\n                    state = \"expired\"\n                else:\n                    state = \"held\"\n                    if ttl is not None:\n                        deadlines[rid] = now + ttl\n                items[rid] = basket\n                states[rid] = state\n        elif state == \"held\":\n            state = \"confirmed\" if kind == \"confirm\" else \"cancelled\"\n            states[rid] = state\n        result = {\"status\": state}\n        if key is not None:\n            seen[key] = (signature, result)\n        results.append(result)\n    return {\"results\": results, \"available\": {k: stock(k) for k in initial},\n            \"reservations\": states}\n\n\nclass InventoryTests(unittest.TestCase):\n    def test_expiration_boundaries_and_retries(self):\n        operations = [\n            {\"op\": \"reserve\", \"reservation_id\": \"hold\", \"items\": {\"x\": 2},\n             \"request_id\": \"k1\", \"now\": 10, \"ttl\": 5},\n            {\"op\": \"available\", \"sku\": \"x\", \"now\": 14},\n            # Exact boundary expiration happens before idempotent replay or conflict.\n            {\"op\": \"reserve\", \"reservation_id\": \"hold\", \"items\": {\"x\": 2},\n             \"request_id\": \"k1\", \"now\": 15, \"ttl\": 5},\n            {\"op\": \"reserve\", \"reservation_id\": \"hold\", \"items\": {\"x\": 2},\n             \"request_id\": \"k1\", \"now\": 15, \"ttl\": 6},\n            {\"op\": \"reserve\", \"reservation_id\": \"hold\", \"items\": {\"x\": 2},\n             \"request_id\": \"k1\", \"now\": 15},\n            {\"op\": \"cancel\", \"reservation_id\": \"hold\", \"now\": 15},\n            {\"op\": \"confirm\", \"reservation_id\": \"hold\", \"now\": 15},\n            {\"op\": \"reserve\", \"reservation_id\": \"hold\", \"items\": {\"x\": 1}, \"now\": 15},\n            # Insufficient stock takes precedence over ttl == 0.\n            {\"op\": \"reserve\", \"reservation_id\": \"too_big\", \"items\": {\"x\": 3},\n             \"now\": 15, \"ttl\": 0},\n            {\"op\": \"reserve\", \"reservation_id\": \"instant\", \"items\": {\"x\": 2},\n             \"now\": 15, \"ttl\": 0},\n            {\"op\": \"reserve\", \"reservation_id\": \" survivors\", \"items\": {\"x\": 1},\n             \"now\": 15, \"ttl\": 10},\n        ]\n        request = {\"id\": \"exp\", \"input\": {\"initial\": {\"x\": 2}, \"operations\": operations}}\n        expected = {\n            \"results\": [\n                {\"status\": \"held\"},\n                {\"available\": 0},\n                {\"status\": \"held\"},\n                {\"status\": \"idempotency_conflict\"},\n                {\"status\": \"idempotency_conflict\"},\n                {\"status\": \"expired\"},\n                {\"status\": \"expired\"},\n                {\"status\": \"conflict\"},\n                {\"status\": \"rejected\"},\n                {\"status\": \"expired\"},\n                {\"status\": \"held\"},\n            ],\n            \"available\": {\"x\": 1},\n            \"reservations\": {\n                \"hold\": \"expired\",\n                \"too_big\": \"rejected\",\n                \"instant\": \"expired\",\n                \" survivors\": \"held\",\n            },\n        }\n        self.assertTrue(exact(json.loads(reply(json.dumps(request)))[\"output\"], expected))\n        self.assertTrue(exact(reference({\"x\": 2}, operations), expected))"
}
~~~~

**Output**

~~~~
Edit applied successfully.
~~~~

</details>

<details><summary>Step 49 · read</summary>

**Input**

~~~~
{
  "offset": 140,
  "limit": 100,
  "filePath": "/workspace/test_inventory.py"
}
~~~~

**Output**

~~~~
<path>/project/path>
<type>file</type>
<content>
140:             "results": [{"status": s} for s in (
141:                 "missing", "held", "missing", "rejected", "conflict",
142:                 "idempotency_conflict", "cancelled", "idempotency_conflict",
143:                 "idempotency_conflict", "held", "cancelled", "rejected", "conflict",
144:             )] + [{"available": 2}],
145:             "available": {"a": 1, "b": 2},
146:             "reservations": {"r": "cancelled", "s": "rejected"},
147:         }
148:         self.assertTrue(exact(json.loads(reply(json.dumps(request)))["output"], expected))
149: 
150:     def test_eight_item_lifecycle(self):
151:         initial = {str(i): i + 1 for i in range(8)}
152:         operations = [
153:             {"op": "reserve", "reservation_id": "short", "items": {**initial, "7": 9}},
154:             {"op": "reserve", "reservation_id": "short", "items": initial},
155:             {"op": "reserve", "reservation_id": "first", "items": initial},
156:             {"op": "cancel", "reservation_id": "first"},
157:             {"op": "cancel", "reservation_id": "first"},
158:             {"op": "reserve", "reservation_id": "second", "items": initial},
159:             {"op": "confirm", "reservation_id": "second"},
160:             {"op": "cancel", "reservation_id": "second"},
161:         ]
162:         request = {"id": "", "input": {"initial": initial, "operations": operations}}
163:         output = json.loads(reply(json.dumps(request)))["output"]
164:         self.assertEqual([r["status"] for r in output["results"]], [
165:             "rejected", "conflict", "held", "cancelled", "cancelled",
166:             "held", "confirmed", "confirmed",
167:         ])
168:         self.assertEqual(output["available"], dict.fromkeys(initial, 0))
169:         self.assertEqual(output["reservations"], {
170:             "short": "rejected", "first": "cancelled", "second": "confirmed",
171:         })
172: 
173:     def test_mixed_trace(self):
174:         rng = random.Random(1942)
175:         limit = 2**31 - 1
176:         names = ["", '"\\\n', "雪", "😀" * 128, "empty"]
177:         initial = dict(zip(names, (limit, 50, 400, limit - 1, 0)))
178:         initial.update({"A": 200, "B": 500, "C": 1000})
179:         skus = list(initial)
180:         ids = names + [str(i) for i in range(600)]
181:         operations = []
182:         for _ in range(8192):
183:             kind = rng.choice(("reserve", "reserve", "cancel", "confirm", "available"))
184:             if kind == "available":
185:                 op = {"sku": rng.choice(skus)}
186:             else:
187:                 op = {"reservation_id": rng.choice(ids)}
188:                 if kind == "reserve":
189:                     basket = rng.sample(skus, rng.randint(1, 8))
190:                     op["items"] = {sku: rng.choice((1, 5, limit)) for sku in basket}
191:             op["op"] = kind
192:             operations.append(op)
193: 
194:         request = {"input": {"operations": operations, "initial": initial}, "id": names[1]}
195:         expected = {"id": names[1], "output": reference(initial, operations)}
196:         for ascii_only in (True, False):
197:             wire = json.dumps(request, ensure_ascii=ascii_only)
198:             self.assertTrue(exact(json.loads(reply(wire)), expected))
199: 
200: 
201: if __name__ == "__main__":
202:     unittest.main()

(End of file - total 202 lines)
</content>
~~~~

</details>

<details><summary>Step 53 · edit</summary>

**Input**

~~~~
{
  "oldString": "        operations = []\n        for _ in range(8192):\n            kind = rng.choice((\"reserve\", \"reserve\", \"cancel\", \"confirm\", \"available\"))\n            if kind == \"available\":\n                op = {\"sku\": rng.choice(skus)}\n            else:\n                op = {\"reservation_id\": rng.choice(ids)}\n                if kind == \"reserve\":\n                    basket = rng.sample(skus, rng.randint(1, 8))\n                    op[\"items\"] = {sku: rng.choice((1, 5, limit)) for sku in basket}\n            op[\"op\"] = kind\n            operations.append(op)",
  "filePath": "/workspace/test_inventory.py",
  "newString": "        operations = []\n        prior_mutations = []\n        now = 0\n        for step in range(8192):\n            now += rng.choice((0, 0, 1, 2, 10))\n            if prior_mutations and rng.random() < 0.15:\n                base = dict(rng.choice(prior_mutations))\n                if \"items\" in base:\n                    items = list(base[\"items\"].items())\n                    rng.shuffle(items)\n                    base[\"items\"] = dict(items)\n                if rng.random() < 0.5 and base[\"op\"] == \"reserve\" and base.get(\"ttl\") is None:\n                    if \"ttl\" in base:\n                        del base[\"ttl\"]\n                    else:\n                        base[\"ttl\"] = None\n                base[\"now\"] = now\n                operations.append(base)\n                continue\n\n            kind = rng.choice((\"reserve\", \"reserve\", \"cancel\", \"confirm\", \"available\"))\n            if kind == \"available\":\n                op = {\"sku\": rng.choice(skus)}\n            else:\n                op = {\"reservation_id\": rng.choice(ids)}\n                if kind == \"reserve\":\n                    basket = rng.sample(skus, rng.randint(1, 8))\n                    op[\"items\"] = {sku: rng.choice((1, 5, limit)) for sku in basket}\n                    ttl_choice = rng.choice((\"omit\", None, 0, 1, 5, 50, 1_000_000))\n                    if ttl_choice != \"omit\":\n                        op[\"ttl\"] = ttl_choice\n                if rng.random() < 0.7:\n                    op[\"request_id\"] = f\"req-{rng.randint(0, step)}\"\n            if now > 0 or rng.random() < 0.5:\n                op[\"now\"] = now\n            op[\"op\"] = kind\n            operations.append(op)\n            if \"request_id\" in op:\n                prior_mutations.append(op)"
}
~~~~

**Output**

~~~~
Edit applied successfully.
~~~~

</details>

<details><summary>Step 57 · bash</summary>

**Input**

~~~~
{
  "command": "python3 test_inventory.py && python3 test_dev.py"
}
~~~~

**Output**

~~~~
....
----------------------------------------------------------------------
Ran 4 tests in 0.171s

OK
Passed 10 examples. Hidden cases and prompt limits still apply.
~~~~

</details>

<details><summary>Step 61 · read</summary>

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
1: """Process independent inventory traces over JSON lines."""
2: 
3: import gc
4: from heapq import heappop, heappush
5: import json
6: import sys
7: from json.encoder import encode_basestring_ascii
8: 
9: 
10: STATUS_JSON = {
11:     state: '{"status":"' + state + '"}'
12:     for state in ("held", "confirmed", "cancelled", "rejected", "expired", "missing",
13:                   "conflict", "idempotency_conflict")
14: }
15: LEDGER_ENCODER = json.JSONEncoder(separators=(",", ":"))
16: 
17: 
18: def reply(line):
19:     request = json.loads(line)
20:     trace = request["input"]
21:     available = trace["initial"]
22:     states = {}
23:     held_items = {}
24:     deadlines = []
25:     requests = {}
26:     results = []
27:     append = results.append
28: 
29:     for operation in trace["operations"]:
30:         if deadlines:
31:             now = operation.get("now", 0)
32:             while deadlines and deadlines[0][0] <= now:
33:                 _, expired_rid = heappop(deadlines)
34:                 basket = held_items.pop(expired_rid, None)
35:                 if basket is not None:
36:                     for sku, quantity in basket:
37:                         available[sku] += quantity
38:                     states[expired_rid] = "expired"
39: 
40:         kind = operation["op"]
41:         if kind == "available":
42:             amount = available[operation["sku"]]
43:             append('{"available":' + str(amount) + '}')
44:             continue
45: 
46:         rid = operation["reservation_id"]
47:         key = operation.get("request_id")
48:         if key is not None:
49:             command = (kind, rid, operation.get("items"), operation.get("ttl"))
50:             saved = requests.get(key)
51:             if saved is not None:
52:                 original, response = saved
53:                 # Parsed basket dictionaries compare independent of key order.
54:                 append(response if original == command else STATUS_JSON["idempotency_conflict"])
55:                 continue
56: 
57:         if kind == "reserve":
58:             if rid in states:
59:                 state = "conflict"
60:             else:
61:                 basket = operation["items"].items()
62:                 for sku, quantity in basket:
63:                     if available[sku] < quantity:
64:                         state = "rejected"
65:                         break
66:                 else:
67:                     ttl = operation.get("ttl")
68:                     if ttl == 0:
69:                         state = "expired"
70:                     else:
71:                         for sku, quantity in basket:
72:                             available[sku] -= quantity
73:                         held_items[rid] = basket
74:                         if ttl is not None:
75:                             heappush(deadlines, (operation.get("now", 0) + ttl, rid))
76:                         state = "held"
77:                 states[rid] = state
78:         else:
79:             state = states.get(rid, "missing")
80:             if state == "held":
81:                 basket = held_items.pop(rid)
82:                 if kind == "cancel":
83:                     for sku, quantity in basket:
84:                         available[sku] += quantity
85:                     state = "cancelled"
86:                 else:
87:                     state = "confirmed"
88:                 states[rid] = state
89:         response = STATUS_JSON[state]
90:         if key is not None:
91:             requests[key] = command, response
92:         append(response)
93: 
94:     # Reuse encoded status objects. All caller-supplied strings go through
95:     # the standard JSON encoder, including the envelope ID and ledger keys.
96:     return "".join((
97:         '{"id":', encode_basestring_ascii(request["id"]),
98:         ',"output":{"results":[', ",".join(results),
99:         '],"available":', LEDGER_ENCODER.encode(available),
100:         ',"reservations":', LEDGER_ENCODER.encode(states), '}}\n',
101:     ))
102: 
103: 
104: def main():
105:     # Parsed JSON and per-trace state are acyclic and released by refcounting.
106:     gc.disable()
107:     output = sys.stdout.buffer
108:     for line in sys.stdin.buffer:
109:         output.write(reply(line.decode("utf-8")).encode("ascii"))
110:         output.flush()
111: 
112: 
113: if __name__ == "__main__":
114:     main()

(End of file - total 114 lines)
</content>
~~~~

</details>

### Step 65 · Gemini 4 Argon

~~~~
`solution.py` has been updated to expire active holds via a min-heap using the injected logical clock (`deadline <= now`) before each operation and idempotency lookup, handle `ttl == 0` and `null`/omitted TTLs, include normalized TTL while excluding `now` in reserve command identity, and prevent retries from extending or recreating holds. Both `python3 test_dev.py` and `python3 test_inventory.py` pass.
~~~~

