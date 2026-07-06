# Role-Based Verifiable Wiki

**One canonical knowledge base per domain → served to role-assigned agents, each in its own
template shape → through a verification gate that proves the answer is complete, grounded, and fresh.**

Most "AI wiki" setups stop at retrieval. Retrieval that is *sometimes* incomplete or
hallucinated is exactly what makes a team stop trusting AI. This project adds the layer that's
usually missing: **the extraction is verified before it reaches anyone.**

One shared engine works across domains — because every domain's knowledge follows a common
anchor schema, the same verification and role projections apply unchanged. Stdlib Python. No
install, no API key, no external calls.

---

## The idea

In a real deployment you don't have one agent — you have several, each with a **role**. They
need the *same* facts in *different* shapes:

| Role-assigned agent | Uses the wiki to... |
|---|---|
| **Orchestrator** | route work — who handles each step, where a human must approve |
| **Evaluator** | check the other agents didn't break the rules (QA for stochastic output) |
| **Curator** | own the facts — sources, freshness, and what still needs a human decision |

One source of truth, three verified role-shaped views — for **any** domain.

```
domains/<name>/knowledge-base.md  →  role template  →  projection  →  verification gate  →  answer
 (single source, common schema)      (per-agent shape)  (fill from KB)   completeness            + metric log
                                                                         grounding  ← hallucination check
                                                                         freshness
```

---

## Domains

| Domain | Reliability lesson it proves |
|---|---|
| `support-ticket` | **grounding** — reject a fabricated source |
| `vn-vat-compliance` | **per-anchor freshness + HITL** — flag one lapsed rule; keep a human on the filing action *(fully invented, not tax advice)* |

## Quickstart (from the repo root)

```bash
python3 -m core.wiki --list-domains
python3 -m core.wiki --domain support-ticket --role orchestrator --task "How is on-hold handled?"
python3 -m core.wiki --domain support-ticket --self-check           # run all three roles
python3 -m core.wiki --domain support-ticket --demo-hallucination   # watch the gate REJECT a fabricated fact

# domain 2 — freshness: curator/evaluator cite a lapsed rule -> REVIEW_REQUIRED; orchestrator stays TRUSTED
python3 -m core.wiki --domain vn-vat-compliance --self-check

# verify a real input filing against the KB (grounding + freshness + source-document invariant)
python3 -m core.wiki --domain vn-vat-compliance --check domains/vn-vat-compliance/examples/filings/lapsed-rate.json
```

Every run appends a row to `measurement-log.jsonl` (domain, role, completeness, verdict, timing) —
because you can't improve what you don't measure.

### Tests

```bash
python3 -m unittest discover -s tests
```

The suite runs against every domain and asserts the reliability claim directly — most
importantly that a fact citing a source not in the KB is **REJECTED**, not served.

---

## The verification gate (the point)

Three independent checks on every extraction:

- **Completeness** — every required field for the role is filled (declaring an unknown counts; silent omission doesn't).
- **Grounding** — every claim cites a real anchor id (`#t5`, `#r1`, …) that exists in the KB. A claim with no valid source ⇒ **REJECTED**.
- **Freshness** — the KB is within its verification window, **and** no *individual* cited anchor has lapsed or is not-yet-effective (optional `expires` / `effective_from` per anchor). One expired rule flags on its own, even when the KB as a whole is fresh.

Verdict: all pass → `TRUSTED` · freshness/completeness flag → `REVIEW_REQUIRED` · grounding flag → `REJECTED`.

---

## Repo layout

```
role-based-verifiable-wiki/
├── core/
│   └── wiki.py                        # shared, domain-agnostic engine
├── domains/
│   ├── support-ticket/
│   │   ├── knowledge-base.md          # this domain's source of truth
│   │   ├── examples/sample-run.md
│   │   └── README.md
│   └── vn-vat-compliance/             # domain 2 — freshness + HITL (invented)
│       ├── knowledge-base.md
│       ├── examples/sample-run.md
│       ├── examples/filings/*.json    # sample inputs for --check
│       └── README.md
├── tests/
│   └── test_wiki.py                   # runs against every domain
├── posts/                             # build-in-public notes (content artifact)
├── README.md
└── LICENSE
```

## Adding a new domain

1. Create `domains/<name>/knowledge-base.md` following the anchor schema and a `<!-- meta -->` block.
   Each anchor is one bullet:
   ```
   - **`#id`** type:state|transition|rule|open | key:value | ...
   ```
   - `transition` anchors carry `from | to | handler | hitl | text`; set `hitl:true` where a human must stay in the loop.
   - **Optional freshness fields** on any anchor: `expires:YYYY-MM-DD` and/or `effective_from:YYYY-MM-DD`.
     When such an anchor is cited in an answer, the gate flags it once it has lapsed / before it takes
     effect — even if the KB as a whole is fresh. Omit them and the anchor is always in-date.
   - The `<!-- meta -->` block sets doc-level freshness: `last_verified:YYYY-MM-DD` + `freshness_days:N`.
2. That's it — the engine, roles, and tests pick it up automatically:
   ```bash
   python3 -m core.wiki --domain <name> --self-check
   python3 -m unittest discover -s tests
   ```
3. (Optional) To verify real inputs against the KB, drop sample filings under
   `domains/<name>/examples/filings/*.json` and run `--check <file>` (see the vn-vat-compliance domain).

The engine stays shared; only the knowledge differs per domain. If a domain ever needs a
custom check, add a small `domains/<name>/hooks.py` — no forking the engine.

---

## Design notes / scope

- **Deterministic v1.** Projection fills templates directly from KB anchors — no LLM — so results
  are reproducible and the grounding check is exact. An LLM projection can be added behind the same
  gate later; the verification layer is the durable part.
- **One pillar, done well.** Demonstrates *knowledge flow + quality gates* — deliberately not a full
  agent platform (cost tracking, orchestration runtime, audit chains). Scope is the feature.

## License

MIT — see [LICENSE](LICENSE).

*Built as a learning artifact to explore reliable agent-knowledge infrastructure.*
