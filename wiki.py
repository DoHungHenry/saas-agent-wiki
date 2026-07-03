#!/usr/bin/env python3
"""
Role-Based Verifiable Wiki
==========================

One canonical knowledge base, served to role-assigned agents — each in its own
template shape — through a verification gate (completeness, grounding, freshness)
so every answer is trustworthy.

Why: most "AI wiki" setups do retrieval. Retrieval that is sometimes incomplete or
hallucinated is exactly the failure that makes teams distrust AI. This adds the layer
that is usually missing: the extraction is *verified* before it reaches anyone.

Stdlib only. No install, no API key. Deterministic projection (v1) so results are
reproducible and the grounding check is exact.

Usage:
    python3 wiki.py --role orchestrator --task "How is on-hold handled?"
    python3 wiki.py --role evaluator   --task "What must always hold?"
    python3 wiki.py --role curator      --task "What do we know, and what's unknown?"
    python3 wiki.py --self-check              # run all roles
    python3 wiki.py --demo-hallucination      # show the gate REJECTING a fabricated fact
"""

import argparse
import json
import re
from datetime import date, datetime
from pathlib import Path

BASE = Path(__file__).parent
KB_PATH = BASE / "knowledge-base" / "support-ticket-lifecycle.md"
LOG_PATH = BASE / "measurement-log.jsonl"


# --------------------------------------------------------------------------- #
# Knowledge base parsing — the wiki is plain markdown; agents read it directly #
# --------------------------------------------------------------------------- #
def parse_kb(path):
    """Return (meta, anchors). Anchors are the atomic, citable facts (#s1, #t5, ...)."""
    text = path.read_text(encoding="utf-8")

    meta = {}
    m = re.search(r"<!--\s*meta(.*?)-->", text, re.S)
    if m:
        for line in m.group(1).strip().splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()

    anchors = {}
    for line in text.splitlines():
        am = re.match(r"\s*-\s*\*\*`(#\w+)`\*\*\s*(.*)", line)
        if not am:
            continue
        aid, rest = am.group(1), am.group(2)
        fields = {"id": aid}
        for part in rest.split("|"):
            if ":" in part:
                k, v = part.split(":", 1)
                fields[k.strip()] = v.strip()
        anchors[aid] = fields
    return meta, anchors


def _by_type(anchors, t):
    return [a for a in anchors.values() if a.get("type") == t]


# --------------------------------------------------------------------------- #
# Role templates — each role-assigned agent needs the same facts, shaped        #
# differently. A projection fills the template ONLY from KB anchors.            #
# Every filled value carries the anchor ids it came from (`refs`) so the        #
# grounding check can prove nothing was invented.                               #
# --------------------------------------------------------------------------- #
def project_orchestrator(anchors, meta):
    tr = _by_type(anchors, "transition")
    return {
        "transitions": [
            {"value": f'{a["id"]}: {a.get("from","?")} -> {a.get("to","?")}', "refs": [a["id"]]}
            for a in tr
        ],
        "human_in_loop_points": [
            {"value": f'{a["id"]}: {a.get("text","")}', "refs": [a["id"]]}
            for a in tr if a.get("hitl") == "true"
        ],
        "automatable": [
            {"value": a["id"], "refs": [a["id"]]}
            for a in tr if a.get("hitl") == "false"
        ],
        "open_decisions": [
            {"value": f'{a["id"]}: {a.get("text","")} (owner: {a.get("owner","?")})', "refs": [a["id"]]}
            for a in _by_type(anchors, "open")
        ],
    }


def project_evaluator(anchors, meta):
    rules = _by_type(anchors, "rule")
    tr = _by_type(anchors, "transition")
    return {
        "invariants": [
            {"value": f'{a["id"]}: {a.get("text","")}', "refs": [a["id"]]} for a in rules
        ],
        "pass_criteria": [
            {"value": f'output preserves {a["id"]}', "refs": [a["id"]]} for a in rules
        ],
        "failure_modes": [
            {"value": f'violates {a["id"]}: {a.get("text","")}', "refs": [a["id"]]} for a in rules
        ],
        "golden_example": [
            {"value": f'{a["id"]}: {a.get("from")} -> {a.get("to")}', "refs": [a["id"]]}
            for a in tr[:1]
        ],
    }


def project_curator(anchors, meta):
    facts = _by_type(anchors, "state") + _by_type(anchors, "transition") + _by_type(anchors, "rule")

    def fact_text(a):
        return a.get("text") or f'{a.get("from","")} -> {a.get("to","")}'

    return {
        "facts": [{"value": f'{a["id"]}: {fact_text(a)}', "refs": [a["id"]]} for a in facts],
        "source_anchors": [{"value": a["id"], "refs": [a["id"]]} for a in facts],
        "freshness": [{"value": f'last_verified {meta.get("last_verified","?")}', "refs": []}],
        "gaps_needing_owner": [
            {"value": f'{a["id"]}: {a.get("text","")} (owner: {a.get("owner","?")})', "refs": [a["id"]]}
            for a in _by_type(anchors, "open")
        ],
    }


