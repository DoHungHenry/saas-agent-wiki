"""
Tests for the verification gate — the project's reliability claim, asserted.

Most important: a fact citing a source that isn't in the KB is REJECTED, not served.
Runs against every available domain, so the engine's guarantees are proven per domain.

Stdlib unittest, no dependencies. From the repo root:
    python3 -m unittest discover -s tests
"""

import unittest

from core import wiki


class VerificationGateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.domains = wiki.available_domains()
        assert cls.domains, "no domains found under domains/"

    def _load(self, domain):
        return wiki.parse_kb(wiki.kb_path(domain))

    def test_at_least_one_domain_exists(self):
        self.assertGreaterEqual(len(self.domains), 1)

    def test_kb_parses_core_anchor_types(self):
        for domain in self.domains:
            _, anchors = self._load(domain)
            types = {a.get("type") for a in anchors.values()}
            for t in ("state", "transition", "rule", "open"):
                self.assertIn(t, types, f"[{domain}] KB missing '{t}' anchors")

    def test_every_role_projection_is_complete_and_grounded(self):
        # date-independent: assert completeness + grounding, not the freshness-dependent verdict
        for domain in self.domains:
            meta, anchors = self._load(domain)
            for role, spec in wiki.ROLES.items():
                output = spec["project"](anchors, meta)
                gate = wiki.verify(role, output, anchors, meta)
                self.assertEqual(gate["_missing"], [], f"[{domain}/{role}] empty required fields")
                self.assertEqual(gate["_unanchored"], [], f"[{domain}/{role}] cited a non-existent source")
                self.assertEqual(gate["grounding"], "pass", f"[{domain}/{role}] grounding should pass")

    def test_grounding_rejects_a_hallucinated_fact(self):
        # THE core reliability claim: a claim with a source not in the KB is REJECTED.
        for domain in self.domains:
            meta, anchors = self._load(domain)
            output = wiki.project_curator(anchors, meta)
            output["facts"].append({"value": "fabricated fact", "refs": ["#t99"]})
            gate = wiki.verify("curator", output, anchors, meta)
            self.assertEqual(gate["verdict"], "REJECTED", f"[{domain}] hallucination not caught")
            self.assertIn("#t99", gate["_unanchored"])

    def test_completeness_flags_a_missing_required_field(self):
        meta, anchors = self._load(self.domains[0])
        output = wiki.project_orchestrator(anchors, meta)
        output["transitions"] = []  # blank out a required field
        gate = wiki.verify("orchestrator", output, anchors, meta)
        self.assertIn("transitions", gate["_missing"])
        self.assertEqual(gate["verdict"], "REVIEW_REQUIRED")

    def test_freshness_flags_a_stale_source(self):
        # date-independent: a source verified in the year 2000 is always stale.
        _, anchors = self._load(self.domains[0])
        stale = {"last_verified": "2000-01-01", "freshness_days": "90"}
        output = wiki.project_orchestrator(anchors, stale)
        gate = wiki.verify("orchestrator", output, anchors, stale)
        self.assertTrue(gate["freshness"].startswith("flag"))
        self.assertNotEqual(gate["verdict"], "TRUSTED")


if __name__ == "__main__":
    unittest.main(verbosity=2)
