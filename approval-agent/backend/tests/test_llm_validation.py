"""
Tests for llm_parser._validate - the deterministic guard that runs after
every LLM extraction. These tests never call the Anthropic API; they feed
_validate() dicts shaped like what the model could plausibly return
(including malformed/incomplete ones) and assert the guard behaves safely.
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.llm_parser import _validate


def test_valid_extraction_is_activated():
    parsed = {
        "conditions": [{"field": "amount", "operator": "<", "value": 500}],
        "action": "approve",
        "confidence": "high",
        "unparsed_reason": None,
    }
    result = _validate(parsed)
    assert result["status"] == "active"
    assert result["unparsed_reason"] is None

def test_missing_conditions_needs_review():
    parsed = {"conditions": [], "action": "approve", "confidence": "high", "unparsed_reason": None}
    result = _validate(parsed)
    assert result["status"] == "needs_review"
    assert "No conditions" in result["unparsed_reason"]

def test_unsupported_field_needs_review():
    parsed = {
        "conditions": [{"field": "shoe_size", "operator": "<", "value": 10}],
        "action": "approve", "confidence": "high", "unparsed_reason": None,
    }
    result = _validate(parsed)
    assert result["status"] == "needs_review"
    assert "Unsupported field" in result["unparsed_reason"]

def test_unsupported_operator_needs_review():
    parsed = {
        "conditions": [{"field": "amount", "operator": "~=", "value": 500}],
        "action": "approve", "confidence": "high", "unparsed_reason": None,
    }
    result = _validate(parsed)
    assert result["status"] == "needs_review"

def test_missing_action_needs_review():
    parsed = {
        "conditions": [{"field": "amount", "operator": "<", "value": 500}],
        "action": None, "confidence": "high", "unparsed_reason": None,
    }
    result = _validate(parsed)
    assert result["status"] == "needs_review"
    assert "action" in result["unparsed_reason"].lower()

def test_low_model_confidence_forces_needs_review_even_if_schema_valid():
    # Guards against the model being structurally correct but semantically unsure.
    parsed = {
        "conditions": [{"field": "amount", "operator": "<", "value": 500}],
        "action": "approve", "confidence": "low",
        "unparsed_reason": "The rule text was vague about scope.",
    }
    result = _validate(parsed)
    assert result["status"] == "needs_review"
    assert "vague" in result["unparsed_reason"]

def test_never_activates_unsupported_action():
    parsed = {
        "conditions": [{"field": "amount", "operator": "<", "value": 500}],
        "action": "auto_delete", "confidence": "high", "unparsed_reason": None,
    }
    result = _validate(parsed)
    assert result["status"] == "needs_review"
