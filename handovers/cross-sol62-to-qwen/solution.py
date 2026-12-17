import json
import re
import sys
from heapq import heappop, heappush


STATUS_JSON = {
    status: '{"status":"' + status + '"}'
    for status in (
        "held", "rejected", "conflict", "confirmed", "cancelled", "missing",
        "expired", "idempotency_conflict",
    )
}
encode_json = json.JSONEncoder(separators=(",", ":")).encode
ASTRAL_UTF8 = re.compile(rb"[\xf0-\xf4][\x80-\xbf]{3}(?:[\xf0-\xf4][\x80-\xbf]{3})*")


def process_trace(trace):
    """Apply one request in place and return its result fragments and final state."""
    available = trace["initial"]
    reservations = {}
    holds = {}
    requests = {}
    results = []
    # Min-heap of (deadline, reservation_id) for held reservations with a
    # finite TTL. Ended holds leave stale entries that are skipped on pop.
    deadlines = []
    append_result = results.append

    for operation in trace["operations"]:
        kind = operation["op"]

        if deadlines:
            now = operation.get("now") or 0
            while deadlines and deadlines[0][0] <= now:
                _, expiring = heappop(deadlines)
                items = holds.pop(expiring, None)
                if items is not None:
                    for sku, quantity in items.items():
                        available[sku] += quantity
                    reservations[expiring] = "expired"

        if kind == "available":
            quantity = available[operation["sku"]]
            append_result(f'{{"available":{quantity}}}')
            continue

        reservation_id = operation["reservation_id"]
        request_id = operation.get("request_id")
        if request_id is not None:
            saved = requests.get(request_id)
            if saved is not None:
                first_command, result = saved
                if (
                    first_command["op"] != kind
                    or first_command["reservation_id"] != reservation_id
                    or (
                        kind == "reserve"
                        and (
                            first_command["items"] != operation["items"]
                            or first_command.get("ttl") != operation.get("ttl")
                        )
                    )
                ):
                    result = STATUS_JSON["idempotency_conflict"]
                append_result(result)
                continue

        if kind == "reserve":
            if reservation_id in reservations:
                status = "conflict"
            else:
                items = operation["items"]
                for sku, quantity in items.items():
                    if available[sku] < quantity:
                        status = "rejected"
                        break
                else:
                    ttl = operation.get("ttl")
                    if ttl == 0:
                        # Deadline is already reached: record expiry without
                        # consuming and releasing the stock.
                        status = "expired"
                    else:
                        for sku, quantity in items.items():
                            available[sku] -= quantity
                        holds[reservation_id] = items
                        if ttl is not None:
                            now = operation.get("now") or 0
                            heappush(deadlines, (now + ttl, reservation_id))
                        status = "held"
                reservations[reservation_id] = status
        else:
            status = reservations.get(reservation_id, "missing")
            if status == "held":
                items = holds.pop(reservation_id)
                if kind == "cancel":
                    for sku, quantity in items.items():
                        available[sku] += quantity
                    status = "cancelled"
                else:
                    status = "confirmed"
                reservations[reservation_id] = status
        result = STATUS_JSON[status]
        if request_id is not None:
            requests[request_id] = operation, result
        append_result(result)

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
