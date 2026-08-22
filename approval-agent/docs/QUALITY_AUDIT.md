# Final Quality Audit

Checked against the Supervity brief (Problem 4) and the build prompt's acceptance criteria.

| Requirement | Implemented? | Evidence | Risk |
|---|---|---|---|
| Rules as configuration, not hardcoded logic | Yes | `app/llm_parser.py` parses raw text at runtime; rules stored in SQLite (`Rule` model), editable via UI without a redeploy | Low |
| Batch of sample claims processed | Yes | `seed_data.py` — 8 synthetic claims; `POST /api/run` evaluates all | Low |
| Decision + rationale per claim | Yes | `rules_engine.evaluate_claim` returns `final_action` + `rationale` for every claim, including no-match cases | Low |
| Explain how a non-technical user adds/edits a rule | Yes | UI textarea in `RulesPanel.jsx`; covered explicitly in demo script step 5 and README | Low |
| Rules layer genuinely configurable vs. hardcoded | Yes | No claim-decision logic is field-specific in code; all conditions/thresholds come from parsed rule data | Low |
| Traceability of each decision to a specific rule | Yes | Decision drawer shows input → all matched rules → applied rule → rationale; `applied_rule_id` persisted | Low |
| Edge cases handled | Yes | 5+ implemented and tested: boundary threshold, rule conflict, no match, missing data, `needs_review` rule exclusion | Low |
| 5-minute demo covering stack/architecture, live walkthrough, one tradeoff | Planned | `docs/DEMO_SCRIPT.md` | Low — rehearsal needed |
| Code repository | Yes | This repo | Low |
| README with setup + assumptions | Yes | `README.md` | Low |
| Mock/synthetic data, no real customer data | Yes | `seed_data.py` is fully synthetic | Low |
| Candidate can explain AI-generated code | Pending | `docs/INTERVIEW_DEFENSE.md` prepared; still requires personal rehearsal | Medium — depends on candidate familiarity, not the artifact |
| Ambiguities resolved via stated assumptions | Yes | README "Assumptions" table, 6 documented | Low |
| Partial/scoped solution acceptable if reasoning is clear | N/A — full MVP built | — | — |
| Can the app run from a clean environment? | Yes, verified logic-level | Backend logic (rules engine + LLM validator, 25 tests) verified in this sandbox; `npm install`/`pip install` not executed here (no network access in this environment) — **must be verified once on your machine before recording the demo** | **Medium — see note below** |
| Hardcoded demo responses / fake functionality? | No | All decisions computed live by `rules_engine.py`; only the LLM API call path is unexercised in this sandbox | Low |
| Hidden/undocumented assumptions? | No | All 6 in README | Low |
| Errors handled? | Yes | Empty rule text rejected client + server side; malformed LLM output → `needs_review`, never crashes; API errors surfaced in UI banners | Low |
| Important decisions explainable without reading source? | Yes | Decision drawer is designed exactly for this | Low |
| Core logic testable? | Yes | 25 backend tests, all passing (rules engine + validator) | Low |
| Secrets excluded from source control? | Yes | `.env` gitignored, `.env.example` committed instead | Low |
| Appropriately scoped (not over-engineered)? | Yes | No microservices, no Docker/K8s, no agent framework — single FastAPI service + SQLite + React | Low |

## Known residual risk — must verify before submitting

This sandbox has **no network access**, so `pip install` and `npm install` could not
actually be executed here — only the backend's pure business logic could be installed
around and tested (which is where correctness matters most; this caught a real
precedence bug, see `docs/DEMO_SCRIPT.md` notes). Before recording the demo video, run
literally the commands in the README's Setup section on your own machine, end to end,
from a clean clone, and confirm:

1. `pip install -r backend/requirements.txt` succeeds
2. `uvicorn app.main:app --reload` starts without error and seeds data
3. `npm install && npm run dev` in `frontend/` starts and loads the console
4. Adding a rule live actually round-trips through the real Claude API with your key
5. `pytest -v` and `npm test` both pass in your environment exactly as they did here

This is the single highest-priority remaining action before the 24-hour deadline.
