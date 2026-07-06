#!/usr/bin/env python3
"""
Role-Based Verifiable Wiki — shared engine
==========================================

One canonical knowledge base per domain, served to role-assigned agents — each in its
own template shape — through a verification gate (completeness, grounding, freshness)
so every answer is trustworthy.

This module is DOMAIN-AGNOSTIC. Domains live under ``domains/<name>/knowledge-base.md``
and follow a common anchor schema (type: state | transition | rule | open), so the same
engine and role projections work on any domain unchanged.

Stdlib only. Run from the repo root:
    python3 -m core.wiki --list-domains
    python3 -m core.wiki --domain support-ticket --role orchestrator --task "How is on-hold handled?"
    python3 -m core.wiki --domain support-ticket --self-check
    python3 -m core.wiki --domain support-ticket --demo-hallucination
"""

import argparse
import json
import re
from datetime import date, datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent      # repo root
DOMAINS_DIR = BASE / "domains"
LOG_PATH = BASE / "measurement-log.jsonl"


# --------------------------------------------------------------------------- #
# Domains                                                                       #
# --------------------------------------------------------------------------- #
def kb_path(domain):
    return DOMAINS_DIR / domain / "knowledge-base.md"


def available_domains():
    if not DOMAINS_DIR.exists():
        return []
    return sorted(p.name for p in DOMAINS_DIR.iterdir() if (p / "knowledge-base.md").exists())


