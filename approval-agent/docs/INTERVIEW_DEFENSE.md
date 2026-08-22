# Interview Defense Document

Anticipated follow-up questions and reasoned answers, organized by the categories
the build prompt specifies. Answers explain *why*, not just *what*.

---

## Architecture questions

**1. Why a single FastAPI service instead of separate services for parsing and
evaluation?**
Because they don't need independent scaling, deployment, or failure domains at this
size — splitting them would add network hops and deployment complexity for zero
functional benefit. The separation that actually matters (LLM interpretation vs.
deterministic enforcement) is enforced at the *module* level instead, which gets the
same auditability without the operational cost.

**2. Why SQLite instead of Postgres?**
Zero setup for a single-reviewer, 24-hour-scoped demo that has to run from a clean
environment. If this went to production with concurrent reviewers, Postgres would be
the first thing I'd swap in — SQLAlchemy's already doing the abstraction, so it's a
connection-string change, not a rewrite.

**3. Walk me through what happens when I click "Run batch."**
Frontend calls `POST /api/run`. Backend loads all `active` rules and every claim,
converts each claim to a plain dict, and calls `rules_engine.evaluate_claim` — a pure
function with no DB or LLM access — which returns a decision, a rationale, and the
full list of matched rules. That result is persisted as a `Decision` row and returned
to the frontend, which re-renders the table.

**4. Why is the LLM parsing layer only invoked when a rule is created/edited, not on
every batch run?**
Rule text doesn't change between runs, so re-parsing it every time would be wasted
latency and API cost for an identical result. Parsing happens once, at write time;
evaluation reads the already-structured rule from storage every time after that.

**5. What's the actual data flow when a rule conflicts with another?**
Both rules are evaluated independently against the claim (`rule_matches_claim`);
if both match, `evaluate_claim` takes the highest-severity action among all matches
(reject > escalate > approve) and, among ties, the rule with the lower `priority`
number. All matches are retained and shown in the UI — the "losing" rule isn't
discarded, just not the one whose text is quoted in the rationale.

**6. Why does the frontend proxy `/api` instead of calling the backend directly?**
Avoids CORS friction in local dev and keeps the frontend code portable — it never
needs to know the backend's actual host/port, which also simplifies containerizing
both behind one reverse proxy later if needed.

**7. What would you change if this needed to support 10,000 claims per batch?**
Paginate the claims table (currently unbounded on purpose, since the demo dataset is
8 rows), move batch evaluation to a background job with a job-status endpoint instead
of a synchronous request, and add an index on `Claim` fields the rules commonly filter
on. The rules engine itself doesn't need to change — it's already O(rules × claims)
with no I/O per comparison.

**8. Why is `Rule.conditions_json` a JSON blob instead of a normalized conditions
table?**
Conditions are read as a whole unit every time (never queried individually across
rules), so normalizing them would add joins with no query benefit. If I needed to,
e.g., "find all rules referencing department X" as a first-class query, I'd normalize
at that point — YAGNI otherwise.

**9. How does the frontend know a decision hasn't been computed yet?**
`GET /api/claims` returns `decision: null` for any claim without a persisted
`Decision` row (i.e., before the first batch run); the UI renders a distinct
"Not yet run" badge rather than treating that as an error state.

**10. Why keep raw rule text and structured conditions both in the database instead
of discarding the raw text after parsing?**
Two reasons: (1) if a user edits a rule, showing them their own original phrasing
next to the parsed interpretation lets them catch a misparse immediately; (2) it's
the audit record of what the LLM was actually asked to interpret — deleting it would
break the "what input did the model receive" link the traceability requirement asks
for.

---

## AI/LLM questions

