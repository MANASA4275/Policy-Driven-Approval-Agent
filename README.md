<div align="center">

# Policy-Driven Approval Agent

**Plain-English business rules → traceable, auditable expense-approval decisions.**

Built for the Supervity Forward Deployed Engineer technical screening — Problem 4.

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![SQLite](https://img.shields.io/badge/SQLite-file--based-003B57?logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![Claude](https://img.shields.io/badge/LLM-Claude-D97757)](https://www.anthropic.com/)
[![Tests](https://img.shields.io/badge/backend%20tests-25%20passing-brightgreen)](#run-tests)

</div>

---

## Table of contents

- [Overview](#overview)
- [Why this problem](#why-this-problem)
- [Architecture](#architecture)
- [Tech stack](#tech-stack)
- [Features](#features)
- [Project structure](#project-structure)
- [Setup](#setup)
- [Run tests](#run-tests)
- [Demo flow](#demo-flow)
- [Assumptions](#assumptions)
- [Design tradeoffs](#design-tradeoffs)
- [Limitations](#limitations)

---

## Overview

Approval policies change constantly — *"auto-approve expenses under $500 for
Sales," "escalate anything above $2,000"* — but they're usually locked inside code
or spreadsheets that only an engineer can safely touch. This project removes that
bottleneck.

It's a working prototype of an expense-approval agent that takes **plain-English
business rules** as live, editable configuration, applies them to a batch of
synthetic expense claims, and produces an **Approve / Reject / Escalate** decision
per claim — with a rationale a non-technical reviewer can read and trust without
ever opening the source code.

## Why this problem

Ten problem statements were available in the assessment brief. This one was
selected after scoring all ten against completion probability, technical depth,
demonstrability, FDE-judgment signal, AI value-add, and infrastructure risk. It won
primarily because:

- **Lowest infrastructure risk** — no OCR, no RAG/vector pipeline, no multi-agent
  orchestration to get wrong in a 24-hour window
- **Native fit for traceability** — "explain exactly which rule caused this
  decision" isn't a stretch requirement here, it's the whole point of the problem
- **Cleanly demonstrable** — a batch of claims resolving live, each with a visible
  rule trace, is reliable to show on camera

## Architecture

```
React (Vite + Tailwind)  →  FastAPI backend  →  SQLite
                                 │
                     ┌───────────┴────────────┐
                     │                         │
              AI / LLM layer           Deterministic rules engine
        (parses plain-English         (evaluates claims, resolves
         rule text → structured        conflicts, produces decisions
         conditions + action)          — zero LLM calls, pure functions)
```

The backend is deliberately split into two modules with a hard boundary between
them:

- **`app/llm_parser.py`** — the *only* place Claude is called. Its sole job is
  turning rule text into structured `{conditions, action}` data. It never sees a
  claim and never decides an outcome.
- **`app/rules_engine.py`** — plain, deterministic Python. It's the only thing
  that ever produces an Approve/Reject/Escalate decision, and it never calls an
  LLM.

Every LLM extraction also passes through a deterministic validator
(`llm_parser._validate`) before a rule can go live. If the model returns anything
outside the supported schema — an unknown field, a missing action, low
self-reported confidence — the rule is stored as `needs_review` and excluded from
the engine until a human fixes the wording. Visible in the UI, never silently
dropped, and never silently applied.

## Tech stack

| Layer | Choice | Why |
|---|---|---|
| Frontend | React + Vite + Tailwind | Fast local dev, no build complexity, easy to explain line-by-line in a follow-up interview |
| Backend | Python + FastAPI | Async-ready, auto-generated OpenAPI docs at `/docs`, pairs naturally with `pytest` for the business-logic tests that matter most here |
| Database | SQLite | Zero external setup — the whole app runs from a clean environment with one command |
| LLM | Anthropic Claude (`claude-sonnet-4-6`) | Strong instruction-following for constrained structured-extraction tasks |
| Testing | Pytest (backend logic) + Vitest/Testing Library (key UI states) | Rules-engine correctness is the highest-value thing to test; UI tests stay minimal on purpose |

## Features

- ✅ Add / edit / delete plain-English rules through the UI — each parsed live by
  Claude into structured `{conditions, action}`, shown in both raw and structured
  form
- ✅ Deterministic rules engine with an explicit conflict-resolution policy
  (`reject` > `escalate` > `approve` — see [Assumptions](#assumptions))
- ✅ One-click batch run across all synthetic claims, decisions persisted to SQLite
- ✅ Per-claim decision drawer showing the full trace: **input → rules evaluated →
  evidence compared → decision & rationale** — every matching rule shown, not just
  the winner
- ✅ Rules that fail LLM parsing are visibly flagged `needs_review` and never
  silently applied
- ✅ Synthetic dataset covering normal, boundary, conflicting-rule, no-match, and
  missing-data cases
- ✅ 25 backend unit tests covering the rules engine and the LLM-output validator

## Project structure

```
approval-agent/
├── backend/
│   ├── app/
│   │   ├── main.py          # FastAPI routes
│   │   ├── rules_engine.py  # deterministic decision logic — zero LLM calls
│   │   ├── llm_parser.py    # LLM layer + deterministic post-validation
│   │   ├── models.py        # SQLAlchemy ORM models
│   │   ├── schemas.py       # Pydantic request/response schemas
│   │   ├── seed_data.py     # synthetic rules + claims
│   │   └── database.py      # SQLite engine/session setup
│   └── tests/                # 25 tests — rules engine + LLM validator
├── frontend/
│   └── src/
│       ├── App.jsx
│       ├── api.js
│       └── components/       # RulesPanel, ClaimsTable, ClaimDetailDrawer, StatusBadge
└── docs/
    ├── DEMO_SCRIPT.md         # 5-minute demo script
    ├── QUALITY_AUDIT.md       # requirements-vs-implementation audit
    └── INTERVIEW_DEFENSE.md   # anticipated Q&A across architecture/AI/engineering/FDE
```

## Setup

Requires **Python 3.11+** and **Node 18+**, plus an [Anthropic API key](https://console.anthropic.com/).

### Backend

```bash
cd backend
python3 -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# open .env and set ANTHROPIC_API_KEY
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
proxies `/api` requests to the backend on port 8000.

## Run tests

```bash
# backend — 25 tests covering the rules engine and LLM-output validator
./run_tests.sh
# or directly:
cd backend && pytest -v

# frontend — key UI-state tests
cd frontend && npm test
```

## Demo flow

1. Open the console — rules panel on the left (pre-seeded), claims table on the
   right (all `pending`)
2. Click **Run batch against active rules** — decisions populate live
3. Open the **Engineering / $1,450** claim — the conflicting-rules edge case: two
   rules match with different actions; the drawer shows both, plus which one won
   and why
4. Open the claim with a **missing department** — shows the fail-safe default
   (escalate, no rule can safely match) rather than a crash or a guess
5. Add a **new rule live** in the left panel (e.g. *"Reject travel expenses over
   $3,000 without a receipt"*) — the one moment the real LLM call happens on
   camera; watch the structured extraction come back
6. Re-run the batch to show the new rule taking effect immediately, no redeploy

## Assumptions

| # | Ambiguity | Assumption made | Why |
|---|---|---|---|
| 1 | How expressive must plain-English rule parsing be? | Rules follow a constrained pattern (`[condition(s)] → [action] [scope]`) over a fixed field/operator/action vocabulary; anything outside that is flagged `needs_review` rather than guessed | A fully general NLP rule engine isn't reliably achievable in 24 hours, and would be the "over-engineered" trap the assessment warns against |
| 2 | Precedence when multiple rules match one claim | Most restrictive action wins: `reject` > `escalate` > `approve`. All matching rules are shown, not just the winner | Conservative-by-default is a defensible real-world policy, and hiding a conflict would undermine the traceability the brief evaluates |
| 3 | What happens when no rule matches | Default to `escalate`, never silent auto-approval | Fail-safe default — an unhandled case reaching a human is lower-risk than one going unnoticed |
| 4 | Claim / rule data format | JSON/CSV-shaped synthetic data, seeded on first run | Matches the brief's explicit call for mock/synthetic data, no real integrations |
| 5 | Persistence | SQLite, file-based, zero setup | The app must run from a clean environment on a 24-hour clock — a hosted DB adds risk for no evaluated benefit |
| 6 | Auth / multi-tenancy | Out of scope; single implicit reviewer role | Not part of what the brief evaluates; would burn build hours on a non-scored dimension |

## Design tradeoffs

**Deterministic engine vs. LLM-driven decisions.** The most consequential design
decision in this project: the LLM is used *only* to parse rule text into
structure, never to decide a claim's outcome. An LLM-driven decision layer would
arguably be more flexible — it could reason about rules it wasn't explicitly told
— but it would be fundamentally un-auditable: you couldn't point to *the* reason a
claim was rejected, only "the model said so." Since traceability is explicitly
called out as an evaluation criterion, deterministic enforcement was the right
tradeoff, even though it means a rule outside the supported grammar gets flagged
for human review rather than a best-effort guess.

**Deliberately not built:** authentication/roles, multi-user concurrency handling
beyond SQLite's defaults, a fully general natural-language rule grammar, rule
versioning/rollback, and pagination (the claims table assumes a demo-sized batch,
not a production-sized ledger).

## Limitations

This is a 24-hour assessment MVP, not a production system:

- SQLite and no auth mean it's single-user and not deployment-hardened as-is
- The rule grammar is intentionally constrained; genuinely ambiguous or highly
  compound rules correctly get flagged `needs_review` rather than parsed
- No retry/backoff around the Anthropic API call — a transient failure surfaces as
  an error to the user rather than being silently retried
- No rate limiting or cost controls on rule-parsing calls

---

<div align="center">
<sub>Built as a technical screening submission. Not production-hardened — see Limitations above.</sub>
</div>
