# Role-Based Verifiable Wiki

**One canonical knowledge base → served to role-assigned agents, each in its own template
shape → through a verification gate that proves the answer is complete, grounded, and fresh.**

Most "AI wiki" setups stop at retrieval. Retrieval that is *sometimes* incomplete or
hallucinated is exactly what makes a team stop trusting AI. This small project adds the layer
that's usually missing: **the extraction is verified before it reaches anyone.**

Stdlib Python. No install, no API key, no external calls. Runs anywhere.

---

## The idea

In a real deployment you don't have one agent — you have several, each with a **role**. They
need the *same* underlying facts in *different* shapes:

| Role-assigned agent | Uses the wiki to... |
|---|---|
| **Orchestrator** | route work — who handles each step, where a human must approve |
| **Evaluator** | check the other agents didn't break the rules (QA for stochastic output) |
| **Curator** | own the facts — sources, freshness, and what still needs a human decision |

One source of truth, three verified role-shaped views. Without it, each agent gets fed random
document dumps and answers drift. With it, every agent is grounded in the same verified truth.

```
knowledge-base/*.md   →   role template   →   projection   →   verification gate   →   answer
 (single source)          (per-agent shape)   (fill from KB)    completeness              + metric log
                                                                grounding  ← hallucination check
                                                                freshness
```

---

## Quickstart

```bash
python3 wiki.py --role orchestrator --task "How is on-hold handled?"
python3 wiki.py --role evaluator   --task "What must always hold?"
python3 wiki.py --role curator      --task "What do we know, and what's unknown?"

python3 wiki.py --self-check           # run all three roles
python3 wiki.py --demo-hallucination   # watch the gate REJECT a fabricated fact
```

Every run appends one row to `measurement-log.jsonl` (role, completeness, verdict, timing) —
because you can't improve what you don't measure.

### Tests

```bash
python3 -m unittest -v
```

The suite asserts the reliability claim directly — most importantly that a fact citing a
source not in the KB is **REJECTED**, not served. If the gate ever stops catching a
hallucinated claim, the tests fail.

---

## The verification gate (the point)

Three independent checks run on every extraction:

- **Completeness** — every required field for the role is filled (declaring an unknown counts; silent omission doesn't).
- **Grounding** — every claim cites a real anchor id (`#t5`, `#r1`, …) that exists in the KB. A claim with no valid source ⇒ possible hallucination ⇒ **REJECTED**.
- **Freshness** — the KB source is within its verification window.

Verdict: all pass → `TRUSTED` · freshness/completeness flag → `REVIEW_REQUIRED` · grounding flag → `REJECTED` (not served).

The grounding check is what makes it *verifiable*: run `--demo-hallucination` and the gate
catches a fabricated fact by noticing it cites a source (`#t99`) that isn't in the knowledge base.

---

## Design notes / scope

- **Deterministic v1.** Projection fills templates directly from KB anchors — no LLM — so results
  are reproducible and the grounding check is exact. An LLM projection can be added behind the same
  gate later; the verification layer is the durable part.
- **One pillar, done well.** This demonstrates *knowledge flow + quality gates* — deliberately not
  a full agent platform (cost tracking, orchestration runtime, audit chains). Scope is the feature.
- **The KB is plain markdown** the agents read directly — human-editable, versioned, source-anchored.

---

## Repo layout

```
role-based-verifiable-wiki/
├── wiki.py                              # CLI: project → verify → log
├── knowledge-base/
│   └── support-ticket-lifecycle.md      # canonical source of truth (invented domain)
├── examples/
│   └── sample-run.md                    # captured output
├── posts/                               # "build in public" social series (artifact)
└── measurement-log.jsonl                # created on first run (gitignored)
```

---

## License

MIT — see [LICENSE](LICENSE).

*Built as a learning artifact to explore reliable agent-knowledge infrastructure.*
