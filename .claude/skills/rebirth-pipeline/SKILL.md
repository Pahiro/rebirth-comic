---
name: rebirth-pipeline
description: Production workflow for Untitled Rebirth. Use when writing or revising a chapter, after any prose edit, when an arc ends, when Bennet approves prose, or when asked to request audio or start the comic. Tells you the next step and gates audio and comic on prose sign-off.
---

# Rebirth pipeline

Read `docs/framework.md` (the full rules), then use the tracker:

```
python prose/story/tools/pipeline.py status [SPEC]      # where every chapter is
python prose/story/tools/pipeline.py changed            # what went stale after edits
python prose/story/tools/pipeline.py review-plan SPEC   # which agents to run (present characters only)
python prose/story/tools/pipeline.py mark SPEC reviewed
python prose/story/tools/pipeline.py approve SPEC        # Bennet signed off the prose
python prose/story/tools/pipeline.py audio SPEC [--push] # audio comes first after approval
python prose/story/tools/pipeline.py approve SPEC --comic  # only on Bennet's separate comic go
python prose/story/tools/pipeline.py comic SPEC
python prose/story/tools/pipeline.py arc-end N
```

Order: Plan (scene list signed off) → Draft → Housekeeping (digest, refresh, threads, ledger) → Review (batch runs)
→ Bennet approves prose → **audio** → Bennet's comic go → **comic**.

Rules: never upload or send requests without Bennet's go for that batch; audio needs every voice approved in
`audio/cast.yaml`; after any prose edit regenerate the digest, run `changed`, and re-approve.
