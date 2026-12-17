import json
import re
import sys
from heapq import heappop, heappush


STATUS_JSON = {
    status: '{"status":"' + status + '"}'
    for status in (
        "held", "rejected", "conflict", "confirmed", "cancelled", "missing",
        "idempotency_conflict", "expired",
    )
}
HELD_JSON = STATUS_JSON["held"]
REJECTED_JSON = STATUS_JSON["rejected"]
CONFLICT_JSON = STATUS_JSON["conflict"]
CONFIRMED_JSON = STATUS_JSON["confirmed"]
CANCELLED_JSON = STATUS_JSON["cancelled"]
MISSING_JSON = STATUS_JSON["missing"]
EXPIRED_JSON = STATUS_JSON["expired"]
IDEMPOTENCY_CONFLICT_JSON = STATUS_JSON["idempotency_conflict"]
encode_json = json.JSONEncoder(separators=(",", ":")).encode
ASTRAL_UTF8 = re.compile(rb"[\xf0-\xf4][\x80-\xbf]{3}(?:[\xf0-\xf4][\x80-\xbf]{3})*")


def process_trace(trace):
    """Apply one request in place and return its result fragments and final state."""
    available = trace["initial"]
    reservations = {}
    holds = {}
    requests = {}
    results = []
    # Deadlines of still-held reservations, earliest first. Entries of holds that
    # were confirmed, cancelled or already expired stay until they surface here.
    deadlines = []

    for operation in trace["operations"]:
        kind = operation["op"]
        # The injected clock only matters while a finite deadline is pending.
        if deadlines and deadlines[0][0] <= (now := operation.get("now", 0)):
            while True:
                reservation_id = heappop(deadlines)[1]
                items = holds.pop(reservation_id, None)
                if items is not None:
                    for sku, quantity in items.items():
                        available[sku] += quantity
                    reservations[reservation_id] = "expired"
                if not deadlines or deadlines[0][0] > now:
                    break

        if kind == "available":
            results.append(f'{{"available":{available[operation["sku"]]}}}')
            continue

        reservation_id = operation["reservation_id"]
        request_id = operation.get("request_id")
        if request_id is not None:
            saved = requests.get(request_id)
            if saved is not None:
                # Command identity ignores the clock and object-key ordering.
                if (
                    saved[0] != kind
                    or saved[1] != reservation_id
                    or (
                        kind == "reserve"
                        and (
                            saved[2] != operation["items"]
                            or saved[3] != operation.get("ttl")
                        )
                    )
                ):
                    results.append(IDEMPOTENCY_CONFLICT_JSON)
                else:
                    results.append(saved[4])
                continue

        if kind == "reserve":
            items = operation["items"]
            ttl = operation.get("ttl")
            if reservation_id in reservations:
                # A reused ID conflicts and leaves the recorded state alone.
                result = CONFLICT_JSON
            else:
                for sku, quantity in items.items():
                    if available[sku] < quantity:
                        status = "rejected"
                        result = REJECTED_JSON
                        break
                else:
                    if ttl == 0:
                        # A zero TTL expires at its own creation time, so the
                        # basket never consumes stock.
                        status = "expired"
                        result = EXPIRED_JSON
                    else:
                        for sku, quantity in items.items():
                            available[sku] -= quantity
                        holds[reservation_id] = items
                        status = "held"
                        result = HELD_JSON
                        if ttl is not None:
                            heappush(
                                deadlines,
                                (operation.get("now", 0) + ttl, reservation_id),
                            )
                reservations[reservation_id] = status
            if request_id is not None:
                requests[request_id] = (kind, reservation_id, items, ttl, result)
            results.append(result)
            continue

        status = reservations.get(reservation_id)
        if status == "held":
            items = holds.pop(reservation_id)
            if kind == "cancel":
                for sku, quantity in items.items():
                    available[sku] += quantity
                status = "cancelled"
                result = CANCELLED_JSON
            else:
                status = "confirmed"
                result = CONFIRMED_JSON
            reservations[reservation_id] = status
        elif status is None:
            result = MISSING_JSON
        else:
            result = STATUS_JSON[status]
        if request_id is not None:
            requests[request_id] = (kind, reservation_id, None, None, result)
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
    loads = json.loads
    for line in sys.stdin.buffer:
        if len(line) > 64 * 1024 * 1024 and not line.isascii():
            line = escape_astral_utf8(line)
        request = loads(line)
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
