import heapq
import json
import re
import sys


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
    expirations = []
    results = []

    for operation in trace["operations"]:
        if expirations:
            # Expire holds whose deadline has passed before doing anything
            # else, including idempotency-key lookups.
            now = operation.get("now", 0)
            while expirations and expirations[0][0] <= now:
                _, held_id = heapq.heappop(expirations)
                if reservations[held_id] == "held":
                    for sku, quantity in holds.pop(held_id).items():
                        available[sku] += quantity
                    reservations[held_id] = "expired"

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
                if (
                    first_command["op"] != kind
                    or first_command["reservation_id"] != reservation_id
                    or (kind == "reserve" and (
                        first_command["items"] != operation["items"]
                        or first_command.get("ttl") != operation.get("ttl")
                    ))
                ):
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
                    if ttl is None:
                        for sku, quantity in items.items():
                            available[sku] -= quantity
                        holds[reservation_id] = items
                        status = "held"
                    elif ttl:
                        for sku, quantity in items.items():
                            available[sku] -= quantity
                        holds[reservation_id] = items
                        deadline = operation.get("now", 0) + ttl
                        heapq.heappush(expirations, (deadline, reservation_id))
                        status = "held"
                    else:
                        # A zero TTL expires immediately without taking stock.
                        status = "expired"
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
