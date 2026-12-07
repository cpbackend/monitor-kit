# -*- coding: utf-8 -*-
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from kit import rules  # noqa: E402


def evaluate(rule, value, prev=None):
    monitor = {"name": "t", "rule": rule}
    return rules.evaluate(monitor, value, None if prev is None else json.dumps(prev))


class RuleTests(unittest.TestCase):
    def test_change_first_run_is_baseline(self):
        ev = evaluate({"kind": "change"}, "a")
        self.assertFalse(ev["alert"])
        self.assertIn("baseline", ev["reason"])

    def test_change_alerts_on_difference(self):
        ev = evaluate({"kind": "change"}, "b", "a")
        self.assertTrue(ev["alert"])

    def test_pct_change_any(self):
        ev = evaluate({"kind": "pct_change", "threshold": 1.0}, 104, 100)
        self.assertTrue(ev["alert"])
        self.assertIn("+4.00%", ev["reason"])

    def test_pct_change_below_threshold(self):
        ev = evaluate({"kind": "pct_change", "threshold": 5.0}, 104, 100)
        self.assertFalse(ev["alert"])

    def test_pct_change_direction_down(self):
        up = evaluate({"kind": "pct_change", "threshold": 1.0, "direction": "down"}, 104, 100)
        down = evaluate({"kind": "pct_change", "threshold": 1.0, "direction": "down"}, 96, 100)
        self.assertFalse(up["alert"])
        self.assertTrue(down["alert"])

    def test_pct_change_alert_on_first_run(self):
        ev = evaluate({"kind": "pct_change", "threshold": 1.0, "alert_on_first_run": True}, 100)
        self.assertTrue(ev["alert"])

    def test_threshold_operators(self):
        self.assertTrue(evaluate({"kind": "threshold", "op": "<=", "value": 5}, 5)["alert"])
        self.assertFalse(evaluate({"kind": "threshold", "op": ">", "value": 5}, 5)["alert"])

    def test_contains_appear_and_disappear(self):
        appear = evaluate({"kind": "contains", "keyword": "in stock", "occurrence": "appear"},
                          "in stock", "sold out")
        disappear = evaluate({"kind": "contains", "keyword": "in stock", "occurrence": "disappear"},
                             "sold out", "in stock")
        self.assertTrue(appear["alert"])
        self.assertTrue(disappear["alert"])

    def test_new_items(self):
        first = evaluate({"kind": "new_items", "alert_on_first_run": False}, ["a", "b"])
        second = evaluate({"kind": "new_items", "alert_on_first_run": False},
                          ["a", "b", "c"], ["a", "b"])
        self.assertFalse(first["alert"])
        self.assertTrue(second["alert"])
        self.assertIn("c", second["reason"])


if __name__ == "__main__":
    unittest.main()
