# Canonical KB — VAT Return Compliance (illustrative)

> Single source of truth. Every extraction must cite the anchor ids below.
>
> **DEMONSTRATION ONLY — NOT TAX ADVICE.** This is a fully invented, generic VAT-filing
> domain used to exercise the shared engine. All rates, thresholds, and dates are made up
> and clearly labelled *(illustrative)*. No real jurisdiction, law, company, or client.

<!-- meta
doc_id: kb.vn-vat-compliance
version: 1.0.0
last_verified: 2026-06-15
freshness_days: 90
owner: vat-knowledge-owner
-->

## Actors

- **`#a1`** type:actor | text:Bookkeeper — prepares the draft return from source documents
- **`#a2`** type:actor | text:Reviewing Accountant — the human who approves and files
- **`#a3`** type:actor | text:Tax Portal — external government system; mocked, never called by an agent

## States (filing lifecycle)

- **`#s1`** type:state | text:DRAFT — return created, no data yet
- **`#s2`** type:state | text:DATA_COLLECTED — source documents gathered
- **`#s3`** type:state | text:COMPUTED — figures calculated from the source documents
- **`#s4`** type:state | text:REVIEWED — reviewing accountant has checked the figures
- **`#s5`** type:state | text:APPROVED — accountant signed off, ready to file
- **`#s6`** type:state | text:SUBMITTED — sent to the tax portal
- **`#s7`** type:state | text:ACKNOWLEDGED — portal returned a receipt (terminal, success)
- **`#s8`** type:state | text:REJECTED — portal refused the filing
- **`#s9`** type:state | text:AMENDED — a correction filed after acknowledgement

## Transitions

- **`#t1`** type:transition | from:DRAFT | to:DATA_COLLECTED | handler:bookkeeper | hitl:false | text:gather output/input invoices, contracts, bank statements
- **`#t2`** type:transition | from:DATA_COLLECTED | to:COMPUTED | handler:system | hitl:false | text:compute figures from the source documents
- **`#t3`** type:transition | from:COMPUTED | to:REVIEWED | handler:reviewing-accountant | hitl:false | text:accountant reviews the computed draft
- **`#t4`** type:transition | from:REVIEWED | to:APPROVED | handler:reviewing-accountant | hitl:true | text:human approves the return
- **`#t5`** type:transition | from:APPROVED | to:SUBMITTED | handler:reviewing-accountant | hitl:true | text:human submits to the portal — agents never auto-file
- **`#t6`** type:transition | from:SUBMITTED | to:ACKNOWLEDGED | handler:tax-portal | hitl:false | text:portal returns a receipt
- **`#t7`** type:transition | from:SUBMITTED | to:REJECTED | handler:tax-portal | hitl:false | text:portal rejects the filing
- **`#t8`** type:transition | from:REJECTED | to:COMPUTED | handler:bookkeeper | hitl:false | text:fix the issue and recompute
- **`#t9`** type:transition | from:ACKNOWLEDGED | to:AMENDED | handler:reviewing-accountant | hitl:true | text:human files a correction to an acknowledged return

## Rules & invariants

- **`#r1`** type:rule | text:standard VAT rate is 10% *(illustrative)*
- **`#r2`** type:rule | effective_from:2025-01-01 | expires:2027-12-31 | text:reduced VAT rate of 7% applies to eligible goods, scheduled to end 2027-12-31 *(illustrative)*
- **`#r3`** type:rule | expires:2023-12-31 | text:temporary relief rate of 5% — LAPSED, no longer valid after 2023-12-31 *(illustrative)*
- **`#r4`** type:rule | text:file monthly if annual revenue exceeds 60 billion *(illustrative threshold)*, otherwise quarterly
- **`#r5`** type:rule | text:every reported figure must cite a source document — output invoice, input invoice, contract, or bank statement
- **`#r6`** type:rule | text:only a human accountant may APPROVE and SUBMIT — agents draft and compute, humans file
- **`#r7`** type:rule | text:AMENDED is reachable only after ACKNOWLEDGED — no silent edits to a filed return

## Open questions (need an owner decision)

- **`#q1`** type:open | owner:policy | text:is the 7% reduced rate renewed after its 2027 expiry, or does it revert to 10%?
- **`#q2`** type:open | owner:finance | text:should the monthly/quarterly revenue threshold be indexed to inflation?
