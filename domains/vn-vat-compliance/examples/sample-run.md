# Sample Run — vn-vat-compliance

Captured output. Reproduce from the repo root. All numbers are *(illustrative)* — not tax advice.

## `--role orchestrator` → TRUSTED (relies only on transitions)

```
=== ORCHESTRATOR — Routes work: who/what handles each transition, where humans must stay in the loop.
    task: Where must a human stay in the loop?

  human_in_loop_points:
    - #t4: human approves the return
    - #t5: human submits to the portal — agents never auto-file
    - #t9: human files a correction to an acknowledged return
  automatable:
    - #t1
    - #t2
    - #t3
    - #t6
    - #t7
    - #t8

  verification:
    completeness: pass
    grounding: pass
    freshness: pass
    verdict: TRUSTED
```

## `--role curator` → REVIEW_REQUIRED (cites the lapsed rule `#r3`)

The Curator surfaces every rule, including `#r3` (a rate that lapsed after 2023-12-31). The
per-anchor freshness check catches it and refuses to certify the answer:

```
  facts:
    ...
    - #r3: temporary relief rate of 5% — LAPSED, no longer valid after 2023-12-31 *(illustrative)*
    ...

  verification:
    completeness: pass
    grounding: pass
    freshness: flag expired=['#r3']
    verdict: REVIEW_REQUIRED
```

The KB as a whole is fresh (`last_verified` well within its window) — only the *individual*
lapsed rule trips the gate. That's per-anchor freshness, not document-level staleness.

## `--demo-hallucination` → REJECTED (grounding, unchanged)

A fabricated claim cited to a source that doesn't exist is rejected before it reaches anyone:

```
  verification:
    grounding: flag unanchored=['#t99']
    verdict: REJECTED

>>> Gate verdict: REJECTED (caught the hallucination)
```
