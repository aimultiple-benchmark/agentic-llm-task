import heapq
import json
import re
import sys


STATUS_JSON = {
    status: '{"status":"' + status + '"}'
    for status in (
        "held", "rejected", "conflict", "confirmed", "cancelled", "missing",
        "idempotency_conflict", "expired",
    )
}
encode_json = json.JSONEncoder(separators=(",", ":")).encode
ASTRAL_UTF8 = re.compile(rb"[\xf0-\xf4][\x80-\xbf]{3}(?:[\xf0-\xf4][\x80-\xbf]{3})*")


def process_trace(trace):
    """Apply one request in place and return its result fragments and final state."""
    initial = trace["initial"]
    available = dict(initial)
    reservations = {}
    holds = {}
    deadlines = {}
    heap = []
    requests = {}
    results = []

    for operation in trace["operations"]:
        now = operation.get("now") or 0
        kind = operation["op"]

        while heap and heap[0][0] <= now:
            deadline, rid = heapq.heappop(heap)
            if reservations.get(rid) == "held" and deadlines.get(rid) == deadline:
                items = holds.pop(rid)
                for sku, qty in items.items():
                    available[sku] += qty
                reservations[rid] = "expired"
                del deadlines[rid]

        if kind == "available":
            results.append(f'{{"available":{available[operation["sku"]]}}}')
            continue

        reservation_id = operation["reservation_id"]
        request_id = operation.get("request_id")
        if request_id is not None:
            saved = requests.get(request_id)
            if saved is not None:
                saved_key, result = saved
                same = saved_key[0] == kind and saved_key[1] == reservation_id
                if same and kind == "reserve":
                    same = saved_key[2] == operation["items"] and saved_key[3] == operation.get("ttl")
                if not same:
                    result = STATUS_JSON["idempotency_conflict"]
                results.append(result)
                continue

        if kind == "reserve":
            if reservation_id in reservations:
                status = "conflict"
            else:
                items = operation["items"]
                sufficient = True
                for sku, qty in items.items():
                    if available[sku] < qty:
                        sufficient = False
                        break
                if sufficient:
                    ttl = operation.get("ttl")
                    if ttl == 0:
                        status = "expired"
                    else:
                        for sku, qty in items.items():
                            available[sku] -= qty
                        holds[reservation_id] = items
                        status = "held"
                        if ttl is not None:
                            deadline = now + ttl
                            deadlines[reservation_id] = deadline
                            heapq.heappush(heap, (deadline, reservation_id))
                else:
                    status = "rejected"
                reservations[reservation_id] = status
        else:
            status = reservations.get(reservation_id, "missing")
            if status == "held":
                items = holds.pop(reservation_id)
                deadlines.pop(reservation_id, None)
                if kind == "cancel":
                    for sku, qty in items.items():
                        available[sku] += qty
                    status = "cancelled"
                else:
                    status = "confirmed"
                reservations[reservation_id] = status

        result = STATUS_JSON[status]
        if request_id is not None:
            ttl = operation.get("ttl") if kind == "reserve" else None
            items = operation["items"] if kind == "reserve" else None
            requests[request_id] = ((kind, reservation_id, items, ttl), result)
        results.append(result)

    return results, available, reservations


def escape_astral_utf8(line):
    """Keep a large JSON line from expanding to four bytes per character."""
    source = memoryview(line)
    escaped = bytearray()
    offset = 0
    for match in ASTRAL_UTF8.finditer(line):
        # Raw Unicode can only occur inside strings in valid JSON.
        escaped.extend(source[offset:match.start()])
        string_literal = encode_json(match[0].decode("utf-8"))
        escaped.extend(string_literal[1:-1].encode("ascii"))
        offset = match.end()
    if offset == 0:
        return line
    escaped.extend(source[offset:])
    return escaped


def main():
    stdout = sys.stdout.buffer
    for line in sys.stdin.buffer:
        if len(line) > 64 * 1024 * 1024 and not line.isascii():
            line = escape_astral_utf8(line)
        request = json.loads(line)
        results, available, reservations = process_trace(request["input"])
        # Results contain fixed status objects or integer quantities. Encode all
        # request-supplied strings with the standard JSON encoder.
        response = (
            '{"id":' + encode_json(request["id"])
            + ',"output":{"results":[' + ','.join(results)
            + '],"available":' + encode_json(available)
            + ',"reservations":' + encode_json(reservations) + '}}\n'
        )
        stdout.write(response.encode("ascii"))
        stdout.flush()


if __name__ == "__main__":
    main()
