# Policy-Driven Approval Agent

Built for the Supervity Forward Deployed Engineer technical screening (Problem 4).

## Project overview

A working prototype of an expense-approval agent that takes **plain-English business
rules** — e.g. *"Auto-approve expenses under $500 for Sales"* — and applies them to a
batch of synthetic expense claims, producing an **approve / reject / escalate**
decision per claim with a fully traceable rationale a non-technical reviewer can read
without touching the source code.

It addresses **Problem 4: Policy-Driven Approval Agent** from the Supervity assessment
brief. The three things the brief specifically asks to be evaluated on — a genuinely
configurable rules layer, decision traceability, and edge-case handling — are the
things this project is built around, not features bolted on afterward.

## Architecture

```
React (Vite + Tailwind)  →  FastAPI backend  →  SQLite
                                 │
                     ┌───────────┴────────────┐
                     │                        │
              AI/LLM layer            Deterministic rules engine
        (parses plain-English      (evaluates claims, resolves
         rule text → structured     conflicts, produces decisions
         conditions + action)       — zero LLM calls, pure functions)
```

The two backend halves are deliberately separated into different modules
(`app/llm_parser.py` vs `app/rules_engine.py`) with a hard boundary: the LLM only ever
turns *text into structure*, and only the deterministic engine ever decides a claim's
outcome. The LLM can never silently override a business rule, because it never sees
a claim — only rule text.

Every LLM extraction also passes through a deterministic validator
(`llm_parser._validate`) before a rule can go live. If the model returns anything
outside the supported schema (unknown field, missing action, low self-reported
confidence), the rule is stored as `needs_review` and is excluded from the engine
until a human fixes the wording — visible in the UI, never silently dropped.

## Tech stack

| Layer | Choice | Why |
|---|---|---|
| Frontend | React + Vite + Tailwind | Fast local dev, no build complexity, easy to explain line-by-line in a follow-up interview. |
| Backend | Python + FastAPI | Async-ready, auto-generated OpenAPI docs at `/docs`, and pairs naturally with `pytest` for the business-logic tests that matter most here. |
| Database | SQLite | Zero external setup — the whole app runs from a clean environment with one command, which matters for a 24-hour, single-reviewer demo. |
| LLM | Anthropic Claude (`claude-sonnet-4-6`) | Strong instruction-following for constrained structured-extraction tasks; a natural fit given the interview context. |
| Testing | Pytest (backend logic), Vitest + Testing Library (a few key UI states) | Backend rules-engine tests are the highest-value tests in this project by far; UI tests are kept minimal on purpose. |

## Features implemented

- Add/edit/delete plain-English rules through the UI; each is parsed live by Claude
  into structured `{conditions, action}` and shown in both raw and structured form
- Deterministic rules engine with explicit conflict-resolution policy
  (reject > escalate > approve; see Assumptions)
- One-click batch run across all synthetic claims, decisions persisted to SQLite
- Per-claim decision drawer showing the full trace: input → rules evaluated →
  evidence compared → decision & rationale — including every rule that *matched*,
  not just the one that won
- Rules that fail LLM parsing are visibly flagged `needs_review` and are never
  silently applied
- Synthetic dataset covering normal, boundary, conflicting-rule, no-match, and
  missing-data cases (see `backend/app/seed_data.py`)
- 25 backend unit tests covering the rules engine and the LLM-output validator
  (the two places correctness actually matters)

## Setup

Requires Python 3.11+ and Node 18+.

### Backend

```bash
cd backend
python3 -m venv venv && source venv/bin/activate     # optional but recommended
pip install -r requirements.txt --break-system-packages   # drop the flag if not using a system Python
cp .env.example .env
# edit .env and add your ANTHROPIC_API_KEY
uvicorn app.main:app --reload --port 8000
```

The SQLite database and synthetic seed data (6 rules, 8 claims) are created
automatically on first run — nothing to migrate or seed by hand.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open the printed local URL (default `http://localhost:5173`). The Vite dev server
proxies `/api` to the backend on port 8000.

### Run tests

```bash
# backend (25 tests — the rules engine and LLM-output validator)
./run_tests.sh
# or directly:
cd backend && pytest -v

# frontend (a handful of key UI-state tests)
cd frontend && npm test
```

## Demo flow (recommended)

1. Open the console — rules panel on the left (pre-seeded), claims table on the right (`pending`).
2. Click **Run batch against active rules** — decisions populate live.
3. Click into the **Engineering / $1,450** claim — this is the conflicting-rules edge
   case: two rules match with different actions, and the drawer shows both, with the
   winner and *why* it won.
4. Click into the claim with a **missing department** — shows the fail-safe default
   (escalate, no rule can match) rather than a crash or a guess.
5. Add a **new rule live** in the left panel (e.g. *"Reject travel expenses over
   $3,000 without a receipt"*) — this is the one moment the actual LLM call happens
   on camera; show the structured extraction that comes back.
6. Re-run the batch to show the new rule taking effect immediately, no redeploy.

## Assumptions

| # | Ambiguity | Assumption made | Why |
|---|---|---|---|
| 1 | How expressive must plain-English rule parsing be? | Rules follow a constrained pattern (`[condition(s)] → [action] [scope]`) over a fixed field/operator/action vocabulary; anything outside that is flagged `needs_review` rather than guessed. | A fully general NLP rule engine isn't achievable reliably in 24 hours, and would be exactly the "over-engineered" trap the assessment warns against avoiding. |
| 2 | Precedence when multiple rules match one claim | Most restrictive action wins: reject > escalate > approve. All matching rules are shown, not just the winner. | Conservative-by-default is a defensible real-world approval policy, and hiding the conflict would undermine the traceability the brief specifically evaluates. |
| 3 | What happens when no rule matches | Default to `escalate`, never silent auto-approval. | Fail-safe default; an unhandled case going to a human is lower-risk than one going unnoticed. |
| 4 | Claim/rule data format | JSON/CSV-shaped synthetic data, seeded on first run. | Matches the brief's explicit call for mock/synthetic data with no real integrations. |
| 5 | Persistence | SQLite, file-based, zero setup. | The app must run from a clean environment on a 24-hour clock — a hosted DB adds risk for no evaluated benefit. |
| 6 | Auth / multi-tenancy | Out of scope; single implicit reviewer role. | Not part of what the brief evaluates; would burn build hours on a non-scored dimension. |

## Tradeoffs

**Deterministic engine vs. LLM-driven decisions.** The most consequential design
decision in this project: the LLM is used *only* to parse rule text into structure,
never to decide a claim's outcome. An LLM-driven decision layer would arguably be
more "flexible" (it could reason about rules it wasn't explicitly told), but it would
be fundamentally un-auditable — you couldn't point to *the* reason a claim was
rejected, only "the model said so." Given that traceability is explicitly called out
as an evaluation criterion, deterministic enforcement was the right tradeoff even
though it means the system can't handle a rule outside its supported grammar without
flagging it for review rather than taking a best guess.

**What was deliberately not built:** authentication/roles, multi-user concurrency
handling beyond SQLite's defaults, a fully general natural-language rule grammar,
rule versioning/rollback, and pagination (the claims table assumes a demo-sized
batch, not a production-sized ledger).

## Limitations

This is a 24-hour assessment MVP, not a production system:

- SQLite and no auth mean it's single-user and not deployment-hardened as-is
- The rule grammar is intentionally constrained; genuinely ambiguous or highly
  compound rules will correctly get flagged `needs_review` rather than parsed
- No retry/backoff around the Anthropic API call — a transient API failure surfaces
  as an error to the user rather than being silently retried
- No rate limiting or cost controls on rule-parsing calls
