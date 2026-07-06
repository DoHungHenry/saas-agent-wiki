# Sample Run — `--check` (filing verification)

Captured output. Reproduce from the repo root. All figures/invoices are invented — not tax advice.

`--check` verifies an externally-supplied filing against the KB: same grounding + freshness
gate as a role projection, plus the domain's "every figure must cite a source document" invariant.

## `--check lapsed-rate.json` → REVIEW_REQUIRED (a figure cites the lapsed rate `#r3`)

```
=== FILING CHECK — vn-vat-compliance
    file: domains/vn-vat-compliance/examples/filings/lapsed-rate.json
    period: 2026-Q2

  figures:
    - output_vat_standard=120000 [src: output-invoice-8842]  refs=['#r1']
    - output_vat_relief=15000 [src: output-invoice-8844]  refs=['#r3']

  verification:
    completeness: pass
    grounding: pass
    freshness: flag expired=['#r3']
    sources: pass
    verdict: REVIEW_REQUIRED
```

## The four sample filings

| File | Injected problem | Verdict |
|---|---|---|
| `trusted.json` | none — valid, in-date rules, all sourced | `TRUSTED` |
| `lapsed-rate.json` | cites `#r3` (rate lapsed 2023-12-31) | `REVIEW_REQUIRED` — freshness |
| `hallucinated-source.json` | cites `#r99` (no such anchor) | `REJECTED` — grounding |
| `missing-source.json` | a figure has no source document | `REVIEW_REQUIRED` — sources |

Run any of them:

```bash
python3 -m core.wiki --domain vn-vat-compliance --check domains/vn-vat-compliance/examples/filings/<file>.json
```
