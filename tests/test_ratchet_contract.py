import io
import json
import unittest
from contextlib import redirect_stdout

from lintel.cli.main import _emit
from lintel.core.model import Violation
from lintel.core.ratchet import compare_baseline, violation_fingerprint


class FingerprintContractTests(unittest.TestCase):
    def test_cycle_identity_fields_distinguish_cycles(self):
        first = Violation(
            "cycle",
            "first cycle",
            {"cycle": ("a", "b", "a"), "fix": "remove the cycle"},
        )
        second = Violation(
            "cycle",
            "second cycle",
            {"cycle": ("c", "d", "c"), "fix": "remove the cycle"},
        )

        self.assertNotEqual(
            violation_fingerprint(first), violation_fingerprint(second)
        )
        markers = [
            item
            for item in compare_baseline((first, second), ())
            if item.rule == "baseline_violation"
        ]
        self.assertEqual(len(markers), 2)

    def test_unparsed_source_identity_fields_distinguish_findings(self):
        first = Violation(
            "unparsed_source",
            "bad source",
            {"source": "a.py", "line": 1, "reason": "syntax error"},
        )
        second = Violation(
            "unparsed_source",
            "bad source",
            {"source": "a.py", "line": 2, "reason": "other syntax error"},
        )

        self.assertNotEqual(
            violation_fingerprint(first), violation_fingerprint(second)
        )

    def test_duplicate_baselineable_findings_are_preserved(self):
        item = Violation(
            "edge_not_allowed",
            "bad edge",
            {"location": "a.py:1", "fix": "fix the edge"},
        )
        key = violation_fingerprint(item)

        new = compare_baseline((item, item), ())
        accepted = compare_baseline(
            (item, item), [{"fingerprint": key, "rule": "edge_not_allowed"}]
        )

        markers = [entry for entry in new if entry.rule == "baseline_violation"]
        self.assertEqual(len(new), 4)
        self.assertEqual(len(markers), 2)
        self.assertEqual(
            {entry.fields["fingerprint"] for entry in markers}, {key}
        )
        self.assertEqual(accepted, ())

    def test_decision_evidence_does_not_change_fingerprint(self):
        base = Violation(
            "semantic_review",
            "dynamic access",
            {
                "location": "a.py:1",
                "source": "a.py",
                "line": 1,
                "reason": "dynamic",
                "graph_state_hash": "old",
            },
        )
        decided = Violation(
            "semantic_review",
            "semantic decision compliant: reviewed (a.py:1)",
            {
                "location": "a.py:1",
                "source": "a.py",
                "line": 1,
                "reason": "dynamic",
                "graph_state_hash": "new",
                "decision": "compliant",
                "decision_confidence": 0.99,
                "decision_model": "test",
                "evidence_hash": "evidence",
                "state_hash": "state",
            },
        )

        self.assertEqual(
            violation_fingerprint(base), violation_fingerprint(decided)
        )


class JsonContractTests(unittest.TestCase):
    def test_check_json_always_includes_both_keys(self):
        output = io.StringIO()
        with redirect_stdout(output):
            code = _emit((), "json")

        self.assertEqual(code, 0)
        self.assertEqual(
            json.loads(output.getvalue()),
            {"violations": [], "proposals": []},
        )


if __name__ == "__main__":
    unittest.main()
