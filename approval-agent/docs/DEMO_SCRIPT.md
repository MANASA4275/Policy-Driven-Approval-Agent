# 5-Minute Demo Script

Matches the structure requested in the Supervity brief exactly.

## 0:00–2:00 — Tech stack and architecture

- State the problem: policies live in plain English, but approval systems usually
  hardcode them — every change needs an engineer. This agent takes the rules as
  runtime configuration instead.
- Walk the architecture diagram (README): React console → FastAPI → two backend
  halves — an LLM layer that *only* turns rule text into structure, and a
  deterministic engine that *only* makes decisions. Say explicitly: **the LLM never
  sees a claim, and the engine never calls an LLM** — that split is the core design
  decision.
- One sentence each on why FastAPI/SQLite/Claude were chosen (see README table) —
  don't over-explain, this is 2 minutes.

## 2:00–4:00 — Live application walkthrough

1. Show the pre-seeded rules panel and the pending claims table.
2. Click **Run batch** — decisions populate.
3. Open the **Engineering / $1,450** claim: two rules matched with different
   actions (approve vs. escalate); show both in the trace, and that the more
   restrictive one won, with the reasoning visible. *This is the non-happy-path
   moment the brief asks for.*
4. Open the **missing-department** claim: no rule can match, system escalates by
   default rather than guessing or crashing.
5. Add a new rule live, in plain English, in the left panel. This is the one
   moment during the demo where the real Claude API call happens on camera — show
   the structured `{conditions, action}` that comes back and that it's now listed
   as `active`.
6. Re-run the batch — the new rule applies immediately, no redeploy needed.

## 4:00–5:00 — Design tradeoff

Explain the deterministic-engine vs. LLM-driven-decisions tradeoff (see README
"Tradeoffs"): an LLM could make the decision layer more flexible, but it would be
un-auditable — you couldn't point to *the* reason a claim was rejected. Since
traceability is explicitly what's being evaluated, determinism was chosen even
though it means truly novel/ambiguous rules get flagged for human review instead
of a best-effort guess. Name what was deliberately left out (auth, rule versioning,
pagination) as scope decisions, not oversights.

## Notes for whoever is presenting

- Rehearse the batch-run + rule-add sequence at least twice — it's the one live
  network dependency (the Claude API call) and needs to feel reliable on camera.
- If the live LLM call is slow or fails during recording, the seeded rules alone
  are enough to complete the demo — don't panic-narrate, just move to the next
  seeded example and mention the live-add as a fallback aside.
- Keep the rule text you use for the live add prepared and typed out in advance
  (e.g. *"Reject travel expenses over $3,000 without a receipt"*) so you're not
  composing it on camera.