ROLES = {
    "orchestrator": {
        "desc": "Routes work: who/what handles each transition, where humans must stay in the loop.",
        "required": ["transitions", "human_in_loop_points", "automatable", "open_decisions"],
        "project": project_orchestrator,
    },
    "evaluator": {
        "desc": "QA for stochastic output: invariants, failure modes, pass criteria.",
        "required": ["invariants", "pass_criteria", "failure_modes", "golden_example"],
        "project": project_evaluator,
    },
    "curator": {
        "desc": "Owns the knowledge: facts, sources, freshness, and what still needs an owner.",
        "required": ["facts", "source_anchors", "freshness", "gaps_needing_owner"],
        "project": project_curator,
    },
}


# --------------------------------------------------------------------------- #
# Verification gate — the differentiator                                        #
# --------------------------------------------------------------------------- #
def verify(role, output, anchors, meta):
    required = ROLES[role]["required"]
    valid_ids = set(anchors)

    missing = [f for f in required if not output.get(f)]

    unanchored = []
    for items in output.values():
        for it in items:
            for ref in it.get("refs", []):
                if ref not in valid_ids:
                    unanchored.append(ref)

    lv = meta.get("last_verified")
    threshold = int(meta.get("freshness_days", "90"))
    try:
        age = (date.today() - datetime.strptime(lv, "%Y-%m-%d").date()).days
    except (TypeError, ValueError):
        age = None

    stale = age is None or age > threshold

    if unanchored:
        verdict = "REJECTED"          # a claim with no source = possible hallucination
    elif missing or stale:
        verdict = "REVIEW_REQUIRED"
    else:
        verdict = "TRUSTED"

    return {
        "completeness": "pass" if not missing else f"flag missing={missing}",
        "grounding": "pass" if not unanchored else f"flag unanchored={unanchored}",
        "freshness": "pass" if not stale else f"flag age_days={age} threshold={threshold}",
        "verdict": verdict,
        "_age_days": age,
        "_missing": missing,
        "_unanchored": unanchored,
    }


# --------------------------------------------------------------------------- #
# Output + measurement                                                          #
# --------------------------------------------------------------------------- #
def render(role, task, output, gate):
    print(f"\n=== {role.upper()} — {ROLES[role]['desc']}")
    print(f"    task: {task}\n")
    for field in ROLES[role]["required"]:
        print(f"  {field}:")
        for it in output.get(field, []) or ["  (empty)"]:
            val = it["value"] if isinstance(it, dict) else it
            print(f"    - {val}")
    print("\n  verification:")
    for k in ("completeness", "grounding", "freshness", "verdict"):
        print(f"    {k}: {gate[k]}")


def log_run(role, task, output, gate, meta):
    required = ROLES[role]["required"]
    filled = sum(1 for f in required if output.get(f))
    row = {
        "ts": datetime.now().isoformat(timespec="seconds"),
        "kb_version": meta.get("version"),
        "role": role,
        "task": task,
        "required": len(required),
        "filled": filled,
        "gaps": gate["_missing"],
        "unanchored": gate["_unanchored"],
        "freshness_age_days": gate["_age_days"],
        "verdict": gate["verdict"],
    }
    with LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def run(role, task, anchors, meta, poison=False):
    output = ROLES[role]["project"](anchors, meta)
    if poison:  # demo: inject a fact with no source -> gate must catch it
        output["facts"].append(
            {"value": "tickets auto-escalate after 1 hour", "refs": ["#t99"]}
        )
    gate = verify(role, output, anchors, meta)
    render(role, task, output, gate)
    log_run(role, task, output, gate, meta)
    return gate


# --------------------------------------------------------------------------- #
def main():
    ap = argparse.ArgumentParser(description="Role-Based Verifiable Wiki")
    ap.add_argument("--role", choices=list(ROLES))
    ap.add_argument("--task", default="(unspecified)")
    ap.add_argument("--self-check", action="store_true", help="run all roles")
    ap.add_argument("--demo-hallucination", action="store_true",
                    help="inject a fabricated fact and show the gate rejecting it")
    args = ap.parse_args()

    meta, anchors = parse_kb(KB_PATH)

    if args.demo_hallucination:
        print("Injecting a fabricated claim (no source anchor) into the curator output...")
        gate = run("curator", "demo: hallucinated fact", anchors, meta, poison=True)
        print(f"\n>>> Gate verdict: {gate['verdict']} "
              f"({'caught the hallucination' if gate['verdict'] == 'REJECTED' else 'MISS'})")
        return

    if args.self_check:
        for role in ROLES:
            run(role, "self-check", anchors, meta)
        print(f"\nLogged {len(ROLES)} runs to {LOG_PATH.name}")
        return

    if not args.role:
        ap.error("provide --role, or use --self-check / --demo-hallucination")
    run(args.role, args.task, anchors, meta)


if __name__ == "__main__":
    main()