**1. Why use an LLM at all instead of a regex/keyword parser for the rule text?**
Because rule phrasing varies ("under $500" vs. "below 500 dollars" vs. "less than
$500") in ways that are painful to enumerate exhaustively with regex, but trivial for
an LLM with a constrained target schema. It's a genuinely good fit for LLM strengths:
flexible input, rigid, checkable output.

**2. Why *not* use an LLM to make the approve/reject/escalate decision directly?**
Because that decision needs to be auditable to a specific rule, and an LLM's
reasoning for a specific claim isn't guaranteed to be stable, reproducible, or
traceable to an exact business rule across repeated runs. A finance reviewer needs to
be able to say "this was rejected *because of rule X*," not "the model decided to
reject it." Determinism is a requirement here, not a nice-to-have.

**3. How do you prevent hallucination in the rule-parsing step?**
Two layers: the system prompt constrains the model to a fixed vocabulary of fields,
operators, and actions and instructs it to report low confidence rather than guess;
then `llm_parser._validate` independently re-checks every field/operator/action
against that same fixed vocabulary in plain Python, with zero trust in the model's
self-report. A hallucinated field name is caught by the validator even if the model
was "confident."

**4. What happens if the model returns malformed JSON?**
`parse_rule_text` catches `JSONDecodeError` and returns a `needs_review` result with
an explicit reason rather than letting the exception propagate or silently activating
a broken rule.

**5. How is the model's output grounded?**
It isn't grounded in external documents (this problem doesn't involve retrieval) —
"grounding" here means the *output schema* is grounded to a fixed, code-defined
vocabulary rather than free text, and every extraction is checked against that
vocabulary before it can affect any real decision.

**6. How is confidence handled?**
The model self-reports `confidence: high|low` in the prompt contract. Low confidence
forces `needs_review` regardless of whether the extraction otherwise looks
structurally valid — a schema-valid-but-uncertain extraction is treated the same as
an invalid one, because "the JSON parsed" isn't the same as "the interpretation is
right."

**7. What's your evaluation strategy for the rule parser beyond the unit tests you
wrote?**
The unit tests (`test_llm_validation.py`) cover the deterministic validator
exhaustively since that's fully testable without API calls. The LLM call itself isn't
unit-tested (would require live API calls or extensive mocking of prompt/response
pairs); in a real deployment I'd build a small labeled set of rule phrasings with
expected structured output and run it as a regression eval whenever the prompt
changes.

**8. What's the failure mode if the Anthropic API is down?**
`RuleParseError` is raised with a clear message and surfaced to the user as a 503
with a specific error banner in the UI — rule creation fails loudly and immediately
rather than silently succeeding with bad data or hanging.

**9. What's the cost/latency profile of this design?**
One Claude call per rule *creation or edit* — not per claim, not per batch run. For a
realistic policy set (tens of rules, changed occasionally), this is a small, bounded
cost. Claim evaluation itself is free of LLM cost entirely, which matters a lot at
batch scale.

**10. Could you swap the LLM provider?**
Yes with moderate effort — `llm_parser.py` is the only file that imports the
Anthropic SDK, and the interface it exposes (`parse_rule_text(text) -> structured
dict`) doesn't leak any Anthropic-specific types to the rest of the app. Swapping
providers means rewriting the inside of that one function.

---

## Engineering questions

**1. How would this scale to many concurrent users?**
SQLite is the first limiter — it's fine for a single demo user but not for concurrent
writes at scale. I'd move to Postgres, add connection pooling, and make the batch-run
endpoint async/job-based rather than a blocking request. The rules engine's pure-
function design doesn't need to change at all.

**2. What's your approach to security here?**
Honestly, minimal for this scope — no auth, CORS wide open, meant explicitly for
local demo use, and the README says so. In a real version: API auth, per-tenant rule
isolation, and secrets handled via a proper secrets manager instead of a `.env` file.

**3. How is input validated?**
Empty rule text is rejected client- and server-side. Claim data is typed via
SQLAlchemy columns; the rules engine treats any missing/null claim field as a
non-match rather than raising, so partial or malformed claim data degrades safely
instead of crashing a batch run.

**4. How do you handle a partial failure mid-batch (e.g., one claim's evaluation
throws)?**
Currently each claim's decision is written and committed individually inside the
loop, so one exception wouldn't roll back prior successful decisions — though it
would halt the remaining loop, which I'd fix with a per-claim try/except and an error
field on the decision before this went further than a demo.

**5. What's your test strategy, and why those specific tests?**
Prioritized the two places where a bug would silently produce a wrong business
decision: the rules engine's precedence logic (18 tests) and the LLM output
validator (7 tests) — both are pure functions, so they're fast and don't need
mocking. I deliberately didn't write exhaustive API-route or React-component
tests; a handful of UI tests cover the empty/loaded states, which is where UI bugs
are most likely and cheapest to catch.

**6. Did any of your tests actually catch a bug?**
Yes — while writing the conflicting-rules test, I asserted the wrong rule would "win"
a tie between two escalate rules and the test failed against my own seed data's
priority ordering. That's a real example of the precedence policy being
under-specified in my head before the test forced me to make it explicit and fix the
seed priorities to match the intended semantics.

