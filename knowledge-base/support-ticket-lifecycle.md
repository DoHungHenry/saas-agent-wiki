# Canonical KB — Support Ticket Lifecycle

> Single source of truth. Every extraction must cite the anchor ids below.
> Fully invented, generic SaaS support domain — no real company, product, or client.

<!-- meta
doc_id: kb.support-ticket
version: 1.0.0
last_verified: 2026-07-03
freshness_days: 90
owner: support-knowledge-owner
-->

## Actors

- **`#a1`** type:actor | text:Requester — the customer who filed the ticket
- **`#a2`** type:actor | text:Support Agent — human or AI handling the ticket
- **`#a3`** type:actor | text:Escalation Engineer — deeper technical owner

## States

- **`#s1`** type:state | text:OPEN — created, not yet assigned
- **`#s2`** type:state | text:ASSIGNED — picked up by a support agent
- **`#s3`** type:state | text:IN_PROGRESS — actively being worked
- **`#s4`** type:state | text:ON_HOLD — paused, waiting on the requester
- **`#s5`** type:state | text:ESCALATED — handed to an escalation engineer
- **`#s6`** type:state | text:RESOLVED — fix delivered, awaiting confirmation
- **`#s7`** type:state | text:CLOSED — terminal, no further action

## Transitions

- **`#t1`** type:transition | from:OPEN | to:ASSIGNED | handler:triage | hitl:false | text:auto-triage assigns to a queue
- **`#t2`** type:transition | from:ASSIGNED | to:IN_PROGRESS | handler:support-agent | hitl:false | text:agent starts work
- **`#t3`** type:transition | from:IN_PROGRESS | to:ON_HOLD | handler:support-agent | hitl:false | text:agent pauses, waiting on requester
- **`#t4`** type:transition | from:ON_HOLD | to:IN_PROGRESS | handler:support-agent | hitl:false | text:requester replied, work resumes
- **`#t5`** type:transition | from:IN_PROGRESS | to:ESCALATED | handler:support-agent | hitl:true | text:agent proposes escalation, human approves
- **`#t6`** type:transition | from:IN_PROGRESS | to:RESOLVED | handler:support-agent | hitl:true | text:agent proposes resolution, human confirms
- **`#t7`** type:transition | from:RESOLVED | to:CLOSED | handler:system | hitl:false | text:auto-close after 72h with no reopen
- **`#t8`** type:transition | from:RESOLVED | to:IN_PROGRESS | handler:requester | hitl:false | text:requester reopens within the window

## Rules & invariants

- **`#r1`** type:rule | text:ON_HOLD and ESCALATED are never terminal — must return to IN_PROGRESS or move to RESOLVED
- **`#r2`** type:rule | text:only a human may approve ESCALATED and RESOLVED — agents propose, humans confirm
- **`#r3`** type:rule | text:CLOSED is reachable only from RESOLVED — no direct close from an active state

## Open questions (need an owner decision)

- **`#q1`** type:open | owner:product | text:does the SLA timer pause while ON_HOLD?
- **`#q2`** type:open | owner:product | text:is the 72h auto-close window configurable per plan tier?
