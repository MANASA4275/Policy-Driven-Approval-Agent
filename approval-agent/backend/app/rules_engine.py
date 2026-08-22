"""
Deterministic rules engine.

This module contains ZERO calls to an LLM. It only ever consumes already
-structured rules (produced once, upstream, by llm_parser.py) and structured
claims, and applies them with plain Python control flow. This is the
"deterministic business enforcement" half of the split required by the
build brief: the LLM interprets language, this module decides outcomes.

Every public function here is a pure function (no DB, no I/O) so it can be
unit tested directly against dict fixtures.
"""
from dataclasses import dataclass, field
from typing import Any, Optional

VALID_ACTIONS = ("approve", "reject", "escalate")
VALID_OPERATORS = ("<", "<=", ">", ">=", "==", "!=", "contains")
SEVERITY = {"approve": 1, "escalate": 2, "reject": 3}  # higher = wins on conflict

NO_MATCH_RATIONALE = "No active rule matched this claim; escalated by default (fail-safe)."


@dataclass
class RuleMatch:
    rule_id: int
    raw_text: str
    action: str
    priority: int


@dataclass
class DecisionResult:
    final_action: str
    applied_rule_id: Optional[int]
    rationale: str
    matched_rules: list = field(default_factory=list)  # list[RuleMatch]
    evidence: dict = field(default_factory=dict)


def _get_field(claim: dict, field_name: str) -> Any:
    return claim.get(field_name)


def condition_matches(condition: dict, claim: dict) -> bool:
    """
    Evaluate a single {field, operator, value} condition against a claim.

    Missing/None claim data is treated as a non-match (fail-safe: a rule
    can't fire on data it can't actually see), never as a wildcard match.
    """
    field_name = condition.get("field")
    operator = condition.get("operator")
    target = condition.get("value")
    actual = _get_field(claim, field_name)

    if actual is None:
        return False
    if operator not in VALID_OPERATORS:
        return False

    try:
        if operator == "contains":
            return str(target).strip().lower() in str(actual).strip().lower()
        if isinstance(target, (int, float)) or isinstance(actual, (int, float)):
            actual_n, target_n = float(actual), float(target)
            if operator == "<":
                return actual_n < target_n
            if operator == "<=":
                return actual_n <= target_n
            if operator == ">":
                return actual_n > target_n
            if operator == ">=":
                return actual_n >= target_n
            if operator == "==":
                return actual_n == target_n
            if operator == "!=":
                return actual_n != target_n
        # string / bool equality fallback
        actual_s, target_s = str(actual).strip().lower(), str(target).strip().lower()
        if operator == "==":
            return actual_s == target_s
        if operator == "!=":
            return actual_s != target_s
    except (TypeError, ValueError):
        return False
    return False


def rule_matches_claim(rule: dict, claim: dict) -> bool:
    """A rule matches a claim only if ALL of its conditions match (AND semantics)."""
    conditions = rule.get("conditions") or []
    if not conditions:
        return False
    return all(condition_matches(c, claim) for c in conditions)


def evaluate_claim(claim: dict, active_rules: list[dict]) -> DecisionResult:
    """
    Evaluate one claim against all active (fully-parsed) rules.

    Precedence policy (documented assumption #2 in README):
      - A claim may match multiple rules. The most restrictive action wins:
        reject > escalate > approve.
      - Among rules sharing the winning action, the one with the lowest
        `priority` number (entered first / explicitly prioritized) is
        recorded as the "applied rule" for the rationale.
      - If no rule matches, the claim escalates by default (fail-safe).
      - Every matching rule is retained in the result so conflicts between
        rules are visible in the UI, not hidden.
    """
    matches: list[RuleMatch] = []
    for rule in active_rules:
        if rule.get("status") != "active":
            continue
        if rule_matches_claim(rule, claim):
            matches.append(
                RuleMatch(
                    rule_id=rule["id"],
                    raw_text=rule["raw_text"],
                    action=rule["action"],
                    priority=rule.get("priority", 100),
                )
            )

    if not matches:
        return DecisionResult(
            final_action="escalate",
            applied_rule_id=None,
            rationale=NO_MATCH_RATIONALE,
            matched_rules=[],
            evidence={k: v for k, v in claim.items() if k != "id"},
        )

    winning_severity = max(SEVERITY[m.action] for m in matches)
    winners = [m for m in matches if SEVERITY[m.action] == winning_severity]
    winners.sort(key=lambda m: m.priority)
    applied = winners[0]

    if len(matches) > 1 and len({m.action for m in matches}) > 1:
        rationale = (
            f'{len(matches)} rules matched with conflicting actions; '
            f'the most restrictive action ("{applied.action}") was applied '
            f'per rule "{applied.raw_text}".'
        )
    else:
        rationale = f'Rule "{applied.raw_text}" applied.'

    return DecisionResult(
        final_action=applied.action,
        applied_rule_id=applied.rule_id,
        rationale=rationale,
        matched_rules=matches,
        evidence={k: v for k, v in claim.items() if k != "id"},
    )
