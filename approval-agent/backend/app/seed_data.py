"""
Synthetic demo data.

Seed rules are inserted with their structured form already attached (as if
parsed and approved in a prior session) so the batch demo is 100% reliable
regardless of live LLM latency/availability. The LIVE LLM call path
(llm_parser.parse_rule_text) is exercised when a user adds a NEW rule
through the UI during the demo - that's the part meant to be shown live.

Claims deliberately cover: a normal case, a boundary case (exact threshold),
an obvious rule-based rejection, a rule conflict (two rules disagree), a
claim with no matching rule at all, and a claim with missing data.
"""
import json
from sqlalchemy.orm import Session
from .models import Rule, Claim

SEED_RULES = [
    {
        "raw_text": "Auto-approve expenses under $500 for Sales",
        "conditions": [
            {"field": "amount", "operator": "<", "value": 500},
            {"field": "department", "operator": "==", "value": "Sales"},
        ],
        "action": "approve",
        "priority": 10,
        "status": "active",
    },
    {
        "raw_text": "Auto-approve expenses under $2000 for Engineering",
        "conditions": [
            {"field": "amount", "operator": "<", "value": 2000},
            {"field": "department", "operator": "==", "value": "Engineering"},
        ],
        "action": "approve",
        "priority": 20,
        "status": "active",
    },
    {
        # Lower priority number than the general $1000 escalate rule below,
        # so when both fire on the same claim, this more specific
        # (higher-threshold) rule is the one recorded as "applied".
        "raw_text": "Escalate any claim above $2000",
        "conditions": [{"field": "amount", "operator": ">", "value": 2000}],
        "action": "escalate",
        "priority": 15,
        "status": "active",
    },
    {
        # Deliberately conflicts with the Engineering approve-under-$2000 rule
        # above for claims between $1000 and $2000 in Engineering - this is
        # the visible "conflicting rules" edge case (see README + rules_engine
        # precedence policy: reject > escalate > approve).
        "raw_text": "Escalate all expenses above $1000 regardless of department",
        "conditions": [{"field": "amount", "operator": ">", "value": 1000}],
        "action": "escalate",
        "priority": 25,
        "status": "active",
    },
    {
        "raw_text": "Reject any claim missing a receipt where the amount is over $100",
        "conditions": [
            {"field": "receipt_attached", "operator": "==", "value": False},
            {"field": "amount", "operator": ">", "value": 100},
        ],
        "action": "reject",
        "priority": 5,
        "status": "active",
    },
    {
        # Intentionally left needs_review: no clear threshold or field mapping.
        # Shown in the UI as a rule the LLM could NOT confidently parse, and
        # therefore is excluded from the active engine - proving the LLM
        # layer cannot silently force a decision.
        "raw_text": "Large or unusual expenses should get extra scrutiny",
        "conditions": [],
        "action": None,
        "priority": 100,
        "status": "needs_review",
    },
]

SEED_CLAIMS = [
    # 1. Normal approve case
    dict(employee="Priya Nair", department="Sales", category="Client Dinner",
         amount=320.00, date="2026-08-01", receipt_attached=True,
         description="Dinner with prospective client, downtown office."),

    # 2. Boundary case: exactly at the $500 threshold (rule uses '<', so 500 does NOT qualify)
    dict(employee="Diego Fuentes", department="Sales", category="Travel",
         amount=500.00, date="2026-08-02", receipt_attached=True,
         description="Flight change fee for client visit."),

    # 3. Clean escalate case
    dict(employee="Wei Zhang", department="Marketing", category="Conference",
         amount=2750.00, date="2026-08-03", receipt_attached=True,
         description="Annual industry conference registration + travel."),

    # 4. Obvious rejection: missing receipt over $100
    dict(employee="Sam Okafor", department="Engineering", category="Equipment",
         amount=340.00, date="2026-08-04", receipt_attached=False,
         description="Replacement laptop charger, receipt lost."),

    # 5. Conflicting rules: Engineering + $1450 hits both "approve under $2000
    #    for Engineering" AND "escalate above $1000" -> escalate should win.
    dict(employee="Anika Desai", department="Engineering", category="Software",
         amount=1450.00, date="2026-08-05", receipt_attached=True,
         description="Annual license for a team profiling tool."),

    # 6. No rule matches at all (department not covered by any rule) -> default escalate
    dict(employee="Tom Whitfield", department="Legal", category="Filing Fees",
         amount=180.00, date="2026-08-06", receipt_attached=True,
         description="Court filing fee for a contract dispute."),

    # 7. Missing/invalid data: no department provided
    dict(employee="Unknown Submitter", department=None, category="Misc",
         amount=75.00, date="2026-08-07", receipt_attached=True,
         description="Uncategorized expense submitted via mobile app."),

    # 8. Small, clean Sales approval well under threshold
    dict(employee="Priya Nair", department="Sales", category="Supplies",
         amount=42.50, date="2026-08-08", receipt_attached=True,
         description="Notebooks and pens for client workshop."),
]


def seed_if_empty(db: Session) -> None:
    if db.query(Rule).count() == 0:
        for r in SEED_RULES:
            db.add(Rule(
                raw_text=r["raw_text"],
                conditions_json=json.dumps(r["conditions"]),
                action=r["action"],
                priority=r["priority"],
                status=r["status"],
                unparsed_reason=None if r["status"] == "active"
                    else "Model could not extract a clear threshold or action from this text.",
            ))
    if db.query(Claim).count() == 0:
        for c in SEED_CLAIMS:
            db.add(Claim(**c))
    db.commit()
