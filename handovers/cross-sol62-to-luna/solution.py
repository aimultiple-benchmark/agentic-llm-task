import json
import heapq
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
    available = trace["initial"].copy()
    reservations = {}
    requests = {}
    expirations = []
    results = []

    for operation in trace["operations"]:
        now = operation.get("now", 0)
        while expirations and expirations[0][0] <= now:
            _, reservation_id = heapq.heappop(expirations)
            reservation = reservations.get(reservation_id)
            if reservation is None or reservation[0] != "held":
                continue
            items = reservation[1]
            for sku, quantity in items.items():
                available[sku] += quantity
            reservation[0] = "expired"

        kind = operation["op"]
        if kind == "available":
            quantity = available[operation["sku"]]
            results.append(f'{{"available":{quantity}}}')
            continue

        reservation_id = operation["reservation_id"]
        request_id = operation.get("request_id")
        if request_id is not None:
            saved = requests.get(request_id)
            if saved is not None:
                first_command, result = saved
                command = _command_identity(operation)
                if command != first_command:
                    result = STATUS_JSON["idempotency_conflict"]
                results.append(result)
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
                        status = "expired"
                    else:
                        for sku, quantity in items.items():
                            available[sku] -= quantity
                        status = "held"
                        if ttl is not None:
                            heapq.heappush(expirations, (now + ttl, reservation_id))
                reservations[reservation_id] = [status, items]
        else:
            reservation = reservations.get(reservation_id)
            status = "missing" if reservation is None else reservation[0]
            if status == "held":
                if kind == "cancel":
                    for sku, quantity in reservation[1].items():
                        available[sku] += quantity
                    status = "cancelled"
                else:
                    status = "confirmed"
                reservation[0] = status
        result = STATUS_JSON[status]
        if request_id is not None:
            requests[request_id] = _command_identity(operation), result
        results.append(result)

    return results, available, {key: value[0] for key, value in reservations.items()}


def _command_identity(operation):
    """Return a hashable mutation identity, independent of item key ordering."""
    kind = operation["op"]
    reservation_id = operation["reservation_id"]
    if kind == "reserve":
        items = tuple(sorted(operation["items"].items()))
        return kind, reservation_id, items, operation.get("ttl")
    return kind, reservation_id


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
