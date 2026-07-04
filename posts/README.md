# Build-in-Public Posts

Notes for social posts built *from* this project. Self-contained — no external references.

Spine: **reliable agent infrastructure** — show, in running code, how the verification gate
makes agent output trustworthy.

## Per-post checklist

- [ ] Hook on line 1 (real tension, not a title)
- [ ] Anchor to the reader's fear/goal, not just your event
- [ ] One idea per post; ~1,200–1,800 chars; short paragraphs
- [ ] End with a real question people can answer from experience
- [ ] Reliability takeaway ("AI you can trust" vs "AI slop"), not a generic aphorism
- [ ] Link the repo; the running code is the proof
- [ ] After posting: engage on others' posts, reply to every comment within the hour

## Post-angle seeds

| # | Angle | Hook idea | Ends with |
|---|-------|-----------|-----------|
| 1 | Why "AI wiki" usually fails | "Most AI wikis do retrieval. Retrieval that's sometimes wrong is why teams stop trusting AI." | "How do you stop your agents citing things that don't exist?" |
| 2 | One source, many role-shaped views | Same facts, 3 agents, 3 shapes — one verified truth | "Do your agents share memory, or each guess alone?" |
| 3 | Grounding catches a hallucination | Show `--demo-hallucination`: fabricated fact → REJECTED | "Would your pipeline have caught this?" |
| 4 | Verification is the real differentiator | completeness + grounding + freshness, ~150 lines, tested | "What do you verify before trusting an agent's answer?" |
| 5 | Measure from day one | the JSONL log → 20 min manual vs 30 sec verified | "Can you attribute your agents' output quality today?" |

> Keep every post to invented/generic domains. Never reference employer systems, names, or code.
