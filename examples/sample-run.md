# Sample Run

Captured output. Reproduce with the commands shown.

## `python3 wiki.py --role orchestrator --task "How is on-hold handled?"`

```
=== ORCHESTRATOR — Routes work: who/what handles each transition, where humans must stay in the loop.
    task: How is on-hold handled?

  transitions:
    - #t1: OPEN -> ASSIGNED
    - #t2: ASSIGNED -> IN_PROGRESS
    - #t3: IN_PROGRESS -> ON_HOLD
    - #t4: ON_HOLD -> IN_PROGRESS
    - #t5: IN_PROGRESS -> ESCALATED
    - #t6: IN_PROGRESS -> RESOLVED
    - #t7: RESOLVED -> CLOSED
    - #t8: RESOLVED -> IN_PROGRESS
  human_in_loop_points:
    - #t5: agent proposes escalation, human approves
    - #t6: agent proposes resolution, human confirms
  automatable:
    - #t1
    - #t2
    - #t3
    - #t4
    - #t7
    - #t8
  open_decisions:
    - #q1: does the SLA timer pause while ON_HOLD? (owner: product)
    - #q2: is the 72h auto-close window configurable per plan tier? (owner: product)

  verification:
    completeness: pass
    grounding: pass
    freshness: pass
    verdict: TRUSTED
```

## `python3 wiki.py --demo-hallucination`

A fabricated claim ("tickets auto-escalate after 1 hour") is injected with a source that
doesn't exist (`#t99`). The grounding check catches it:

```
  facts:
    ...
    - tickets auto-escalate after 1 hour        <-- fabricated

  verification:
    completeness: pass
    grounding: flag unanchored=['#t99']
    freshness: pass
    verdict: REJECTED

>>> Gate verdict: REJECTED (caught the hallucination)
```

## `measurement-log.jsonl` (one row per run)

```json
{"ts": "2026-07-03T14:32:44", "kb_version": "1.0.0", "role": "orchestrator", "task": "How is on-hold handled?", "required": 4, "filled": 4, "gaps": [], "unanchored": [], "freshness_age_days": 0, "verdict": "TRUSTED"}
{"ts": "2026-07-03T14:32:44", "kb_version": "1.0.0", "role": "curator", "task": "demo: hallucinated fact", "required": 4, "filled": 4, "gaps": [], "unanchored": ["#t99"], "freshness_age_days": 0, "verdict": "REJECTED"}
```