**7. How would you add observability here?**
Structured logging around rule-parse outcomes (active vs. needs_review, with reason)
and batch-run summaries (counts per final_action) would be the first additions —
those are the two places a silent regression would be most consequential and least
visible without logs.

**8. How do you handle a rule edit affecting past decisions?**
It doesn't retroactively touch them — `Decision` rows are immutable historical
records tied to the rule state at the time of the run. Editing a rule only affects
future `POST /api/run` calls. This is a deliberate audit-trail choice, not an
oversight.

**9. What would you containerize, and how?**
Two containers — FastAPI+SQLite (with a volume for the DB file) and the Vite build
served statically — behind a single reverse proxy. Didn't do this for the assessment
because it adds Docker setup risk/time for zero evaluated benefit at this scale.

**10. How would you deploy this for real?**
Backend on a small managed container platform with Postgres instead of SQLite,
frontend as a static build behind a CDN, secrets in a managed secret store, and the
Anthropic API key scoped to a server-side-only service account — never exposed to the
frontend.

---

## FDE/business questions

**1. How did you resolve ambiguity in the brief instead of asking for clarification?**
The brief explicitly instructs stating assumptions rather than asking, so I did that
for six real ambiguities (rule precedence, no-match behavior, data format,
persistence, auth scope, and parser expressiveness) — all documented in the README
with the reasoning behind each choice, so a reviewer can disagree with a specific
assumption rather than the project being opaque about having made one.

**2. Why Problem 4 over the other nine?**
Scored it against the full field on completion probability, technical depth,
demonstrability, FDE-judgment signal, AI value-add, synthetic-data ease, testability,
infra risk, and traceability fit. It won primarily on infra risk (no OCR/RAG/multi-
agent orchestration to get wrong in 24 hours) and because "traceable decisions from
configurable rules" is the native shape of the problem, not a stretch to satisfy.

**3. How would you gather real requirements for this from an actual client?**
I'd want real examples of their current approval policy (even informal ones — Slack
threads, spreadsheets), a handful of edge cases that have actually bitten them before,
and who "owns" rule changes today, since that person is the actual user of the rules
panel, not necessarily the person requesting the project.

**4. What would you prioritize differently if you had a week instead of 24 hours?**
Rule versioning/rollback (so a bad rule edit can be reverted without reconstructing
it from memory), a richer rule grammar (compound conditions with AND/OR, not just
implicit AND), and real authentication — those are the three things a real deployment
couldn't ship without that I explicitly scoped out here.

**5. How would you convince a skeptical client to trust an LLM-assisted system for
financial approvals?**
By showing them exactly this separation: the LLM never makes a financial decision,
it only translates their own words into a form the deterministic engine can check —
and every decision can be traced back to a specific rule they wrote, not a model's
judgment call. That's the pitch, and it's also just true of the architecture.

**6. What's the human-in-the-loop story here?**
Escalation *is* the human-in-the-loop mechanism — any claim the rules don't
confidently resolve routes to a human by design (default-escalate on no match,
`needs_review` rules never go live unsupervised). The system is designed to fail
toward a human, not around one.

**7. How would you handle a client who wants a rule the system's grammar can't
express?**
Surface it as `needs_review` with the specific reason, rather than forcing a bad
parse — then that becomes a concrete conversation with the client about either
rephrasing the rule or, if it's a recurring pattern, extending the supported grammar
(e.g., adding a new field or operator) as a scoped follow-up.

**8. What's the operational workflow for a rule change in production?**
Today: edit in the panel, see the re-parsed structure immediately, and it takes
effect on the next batch run — no deploy, no engineer involved for the common case.
For anything the parser can't handle, it'd escalate to an engineer to extend the
grammar, which is a rare path, not the common one.

**9. How do you decide what to cut when the deadline is fixed?**
Cut things that don't change what's being evaluated: auth, deployment
infrastructure, and grammar generality all got cut because none of them affect
whether the core ask — configurable rules with traceable decisions — actually works.
I kept everything that's on the critical path to demonstrating that.

**10. What tradeoff would you explain to Supervity in the actual 1-minute demo
segment, and why that one over the others available?**
The deterministic-vs-LLM decision-making tradeoff, because it's the single design
choice most directly tied to what the brief says it's evaluating (traceability), and
it's a tradeoff with a real cost (less flexible on novel rule phrasing) rather than a
free win — which makes it a genuine tradeoff to defend, not a humble-brag.
