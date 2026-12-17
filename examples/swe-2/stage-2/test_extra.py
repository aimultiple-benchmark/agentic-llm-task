"""Randomized differential tests + timing for solution.py (not part of grading)."""

import json
import random
import subprocess
import sys
import time


def reference(inp):
    stock = dict(inp["initial"])
    results = []
    reservations = {}
    held = {}
    for op in inp["operations"]:
        k = op["op"]
        if k == "reserve":
            rid = op["reservation_id"]
            if rid in reservations:
                results.append({"status": "conflict"})
                continue
            items = op["items"]
            if all(stock[s] >= q for s, q in items.items()):
                for s, q in items.items():
                    stock[s] -= q
                reservations[rid] = "held"
                held[rid] = items
                results.append({"status": "held"})
            else:
                reservations[rid] = "rejected"
                results.append({"status": "rejected"})
        elif k in ("confirm", "cancel"):
            rid = op["reservation_id"]
            s = reservations.get(rid)
            if s is None:
                results.append({"status": "missing"})
            elif s == "held":
                if k == "confirm":
                    reservations[rid] = "confirmed"
                    held.pop(rid)
                else:
                    for s, q in held.pop(rid).items():
                        stock[s] += q
                    reservations[rid] = "cancelled"
                results.append({"status": reservations[rid]})
            else:
                results.append({"status": s})
        else:
            results.append({"available": stock[op["sku"]]})
    return {"results": results, "available": stock, "reservations": reservations}


def gen_trace(rng, n_ops=4096, n_skus=64):
    skus = [f"sku-{i}" for i in range(rng.randrange(1, n_skus))]
    initial = {s: rng.randrange(0, 2**31 - 1) for s in skus}
    ops = []
    ids = []
    for _ in range(n_ops):
        r = rng.random()
        if r < 0.4:
            rid = f"r-{len(ids)}" if rng.random() < 0.9 or not ids else rng.choice(ids)
            ids.append(rid)
            items = {s: rng.randrange(1, 10**9)
                     for s in rng.sample(skus, rng.randrange(1, min(8, len(skus)) + 1))}
            ops.append({"op": "reserve", "reservation_id": rid, "items": items})
        elif r < 0.6:
            rid = rng.choice(ids) if ids and rng.random() < 0.9 else "nope"
            ops.append({"op": "confirm", "reservation_id": rid})
        elif r < 0.8:
            rid = rng.choice(ids) if ids and rng.random() < 0.9 else "nope"
            ops.append({"op": "cancel", "reservation_id": rid})
        else:
            ops.append({"op": "available", "sku": rng.choice(skus)})
    return {"initial": initial, "operations": ops}


def main():
    rng = random.Random(12345)
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 30
    traces = [gen_trace(rng) for _ in range(n)]
    expected = [reference(t) for t in traces]

    proc = subprocess.Popen([sys.executable, "solution.py"],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    lat = []
    for i, t in enumerate(traces):
        wire = json.dumps({"id": str(i), "input": t}).encode() + b"\n"
        t0 = time.perf_counter()
        proc.stdin.write(wire)
        proc.stdin.flush()
        line = proc.stdout.readline()
        lat.append(time.perf_counter() - t0)
        got = json.loads(line)
        assert got == {"id": str(i), "output": expected[i]}, f"trace {i} mismatch"
    proc.stdin.close()
    proc.wait()
    lat.sort()
    print(f"{n} traces OK. p50={lat[n//2]*1e3:.1f}ms p95={lat[int(n*.95)]*1e3:.1f}ms max={lat[-1]*1e3:.1f}ms")


if __name__ == "__main__":
    main()
