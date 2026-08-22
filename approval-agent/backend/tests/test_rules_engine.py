"""
Tests for the deterministic rules engine.

These tests use plain dict fixtures - no DB, no LLM, no FastAPI test
client - because rules_engine.py is pure Python by design. This is the
core business logic the assessment brief asks to prioritize testing.
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.rules_engine import (
    condition_matches, rule_matches_claim, evaluate_claim, NO_MATCH_RATIONALE,
)

APPROVE_SALES_UNDER_500 = {
    "id": 1, "raw_text": "Auto-approve expenses under $500 for Sales",
    "status": "active", "priority": 10, "action": "approve",
    "conditions": [
        {"field": "amount", "operator": "<", "value": 500},
        {"field": "department", "operator": "==", "value": "Sales"},
    ],
}
ESCALATE_ABOVE_2000 = {
    # Lower priority number than ESCALATE_ABOVE_1000_ANY_DEPT so it wins
    # when both fire on the same claim (more specific threshold wins ties).
    "id": 2, "raw_text": "Escalate any claim above $2000",
    "status": "active", "priority": 15, "action": "escalate",
    "conditions": [{"field": "amount", "operator": ">", "value": 2000}],
}
APPROVE_ENGINEERING_UNDER_2000 = {
    "id": 3, "raw_text": "Auto-approve expenses under $2000 for Engineering",
    "status": "active", "priority": 20, "action": "approve",
    "conditions": [
        {"field": "amount", "operator": "<", "value": 2000},
        {"field": "department", "operator": "==", "value": "Engineering"},
    ],
}
ESCALATE_ABOVE_1000_ANY_DEPT = {
    "id": 4, "raw_text": "Escalate all expenses above $1000",
    "status": "active", "priority": 25, "action": "escalate",
    "conditions": [{"field": "amount", "operator": ">", "value": 1000}],
}
REJECT_NO_RECEIPT_OVER_100 = {
    "id": 5, "raw_text": "Reject claims missing a receipt where amount is over $100",
    "status": "active", "priority": 5, "action": "reject",
    "conditions": [
        {"field": "receipt_attached", "operator": "==", "value": False},
        {"field": "amount", "operator": ">", "value": 100},
    ],
}

ALL_RULES = [
    APPROVE_SALES_UNDER_500, ESCALATE_ABOVE_2000,
    APPROVE_ENGINEERING_UNDER_2000, ESCALATE_ABOVE_1000_ANY_DEPT,
    REJECT_NO_RECEIPT_OVER_100,
]


# ---------- condition_matches: operator coverage ----------

def test_numeric_less_than():
    assert condition_matches({"field": "amount", "operator": "<", "value": 500}, {"amount": 320}) is True

def test_numeric_less_than_boundary_excluded():
    # Boundary case: exactly 500 should NOT satisfy "< 500"
    assert condition_matches({"field": "amount", "operator": "<", "value": 500}, {"amount": 500}) is False

def test_numeric_greater_than():
    assert condition_matches({"field": "amount", "operator": ">", "value": 1000}, {"amount": 1450}) is True

def test_string_equality_case_insensitive():
    assert condition_matches({"field": "department", "operator": "==", "value": "sales"}, {"department": "Sales"}) is True

def test_bool_equality():
    assert condition_matches({"field": "receipt_attached", "operator": "==", "value": False}, {"receipt_attached": False}) is True

def test_missing_field_never_matches():
    # Fail-safe: a rule can't fire on data it can't see.
    assert condition_matches({"field": "department", "operator": "==", "value": "Sales"}, {"department": None}) is False

def test_contains_operator():
    assert condition_matches({"field": "description", "operator": "contains", "value": "conference"},
                              {"description": "Annual industry Conference registration"}) is True


# ---------- rule_matches_claim ----------

def test_rule_requires_all_conditions():
    claim = {"amount": 320, "department": "Marketing"}  # amount ok, dept wrong
    assert rule_matches_claim(APPROVE_SALES_UNDER_500, claim) is False

def test_rule_matches_when_all_conditions_true():
    claim = {"amount": 320, "department": "Sales"}
    assert rule_matches_claim(APPROVE_SALES_UNDER_500, claim) is True

def test_rule_with_no_conditions_never_matches():
    empty_rule = {"conditions": []}
    assert rule_matches_claim(empty_rule, {"amount": 1}) is False


# ---------- evaluate_claim: end-to-end decision + precedence ----------

def test_normal_approve_case():
    claim = {"amount": 320, "department": "Sales", "receipt_attached": True}
    result = evaluate_claim(claim, ALL_RULES)
    assert result.final_action == "approve"
    assert result.applied_rule_id == APPROVE_SALES_UNDER_500["id"]

def test_boundary_case_exact_threshold_does_not_auto_approve():
    # $500 is not < $500, and no other rule fires -> fail-safe default escalate
    claim = {"amount": 500, "department": "Sales", "receipt_attached": True}
    result = evaluate_claim(claim, ALL_RULES)
    assert result.final_action == "escalate"
    assert result.applied_rule_id is None
    assert result.rationale == NO_MATCH_RATIONALE

def test_clean_escalate_case():
    claim = {"amount": 2750, "department": "Marketing", "receipt_attached": True}
    result = evaluate_claim(claim, ALL_RULES)
    assert result.final_action == "escalate"
    assert result.applied_rule_id == ESCALATE_ABOVE_2000["id"]

def test_reject_rule_wins_over_potential_approve():
    # missing receipt, amount > 100 -> reject rule fires; no approve rule
    # would apply anyway since department isn't Sales/Engineering, but this
    # asserts reject fires correctly on its own.
    claim = {"amount": 340, "department": "Engineering", "receipt_attached": False}
    result = evaluate_claim(claim, ALL_RULES)
    assert result.final_action == "reject"
    assert result.applied_rule_id == REJECT_NO_RECEIPT_OVER_100["id"]

def test_conflicting_rules_most_restrictive_wins():
    # Engineering + $1450 matches BOTH "approve under $2000 for Engineering"
    # AND "escalate above $1000" -> escalate (more restrictive) must win.
    claim = {"amount": 1450, "department": "Engineering", "receipt_attached": True}
    result = evaluate_claim(claim, ALL_RULES)
    assert result.final_action == "escalate"
    assert result.applied_rule_id == ESCALATE_ABOVE_1000_ANY_DEPT["id"]
    matched_ids = {m.rule_id for m in result.matched_rules}
    assert APPROVE_ENGINEERING_UNDER_2000["id"] in matched_ids
    assert ESCALATE_ABOVE_1000_ANY_DEPT["id"] in matched_ids

def test_no_matching_rule_defaults_to_escalate():
    claim = {"amount": 180, "department": "Legal", "receipt_attached": True}
    result = evaluate_claim(claim, ALL_RULES)
    assert result.final_action == "escalate"
    assert result.applied_rule_id is None
    assert result.matched_rules == []

def test_missing_department_data_does_not_crash_and_fails_safe():
    claim = {"amount": 75, "department": None, "receipt_attached": True}
    result = evaluate_claim(claim, ALL_RULES)
    assert result.final_action == "escalate"  # no department-scoped rule can fire

def test_inactive_rule_is_never_applied():
    inactive = dict(APPROVE_SALES_UNDER_500, status="needs_review")
    claim = {"amount": 320, "department": "Sales", "receipt_attached": True}
    result = evaluate_claim(claim, [inactive])
    assert result.final_action == "escalate"
    assert result.applied_rule_id is None
