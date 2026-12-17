import fcntl
import gc
import io
import json
import json.encoder
import os
from heapq import heappop, heappush


class _AvailCache(dict):
    def __missing__(self, v: int) -> str:
        s = f'{{"available":{v}}}'
        if len(self) < 65536:
            self[v] = s
        return s


_AVAIL_CACHE = _AvailCache({i: f'{{"available":{i}}}' for i in range(4096)})
_SCAN_ONCE = json._default_decoder.scan_once
_LOADS = json.loads
_ENCODE_STR = json.encoder.encode_basestring
_C_ENCODE = json.encoder.c_make_encoder(
    None, None, _ENCODE_STR, None, ":", ",", False, False, False
)
_STATE_TO_RES = {
    None: '{"status":"missing"}',
    "confirmed": '{"status":"confirmed"}',
    "cancelled": '{"status":"cancelled"}',
    "rejected": '{"status":"rejected"}',
    "expired": '{"status":"expired"}',
}


def run_trace(
    line: bytes,
    scan_once=_SCAN_ONCE,
    loads=_LOADS,
    encode_str=_ENCODE_STR,
    c_encode=_C_ENCODE,
    dict_items=dict.items,
    dict_get=dict.get,
    STATE_TO_RES=_STATE_TO_RES,
    avail_cache=_AVAIL_CACHE,
    join=",".join,
    HELD="held",
) -> bytes:
    if line[0] == 123:
        req = scan_once(line.decode("utf-8"), 0)[0]
    else:
        req = loads(line)

    req_id = req["id"]
    inp = req["input"]
    available = inp["initial"]
    operations = inp["operations"]

    reservations = {}
    held_items = {}
    deadlines = []
    last_now = operations[-1].get("now", 0) if operations else 0
    seen_requests = {}
    results = []

    res_get = reservations.get
    results_append = results.append

    for op_obj in operations:
        now = dict_get(op_obj, "now", 0)
        # IDs cannot be reused, so a stale deadline can simply be skipped.
        while deadlines and deadlines[0][0] <= now:
            _, expired_id = heappop(deadlines)
            if reservations[expired_id] is HELD:
                reservations[expired_id] = "expired"
                for sku, qty in held_items[expired_id]:
                    available[sku] += qty

        op = op_obj["op"]
        if op == "available":
            results_append(avail_cache[available[op_obj["sku"]]])
            continue

        res_id = op_obj["reservation_id"]
        req_key = dict_get(op_obj, "request_id")
        if req_key is not None and req_key in seen_requests:
            saved_op, saved_res = seen_requests[req_key]
            # Compare command fields only. Missing and null TTL are equivalent.
            if (
                op == saved_op["op"]
                and res_id == saved_op["reservation_id"]
                and dict_get(op_obj, "ttl") == dict_get(saved_op, "ttl")
                and dict_get(op_obj, "items") == dict_get(saved_op, "items")
            ):
                results_append(saved_res)
            else:
                results_append('{"status":"idempotency_conflict"}')
            continue

        if op == "reserve":
            if res_id in reservations:
                res = '{"status":"conflict"}'
            else:
                view = dict_items(op_obj["items"])
                for sku, qty in view:
                    if available[sku] < qty:
                        reservations[res_id] = "rejected"
                        res = '{"status":"rejected"}'
                        break
                else:
                    ttl = dict_get(op_obj, "ttl")
                    if ttl == 0:
                        reservations[res_id] = "expired"
                        res = '{"status":"expired"}'
                    else:
                        for sku, qty in view:
                            available[sku] -= qty
                        reservations[res_id] = HELD
                        held_items[res_id] = view
                        res = '{"status":"held"}'
                        # Deadlines beyond this trace cannot affect any operation.
                        if ttl is not None and (deadline := now + ttl) <= last_now:
                            heappush(deadlines, (deadline, res_id))
        elif op == "confirm":
            state = res_get(res_id)
            if state is HELD:
                reservations[res_id] = "confirmed"
                res = '{"status":"confirmed"}'
            else:
                res = STATE_TO_RES[state]
        else:  # cancel
            state = res_get(res_id)
            if state is HELD:
                reservations[res_id] = "cancelled"
                for sku, qty in held_items[res_id]:
                    available[sku] = available[sku] + qty
                res = '{"status":"cancelled"}'
            else:
                res = STATE_TO_RES[state]

        if req_key is not None:
            seen_requests[req_key] = (op_obj, res)
        results_append(res)

    return f'{{"id":{encode_str(req_id)},"output":{{"available":{c_encode(available, 0)[0]},"reservations":{c_encode(reservations, 0)[0]},"results":[{join(results)}]}}}}\n'.encode(
        "utf-8"
    )


def _warmup() -> list:
    w_init = {f"s{i}": 1000 for i in range(256)}
    w_ops = [
        {
            "op": "reserve",
            "reservation_id": f"r{i}",
            "request_id": f"k{i}",
            "items": {f"s{j}": 1 for j in range(i % 8 + 1)},
        }
        for i in range(2048)
    ]
    for i in range(8):
        w_ops.extend(
            (
                {
                    "op": "reserve",
                    "reservation_id": f"r{i}",
                    "request_id": f"k{i}",
                    "items": {f"s{j}": 1 for j in range(i % 8 + 1)},
                },
                {
                    "op": "reserve",
                    "reservation_id": f"r{i}",
                    "request_id": f"k{i}",
                    "items": {"s0": 99},
                },
                {"op": "reserve", "reservation_id": f"r{i}", "items": {"s0": 1}},
                {
                    "op": "reserve",
                    "reservation_id": f"rej{i}",
                    "request_id": f"krej{i}",
                    "items": {"s0": 1, "s1": 99999},
                },
                {
                    "op": "confirm",
                    "reservation_id": f"r{i}",
                    "request_id": f"kc{i}",
                },
                {"op": "confirm", "reservation_id": f"r{i}"},
                {
                    "op": "cancel",
                    "reservation_id": f"r{i + 8}",
                    "request_id": f"kcan{i}",
                },
                {"op": "cancel", "reservation_id": f"r{i + 8}"},
                {"op": "available", "sku": "s0"},
                {"op": "available", "sku": "s255"},
            )
        )
    w_line = (
        json.dumps({"id": "w", "input": {"initial": w_init, "operations": w_ops}})
        + "\n"
    ).encode("utf-8")
    run_trace(w_line)

    b1 = bytearray(4 * 1024 * 1024)
    del b1
    b2 = bytearray(4 * 1024 * 1024)
    del b2
    tmp = [{i: (i, i)} for i in range(24576)]
    pin = tmp[::128]
    del tmp, w_init, w_ops, w_line
    return pin


def main() -> None:
    gc.disable()
    _pin = _warmup()

    try:
        fcntl.fcntl(0, 1031, 1048576)
        fcntl.fcntl(1, 1031, 1048576)
    except OSError:
        pass

    reader = io.BufferedReader(io.FileIO(0, "rb", closefd=False), 4 * 1024 * 1024)
    stdin_readline = reader.readline
    os_write = os.write
    proc = run_trace

    while True:
        line = stdin_readline()
        if not line:
            break
        out_bytes = proc(line)
        n = os_write(1, out_bytes)
        if n < len(out_bytes):
            mv = memoryview(out_bytes)[n:]
            while mv:
                mv = mv[os_write(1, mv) :]


if __name__ == "__main__":
    main()
