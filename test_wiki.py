"""
Tests for the verification gate.

The point of this project is a *reliability claim*: extractions are verified before
they are served. These tests assert that claim holds — most importantly, that a fact
citing a source which doesn't exist is REJECTED, not served.

Stdlib unittest, no dependencies:
    python3 -m unittest -v
"""

import unittest

import wiki


class VerificationGateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meta, cls.anchors = wiki.parse_kb(wiki.KB_PATH)

    def test_kb_parses_core_anchor_types(self):
        types = {a.get("type") for a in self.anchors.values()}
        for t in ("state", "transition", "rule", "open"):
            self.assertIn(t, types, f"KB should define at least one '{t}' anchor")

    def test_every_role_projection_is_complete_and_grounded(self):
        # date-independent: assert completeness + grounding, not the freshness-dependent verdict
        for role, spec in wiki.ROLES.items():
            output = spec["project"](self.anchors, self.meta)
            gate = wiki.verify(role, output, self.anchors, self.meta)
            self.assertEqual(gate["_missing"], [], f"{role}: required fields left empty")
            self.assertEqual(gate["_unanchored"], [], f"{role}: cited a non-existent source")
            self.assertEqual(gate["grounding"], "pass", f"{role}: grounding should pass")

    def test_grounding_rejects_a_hallucinated_fact(self):
        # THE core reliability claim: a claim with a source that isn't in the KB is REJECTED.
        output = wiki.project_curator(self.anchors, self.meta)
        output["facts"].append({"value": "tickets auto-escalate after 1 hour", "refs": ["#t99"]})
        gate = wiki.verify("curator", output, self.anchors, self.meta)
        self.assertEqual(gate["verdict"], "REJECTED")
        self.assertIn("#t99", gate["_unanchored"])

    def test_completeness_flags_a_missing_required_field(self):
        output = wiki.project_orchestrator(self.anchors, self.meta)
        output["transitions"] = []  # blank out a required field
        gate = wiki.verify("orchestrator", output, self.anchors, self.meta)
        self.assertIn("transitions", gate["_missing"])
        self.assertEqual(gate["verdict"], "REVIEW_REQUIRED")

    def test_freshness_flags_a_stale_source(self):
        # date-independent: a source verified in the year 2000 is always stale.
        stale = dict(self.meta, last_verified="2000-01-01", freshness_days="90")
        output = wiki.project_orchestrator(self.anchors, stale)
        gate = wiki.verify("orchestrator", output, self.anchors, stale)
        self.assertTrue(gate["freshness"].startswith("flag"))
        self.assertNotEqual(gate["verdict"], "TRUSTED")


if __name__ == "__main__":
    unittest.main(verbosity=2)
