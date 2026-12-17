import gc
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
encode_json = json.JSONEncoder(separators=(",", ":")).encode
ASTRAL_UTF8 = re.compile(rb"[\xf0-\xf4][\x80-\xbf]{3}(?:[\xf0-\xf4][\x80-\xbf]{3})*")


def process_trace(trace):
    """Apply one request in place and return its result fragments and final state."""
    available = trace["initial"]
    reservations = {}
    # Held reservation ID -> basket items. Only "held" reservations appear here.
    holds = {}
    # Min-heap of (deadline, reservation_id) for held reservations with a finite
    # TTL. A reservation leaves "held" at most once and IDs are never reused, so
    # a popped entry whose ID is no longer in `holds` is simply stale.
    deadlines = []
    requests = {}
    results = []
    append = results.append
    held_json = STATUS_JSON["held"]
    rejected_json = STATUS_JSON["rejected"]
    conflict_json = STATUS_JSON["conflict"]
    expired_json = STATUS_JSON["expired"]
    idem_json = STATUS_JSON["idempotency_conflict"]
    cancelled_json = STATUS_JSON["cancelled"]
    confirmed_json = STATUS_JSON["confirmed"]
    status_json = STATUS_JSON

    for operation in trace["operations"]:
        if deadlines:
            now = operation.get("now", 0)
            if deadlines[0][0] <= now:
                while deadlines and deadlines[0][0] <= now:
                    reservation_id = heappop(deadlines)[1]
                    items = holds.pop(reservation_id, None)
                    if items is not None:
                        for sku in items:
                            available[sku] += items[sku]
                        reservations[reservation_id] = "expired"

        kind = operation["op"]
        if kind == "available":
            append('{"available":%d}' % available[operation["sku"]])
            continue

        reservation_id = operation["reservation_id"]
        if "request_id" in operation:
            request_id = operation["request_id"]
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
                    result = idem_json
                append(result)
                continue
        else:
            request_id = None

        if kind == "reserve":
            if reservation_id in reservations:
                result = conflict_json
            else:
                items = operation["items"]
                for sku in items:
                    if available[sku] < items[sku]:
                        reservations[reservation_id] = "rejected"
                        result = rejected_json
                        break
                else:
                    ttl = operation.get("ttl")
                    if ttl == 0:
                        reservations[reservation_id] = "expired"
                        result = expired_json
                    else:
                        for sku in items:
                            available[sku] -= items[sku]
                        holds[reservation_id] = items
                        reservations[reservation_id] = "held"
                        result = held_json
                        if ttl is not None:
                            heappush(deadlines, (operation.get("now", 0) + ttl, reservation_id))
        else:
            items = holds.pop(reservation_id, None)
            if items is not None:
                if kind == "cancel":
                    for sku in items:
                        available[sku] += items[sku]
                    reservations[reservation_id] = "cancelled"
                    result = cancelled_json
                else:
                    reservations[reservation_id] = "confirmed"
                    result = confirmed_json
            else:
                result = status_json[reservations.get(reservation_id, "missing")]
        if request_id is not None:
            requests[request_id] = operation, result
        append(result)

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
    # Parsed requests and engine state contain no reference cycles, so plain
    # refcounting reclaims everything. The cyclic collector would only add
    # multi-millisecond pauses while scanning large parsed traces.
    gc.disable()
    stdout = sys.stdout.buffer
    decode = json.JSONDecoder().raw_decode
    for line in sys.stdin.buffer:
        if len(line) > 64 * 1024 * 1024 and not line.isascii():
            line = escape_astral_utf8(line)
        if line[:1] == b"{":
            request = decode(line.decode("utf-8"))[0]
        else:
            # Tolerate leading whitespace or blank lines without a fast path.
            text = line.decode("utf-8").strip()
            if not text:
                continue
            request = json.loads(text)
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
