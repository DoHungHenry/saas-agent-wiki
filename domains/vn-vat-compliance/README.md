# Domain: VAT Return Compliance (illustrative)

A fully invented, generic VAT-filing domain used to demonstrate the shared engine.
**Demonstration only — not tax advice.** Every rate, threshold, and date is made up and
labelled *(illustrative)*. No real jurisdiction, law, company, or client.

## What it covers

The lifecycle of a VAT return across actors (Bookkeeper, Reviewing Accountant, Tax Portal)
and states (DRAFT → DATA_COLLECTED → COMPUTED → REVIEWED → APPROVED → SUBMITTED →
ACKNOWLEDGED, plus REJECTED / AMENDED), including the rules that keep it safe: every figure
must cite a source document, only a human may approve and submit, and no silent edits to a
filed return.

- Canonical source of truth: [`knowledge-base.md`](knowledge-base.md)
- Captured output: [`examples/sample-run.md`](examples/sample-run.md)

## Run (from the repo root)

```bash
python3 -m core.wiki --domain vn-vat-compliance --role orchestrator --task "Where must a human stay in the loop?"
python3 -m core.wiki --domain vn-vat-compliance --role curator      --task "What's fresh, what's lapsed?"
python3 -m core.wiki --domain vn-vat-compliance --self-check
python3 -m core.wiki --domain vn-vat-compliance --demo-hallucination
```

### Checking a real filing (input data)

`--check` verifies a candidate filing supplied from outside the KB — the closest thing to
a real scenario test. Input is a small JSON: a period plus figures, each citing the anchor
ids it relies on and its source document.

```bash
python3 -m core.wiki --domain vn-vat-compliance --check domains/vn-vat-compliance/examples/filings/trusted.json
python3 -m core.wiki --domain vn-vat-compliance --check domains/vn-vat-compliance/examples/filings/lapsed-rate.json
python3 -m core.wiki --domain vn-vat-compliance --check domains/vn-vat-compliance/examples/filings/hallucinated-source.json
python3 -m core.wiki --domain vn-vat-compliance --check domains/vn-vat-compliance/examples/filings/missing-source.json
```

| Sample filing | What it tests | Verdict |
|---|---|---|
| `trusted.json` | all figures cite valid, in-date rules with sources | `TRUSTED` |
| `lapsed-rate.json` | a figure cites the lapsed rate `#r3` | `REVIEW_REQUIRED` (freshness) |
| `hallucinated-source.json` | a figure cites `#r99`, which doesn't exist | `REJECTED` (grounding) |
| `missing-source.json` | a figure has no source document | `REVIEW_REQUIRED` (sources) |

Filing shape:
```json
{"period": "2026-Q2",
 "figures": [{"line": "output_vat", "amount": 120000, "refs": ["#r1"], "source": "output-invoice-8842"}]}
```

## Reliability lesson this domain proves

**Freshness + human-in-the-loop.** Two things support-ticket couldn't show:

1. **Per-anchor freshness.** The KB contains a rule (`#r3`) whose rate has *lapsed*. When the
   Curator and Evaluator surface the rules, the gate refuses to certify their output `TRUSTED`
   — it flags the lapsed anchor by id (`freshness: flag expired=['#r3']`) and returns
   `REVIEW_REQUIRED`. The Orchestrator, which relies only on transitions, stays `TRUSTED`.
   The gate catches *one* stale fact, not just a whole-document staleness date.
2. **HITL on a legal action.** APPROVE and SUBMIT (`#t4`, `#t5`) are `hitl:true`: an agent
   drafts and computes, but only a human files. The agent never calls the (mocked) tax portal.