# --------------------------------------------------------------------------- #
# Knowledge base parsing — the wiki is plain markdown; agents read it directly  #
# --------------------------------------------------------------------------- #
def parse_kb(path):
    """Return (meta, anchors). Anchors are the atomic, citable facts (#s1, #t5, ...)."""
    text = Path(path).read_text(encoding="utf-8")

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
# Role templates — same facts, shaped per role. Every filled value carries the  #
# anchor ids it came from (`refs`) so the grounding check can prove nothing was #
# invented. Works on any domain that follows the common anchor schema.          #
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
def _parse_date(s):
    """Parse an ISO date, or None if absent/malformed (treated as no constraint)."""
    try:
        return datetime.strptime(s, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None


def verify(role, output, anchors, meta):
    """Verify a role projection against the KB (completeness for that role's fields)."""
    return _gate(ROLES[role]["required"], output, anchors, meta)


def _gate(required, output, anchors, meta):
    """Core verification gate. `required` = the fields that must be non-empty.
    Shared by role projections (verify) and externally-supplied filings (check_filing)."""
    valid_ids = set(anchors)

    missing = [f for f in required if not output.get(f)]

    # Split cited refs into unanchored (no such anchor = possible hallucination)
    # and cited (a real anchor the output relies on — subject to per-anchor freshness).
    unanchored = []
    cited = set()
    for items in output.values():
        for it in items:
            for ref in it.get("refs", []):
                if ref in valid_ids:
                    cited.add(ref)
                else:
                    unanchored.append(ref)

    # Doc-level freshness: is the whole KB past its verification window?
    threshold = int(meta.get("freshness_days", "90"))
    verified_on = _parse_date(meta.get("last_verified"))
    age = (date.today() - verified_on).days if verified_on else None
    stale = age is None or age > threshold

    # Per-anchor freshness: an individual cited rule may have lapsed or not yet
    # taken effect, even when the KB as a whole is fresh. This is what lets the
    # gate flag one expired rule (e.g. a tax rate past its expiry date).
    today = date.today()
    expired = sorted(
        aid for aid in cited
        if (d := _parse_date(anchors[aid].get("expires"))) and d < today
    )
    not_yet = sorted(
        aid for aid in cited
        if (d := _parse_date(anchors[aid].get("effective_from"))) and d > today
    )
    stale_anchors = expired + not_yet

    fresh_flags = []
    if stale:
        fresh_flags.append(f"age_days={age} threshold={threshold}")
    if expired:
        fresh_flags.append(f"expired={expired}")
    if not_yet:
        fresh_flags.append(f"not_yet_effective={not_yet}")

    if unanchored:
        verdict = "REJECTED"          # a claim with no source = possible hallucination
    elif missing or fresh_flags:
        verdict = "REVIEW_REQUIRED"
    else:
        verdict = "TRUSTED"

    return {
        "completeness": "pass" if not missing else f"flag missing={missing}",
        "grounding": "pass" if not unanchored else f"flag unanchored={unanchored}",
        "freshness": "pass" if not fresh_flags else "flag " + "; ".join(fresh_flags),
        "verdict": verdict,
        "_age_days": age,
        "_missing": missing,
        "_unanchored": unanchored,
        "_stale_anchors": stale_anchors,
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


def log_run(domain, role, task, output, gate, meta, required=None):
    if required is None:
        required = ROLES.get(role, {}).get("required", list(output.keys()))
    filled = sum(1 for f in required if output.get(f))
    row = {
        "ts": datetime.now().isoformat(timespec="seconds"),
        "domain": domain,
        "kb_version": meta.get("version"),
        "role": role,
        "task": task,
        "required": len(required),
        "filled": filled,
        "gaps": gate["_missing"],
        "unanchored": gate["_unanchored"],
        "freshness_age_days": gate["_age_days"],
        "stale_anchors": gate["_stale_anchors"],
        "verdict": gate["verdict"],
    }
    with LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def run(domain, role, task, anchors, meta, poison=False):
    output = ROLES[role]["project"](anchors, meta)
    if poison:  # demo: inject a fact with no source -> gate must catch it
        output["facts"].append(
            {"value": "tickets auto-escalate after 1 hour", "refs": ["#t99"]}
        )
    gate = verify(role, output, anchors, meta)
    render(role, task, output, gate)
    log_run(domain, role, task, output, gate, meta)
    return gate


# --------------------------------------------------------------------------- #
# Filing check — verify an externally-supplied filing (real input) against KB   #
# --------------------------------------------------------------------------- #
FILING_REQUIRED = ["period", "figures"]


def check_filing(filing, anchors, meta):
    """Gate a candidate filing supplied from outside (not a self-projection).

    filing = {"period": str,
              "figures": [{"line", "amount", "refs": [anchor ids], "source"}, ...]}

    Reuses the same grounding + freshness gate, then adds the domain's invariant
    that every reported figure must name a source document (#r5).
    Returns (gate, output).
    """
    figures = filing.get("figures", [])
    output = {
        "period": ([{"value": filing.get("period", ""), "refs": []}]
                   if filing.get("period") else []),
        "figures": [
            {"value": f'{f.get("line","?")}={f.get("amount","?")} '
                      f'[src: {f.get("source") or "MISSING"}]',
             "refs": f.get("refs", [])}
            for f in figures
        ],
    }
    gate = _gate(FILING_REQUIRED, output, anchors, meta)

    missing_sources = [f.get("line", "?") for f in figures if not f.get("source")]
    gate["sources"] = "pass" if not missing_sources else f"flag missing_source_for={missing_sources}"
    if missing_sources and gate["verdict"] == "TRUSTED":
        gate["verdict"] = "REVIEW_REQUIRED"
    return gate, output


def run_check(domain, filing_path, anchors, meta):
    filing = json.loads(Path(filing_path).read_text(encoding="utf-8"))
    gate, output = check_filing(filing, anchors, meta)
    print(f"\n=== FILING CHECK — {domain}")
    print(f"    file: {filing_path}")
    print(f"    period: {filing.get('period', '(none)')}\n")
    print("  figures:")
    for it in output["figures"] or ["  (none)"]:
        val = it["value"] if isinstance(it, dict) else it
        refs = it.get("refs", []) if isinstance(it, dict) else []
        print(f"    - {val}  refs={refs}")
    print("\n  verification:")
    for k in ("completeness", "grounding", "freshness", "sources", "verdict"):
        print(f"    {k}: {gate[k]}")
    log_run(domain, "filing-check", f"check {Path(filing_path).name}",
            output, gate, meta, required=FILING_REQUIRED)
    return gate


# --------------------------------------------------------------------------- #
def main():
    ap = argparse.ArgumentParser(description="Role-Based Verifiable Wiki")
    ap.add_argument("--domain", default="support-ticket", help="domain under domains/")
    ap.add_argument("--role", choices=list(ROLES))
    ap.add_argument("--task", default="(unspecified)")
    ap.add_argument("--list-domains", action="store_true")
    ap.add_argument("--self-check", action="store_true", help="run all roles")
    ap.add_argument("--demo-hallucination", action="store_true",
                    help="inject a fabricated fact and show the gate rejecting it")
    ap.add_argument("--check", metavar="FILE",
                    help="verify a candidate filing JSON against the KB")
    args = ap.parse_args()

    if args.list_domains:
        for d in available_domains():
            print(d)
        return

    path = kb_path(args.domain)
    if not path.exists():
        ap.error(f"unknown domain '{args.domain}'. Available: {available_domains() or '(none)'}")
    meta, anchors = parse_kb(path)

    if args.check:
        run_check(args.domain, args.check, anchors, meta)
        return

    if args.demo_hallucination:
        print(f"[{args.domain}] injecting a fabricated claim (no source anchor) into curator output...")
        gate = run(args.domain, "curator", "demo: hallucinated fact", anchors, meta, poison=True)
        print(f"\n>>> Gate verdict: {gate['verdict']} "
              f"({'caught the hallucination' if gate['verdict'] == 'REJECTED' else 'MISS'})")
        return

    if args.self_check:
        for role in ROLES:
            run(args.domain, role, "self-check", anchors, meta)
        print(f"\nLogged {len(ROLES)} runs to {LOG_PATH.name}")
        return

    if not args.role:
        ap.error("provide --role, or use --self-check / --demo-hallucination / --list-domains")
    run(args.domain, args.role, args.task, anchors, meta)


if __name__ == "__main__":
    main()
