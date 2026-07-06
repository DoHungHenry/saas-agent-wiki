"""
Tests for the verification gate — the project's reliability claim, asserted.

Most important: a fact citing a source that isn't in the KB is REJECTED, not served.
Runs against every available domain, so the engine's guarantees are proven per domain.

Stdlib unittest, no dependencies. From the repo root:
    python3 -m unittest discover -s tests
"""

import unittest
from datetime import date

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

    def test_per_anchor_expiry_flags_a_cited_lapsed_rule(self):
        # A single cited rule that has lapsed (or is not yet effective) trips freshness,
        # even when the KB as a whole is fresh. Date-independent via fixed far dates.
        anchors = {
            "#r1": {"id": "#r1", "type": "rule", "text": "current"},
            "#r2": {"id": "#r2", "type": "rule", "text": "lapsed", "expires": "2000-01-01"},
            "#r3": {"id": "#r3", "type": "rule", "text": "future", "effective_from": "2999-01-01"},
        }
        fresh_meta = {"last_verified": date.today().isoformat(), "freshness_days": "90"}

        def cite(*ids):
            return [{"value": i, "refs": [i]} for i in ids]

        output = {  # fill every required curator field so completeness passes
            "facts": cite("#r1", "#r2", "#r3"),
            "source_anchors": cite("#r1"),
            "freshness": [{"value": "n/a", "refs": []}],
            "gaps_needing_owner": cite("#r1"),
        }
        gate = wiki.verify("curator", output, anchors, fresh_meta)
        self.assertEqual(gate["grounding"], "pass", "all refs are real anchors")
        self.assertEqual(gate["_missing"], [], "doc is complete")
        self.assertIn("#r2", gate["_stale_anchors"], "lapsed rule not flagged")
        self.assertIn("#r3", gate["_stale_anchors"], "not-yet-effective rule not flagged")
        self.assertEqual(gate["verdict"], "REVIEW_REQUIRED")

    def test_unexpired_anchors_stay_trusted(self):
        # An anchor whose expiry is in the far future must NOT flag freshness.
        anchors = {"#r1": {"id": "#r1", "type": "rule", "text": "ok", "expires": "2999-01-01"}}
        fresh_meta = {"last_verified": date.today().isoformat(), "freshness_days": "90"}
        output = {
            "facts": [{"value": "#r1", "refs": ["#r1"]}],
            "source_anchors": [{"value": "#r1", "refs": ["#r1"]}],
            "freshness": [{"value": "n/a", "refs": []}],
            "gaps_needing_owner": [{"value": "#r1", "refs": ["#r1"]}],
        }
        gate = wiki.verify("curator", output, anchors, fresh_meta)
        self.assertEqual(gate["_stale_anchors"], [])
        self.assertEqual(gate["verdict"], "TRUSTED")


class FilingCheckTests(unittest.TestCase):
    """The --check input mode: verify an externally-supplied filing against a KB."""

    def setUp(self):
        self.meta, self.anchors = wiki.parse_kb(wiki.kb_path("vn-vat-compliance"))

    def _check(self, figures):
        gate, _ = wiki.check_filing({"period": "T1", "figures": figures}, self.anchors, self.meta)
        return gate

    def test_clean_filing_is_trusted(self):
        gate = self._check([{"line": "a", "amount": 1, "refs": ["#r1"], "source": "inv-1"}])
        self.assertEqual(gate["verdict"], "TRUSTED")

    def test_filing_citing_lapsed_rule_is_review_required(self):
        gate = self._check([{"line": "a", "amount": 1, "refs": ["#r3"], "source": "inv-1"}])
        self.assertTrue(gate["freshness"].startswith("flag"))
        self.assertEqual(gate["verdict"], "REVIEW_REQUIRED")

    def test_filing_citing_missing_anchor_is_rejected(self):
        gate = self._check([{"line": "a", "amount": 1, "refs": ["#r99"], "source": "inv-1"}])
        self.assertIn("#r99", gate["_unanchored"])
        self.assertEqual(gate["verdict"], "REJECTED")

    def test_filing_without_source_flags_the_source_invariant(self):
        gate = self._check([{"line": "a", "amount": 1, "refs": ["#r1"]}])
        self.assertTrue(gate["sources"].startswith("flag"))
        self.assertEqual(gate["verdict"], "REVIEW_REQUIRED")


if __name__ == "__main__":
    unittest.main(verbosity=2)
