"""
AI/LLM layer.

Sole responsibility: turn a plain-English rule string into structured
{conditions, action} data. This module NEVER evaluates a claim or produces
an approve/reject/escalate decision for a specific claim - that is the
rules_engine's job. Keeping this boundary hard is what lets the demo show
"here is exactly what the model extracted" as a distinct, inspectable step
before any business decision is made.

If the model's extraction is incomplete or the rule text doesn't fit the
supported grammar (see README > Assumptions #1), the rule is stored with
status="needs_review" and is NEVER activated in the engine.
"""
import json
import os
from anthropic import Anthropic

VALID_FIELDS = ("amount", "department", "category", "receipt_attached", "description")
VALID_OPERATORS = ("<", "<=", ">", ">=", "==", "!=", "contains")
VALID_ACTIONS = ("approve", "reject", "escalate")

SYSTEM_PROMPT = f"""You convert a single plain-English expense-approval rule into strict JSON.

Output ONLY valid JSON, no prose, matching exactly this shape:
{{
  "conditions": [{{"field": "<field>", "operator": "<op>", "value": <string|number|boolean>}}],
  "action": "<action>",
  "confidence": "high" | "low",
  "unparsed_reason": null | "<short reason if you could not confidently extract conditions+action>"
}}

Allowed fields: {", ".join(VALID_FIELDS)}
Allowed operators: {", ".join(VALID_OPERATORS)}
Allowed actions: {", ".join(VALID_ACTIONS)}

Rules:
- "under $X" / "below $X" -> operator "<". "above $X" / "over $X" -> operator ">".
- "for <Department>" -> a condition {{"field": "department", "operator": "==", "value": "<Department>"}}
- "auto-approve" / "approve" -> action "approve". "escalate" / "flag for review" -> action "escalate". "reject" / "deny" -> action "reject".
- If the rule is vague, missing a clear threshold, missing a clear action, or does not map cleanly onto the allowed fields/operators, set confidence "low" and explain briefly in unparsed_reason. Still return your best-effort conditions/action, but a low confidence will keep this rule out of production until a human reviews it.
- Never invent a field, operator, or action outside the allowed lists.
- Return ONLY the JSON object, nothing else.
"""


class RuleParseError(Exception):
    pass


def _client() -> Anthropic:
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuleParseError(
            "ANTHROPIC_API_KEY is not set. Copy backend/.env.example to backend/.env "
            "and add your key."
        )
    return Anthropic(api_key=api_key)


def parse_rule_text(raw_text: str) -> dict:
    """
    Call Claude to extract structured {conditions, action} from `raw_text`.

    Returns a dict:
      {
        "conditions": [...],
        "action": "approve"|"reject"|"escalate"|None,
        "status": "active" | "needs_review",
        "unparsed_reason": str | None,
      }

    This function performs the LLM call AND a deterministic post-validation
    pass (schema/enum checking) - the validation never trusts the model's
    output blindly, matching the "never let an LLM silently override
    explicit business rules" requirement.
    """
    model = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-4-6")
    client = _client()

    response = client.messages.create(
        model=model,
        max_tokens=500,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": raw_text}],
    )
    raw_output = "".join(
        block.text for block in response.content if getattr(block, "type", None) == "text"
    ).strip()

    try:
        parsed = json.loads(raw_output)
    except json.JSONDecodeError:
        return {
            "conditions": [],
            "action": None,
            "status": "needs_review",
            "unparsed_reason": "Model did not return valid JSON.",
        }

    return _validate(parsed)


def _validate(parsed: dict) -> dict:
    """Deterministic validation of the model's extraction. Never trusts blindly."""
    conditions = parsed.get("conditions") or []
    action = parsed.get("action")
    model_confidence = parsed.get("confidence", "low")
    unparsed_reason = parsed.get("unparsed_reason")

    problems = []

    if not conditions:
        problems.append("No conditions were extracted.")
    for c in conditions:
        if c.get("field") not in VALID_FIELDS:
            problems.append(f"Unsupported field: {c.get('field')!r}")
        if c.get("operator") not in VALID_OPERATORS:
            problems.append(f"Unsupported operator: {c.get('operator')!r}")
        if c.get("value") is None:
            problems.append("A condition is missing a value.")

    if action not in VALID_ACTIONS:
        problems.append(f"Unsupported or missing action: {action!r}")

    if model_confidence == "low":
        problems.append(unparsed_reason or "Model reported low confidence.")

    if problems:
        return {
            "conditions": conditions,
            "action": action,
            "status": "needs_review",
            "unparsed_reason": "; ".join(problems),
        }

    return {
        "conditions": conditions,
        "action": action,
        "status": "active",
        "unparsed_reason": None,
    }
