"""Sequential inventory reservations with a flushed JSON-lines interface."""

import json
import sys
from heapq import heappop, heappush


_STATUS_JSON = {
    state: '{"status":"' + state + '"}'
    for state in ("held", "confirmed", "cancelled", "expired", "rejected", "conflict", "missing",
                  "idempotency_conflict")
}
_ENCODE = json.JSONEncoder(ensure_ascii=True, separators=(",", ":")).encode


def run_trace(trace):
    """Return the encoded output for an independent trace.

    Only held reservations need item details. The state ledger retains every
    attempted ID, including rejected and cancelled reservations, indefinitely.
    Result fragments contain only fixed states or integers; all user strings
    go through the standard JSON encoder.
    """
    available = trace["initial"].copy()
    states = {}
    holds = {}
    deadlines = []
    requests = {}
    results = []
    append = results.append
    get_state = states.get
    get_request = requests.get
    status_json = _STATUS_JSON

    for operation in trace["operations"]:
        now = operation.get("now", 0)
        while deadlines and deadlines[0][0] <= now:
            _, due_id = heappop(deadlines)
            # Cancel and confirm already remove the basket. IDs are never reused.
            basket = holds.pop(due_id, None)
            if basket is not None:
                states[due_id] = "expired"
                for sku, quantity in basket:
                    available[sku] += quantity

        kind = operation["op"]
        if kind == "available":
            append('{"available":' + str(available[operation["sku"]]) + '}')
            continue

        reservation_id = operation["reservation_id"]
        request_id = operation.get("request_id")
        if request_id is not None:
            saved = get_request(request_id)
            if saved is not None:
                command, response = saved
                # Dictionary equality ignores basket key ordering, without
                # sorting or serializing a command fingerprint.
                if (command["op"] == kind
                        and command["reservation_id"] == reservation_id
                        and (kind != "reserve" or
                             (command.get("ttl") == operation.get("ttl")
                              and command["items"] == operation["items"]))):
                    append(response)
                else:
                    append(status_json["idempotency_conflict"])
                continue

        state = get_state(reservation_id)
        if kind == "reserve":
            if state is not None:
                state = "conflict"
            else:
                # Validate the entire basket before changing any stock. Reuse
                # the items view for deduction and release without copying it.
                items = operation["items"].items()
                for sku, quantity in items:
                    if available[sku] < quantity:
                        state = "rejected"
                        break
                else:
                    ttl = operation.get("ttl")
                    if ttl == 0:
                        state = "expired"
                    else:
                        for sku, quantity in items:
                            available[sku] -= quantity
                        holds[reservation_id] = items
                        state = "held"
                        if ttl is not None:
                            heappush(deadlines, (now + ttl, reservation_id))
                states[reservation_id] = state
        elif state == "held":
            if kind == "confirm":
                state = "confirmed"
                del holds[reservation_id]
            else:  # cancel
                state = "cancelled"
                for sku, quantity in holds.pop(reservation_id):
                    available[sku] += quantity
            states[reservation_id] = state
        elif state is None:
            state = "missing"
        response = status_json[state]
        append(response)
        if request_id is not None:
            # Cache the response itself: the reservation may later change.
            requests[request_id] = (operation, response)

    return ('{"results":[' + ','.join(results)
            + '],"available":' + _ENCODE(available)
            + ',"reservations":' + _ENCODE(states) + '}')


def main():
    read = sys.stdin.buffer.readline
    write = sys.stdout.buffer.write
    flush = sys.stdout.buffer.flush
    decode = json.loads
    while line := read():
        request = decode(line)
        output = run_trace(request["input"])
        response = '{"id":' + _ENCODE(request["id"]) + ',"output":' + output + '}\n'
        write(response.encode("ascii"))
        flush()


if __name__ == "__main__":
    main()
