import json
import unittest

from solution import process


def reserve(rid, **options):
    return {"op": "reserve", "reservation_id": rid, "items": {"a": 2, "b": 1}, **options}


class ExpirationTests(unittest.TestCase):
    def check_trace(self, operations, statuses, stock, ledger):
        req = {"id": "test", "input": {"initial": {"a": 6, "b": 3}, "operations": operations}}
        self.assertEqual(json.loads(process(req))["output"], {
            "results": [{"status": s} for s in statuses],
            "available": stock,
            "reservations": ledger,
        })

    def test_expire_before_cached_or_conflicting_retry(self):
        start = 2**53 - 6
        first = reserve("", request_id="", now=start, ttl=5)
        for ttl, expected in [(5, "held"), (6, "idempotency_conflict")]:
            self.check_trace([
                first,
                dict(first, now=start + 4, items={"b": 1, "a": 2}),
                dict(first, now=start + 5, ttl=ttl),
            ], ["held", "held", expected], {"a": 6, "b": 3}, {"": "expired"})

    def test_stale_deadlines_and_reallocation(self):
        self.check_trace([
            reserve("x", ttl=3), reserve("y", ttl=3), reserve("z", ttl=3),
            {"op": "confirm", "reservation_id": "x", "now": 2},
            {"op": "cancel", "reservation_id": "y", "now": 2},
            reserve("new", now=3, ttl=1, items={"a": 4, "b": 2}),
            {"op": "cancel", "reservation_id": "z", "now": 3},
            reserve("z", now=3, ttl=0),
        ], ["held", "held", "held", "confirmed", "cancelled", "held", "expired", "conflict"],
            {"a": 0, "b": 0}, {"x": "confirmed", "y": "cancelled", "z": "expired", "new": "held"})

    def test_zero_ttl_checks_stock_and_null_matches_omitted(self):
        self.check_trace([
            reserve("bad", ttl=0, items={"a": 1, "b": 4}),
            reserve("instant", ttl=0),
            reserve("open", request_id="k"),
            reserve("open", request_id="k", ttl=None, now=100),
        ], ["rejected", "expired", "held", "held"], {"a": 4, "b": 2},
            {"bad": "rejected", "instant": "expired", "open": "held"})


if __name__ == "__main__":
    unittest.main()
