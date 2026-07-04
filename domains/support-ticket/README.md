# Domain: Support Ticket Lifecycle

A fully invented, generic SaaS support domain used to demonstrate the shared engine.
No real company, product, or client.

## What it covers

The lifecycle of a support ticket across actors (Requester, Support Agent, Escalation
Engineer) and states (OPEN → ASSIGNED → IN_PROGRESS → ON_HOLD / ESCALATED → RESOLVED → CLOSED),
including the rules that keep it safe (on-hold is never terminal; only a human approves
escalation/resolution; close only from resolved).

- Canonical source of truth: [`knowledge-base.md`](knowledge-base.md)
- Captured output: [`examples/sample-run.md`](examples/sample-run.md)

## Run (from the repo root)

```bash
python3 -m core.wiki --domain support-ticket --role orchestrator --task "How is on-hold handled?"
python3 -m core.wiki --domain support-ticket --self-check
python3 -m core.wiki --domain support-ticket --demo-hallucination
```

## Reliability lesson this domain proves

Baseline: **role-shaped views over one source + grounding** — three agents (Orchestrator,
Evaluator, Curator) get three verified shapes of the same facts, and any claim without a
real source anchor is rejected.
