import json
from dotenv import load_dotenv

load_dotenv()  # must run before importing anything that reads os.environ

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from . import models, schemas
from .database import engine, get_db, Base
from .seed_data import seed_if_empty
from .rules_engine import evaluate_claim
from .llm_parser import parse_rule_text, RuleParseError

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Policy-Driven Approval Agent")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # demo-scoped; would be locked down for production
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup():
    db = next(get_db())
    seed_if_empty(db)


def _rule_to_out(r: models.Rule) -> schemas.RuleOut:
    return schemas.RuleOut(
        id=r.id, raw_text=r.raw_text, conditions=r.conditions(),
        action=r.action, status=r.status, unparsed_reason=r.unparsed_reason,
        priority=r.priority,
    )


# ---------- Rules ----------

@app.get("/api/rules", response_model=list[schemas.RuleOut])
def list_rules(db: Session = Depends(get_db)):
    rules = db.query(models.Rule).order_by(models.Rule.priority).all()
    return [_rule_to_out(r) for r in rules]


@app.post("/api/rules", response_model=schemas.RuleOut)
def create_rule(payload: schemas.RuleCreate, db: Session = Depends(get_db)):
    if not payload.raw_text.strip():
        raise HTTPException(400, "Rule text cannot be empty.")
    try:
        parsed = parse_rule_text(payload.raw_text)
    except RuleParseError as e:
        raise HTTPException(503, str(e))

    rule = models.Rule(
        raw_text=payload.raw_text,
        conditions_json=json.dumps(parsed["conditions"]),
        action=parsed["action"],
        status=parsed["status"],
        unparsed_reason=parsed["unparsed_reason"],
        priority=payload.priority or 100,
    )
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return _rule_to_out(rule)


@app.put("/api/rules/{rule_id}", response_model=schemas.RuleOut)
def edit_rule(rule_id: int, payload: schemas.RuleCreate, db: Session = Depends(get_db)):
    rule = db.query(models.Rule).get(rule_id)
    if not rule:
        raise HTTPException(404, "Rule not found.")
    try:
        parsed = parse_rule_text(payload.raw_text)
    except RuleParseError as e:
        raise HTTPException(503, str(e))

    rule.raw_text = payload.raw_text
    rule.conditions_json = json.dumps(parsed["conditions"])
    rule.action = parsed["action"]
    rule.status = parsed["status"]
    rule.unparsed_reason = parsed["unparsed_reason"]
    if payload.priority is not None:
        rule.priority = payload.priority
    db.commit()
    db.refresh(rule)
    return _rule_to_out(rule)


@app.delete("/api/rules/{rule_id}")
def delete_rule(rule_id: int, db: Session = Depends(get_db)):
    rule = db.query(models.Rule).get(rule_id)
    if not rule:
        raise HTTPException(404, "Rule not found.")
    db.delete(rule)
    db.commit()
    return {"ok": True}


# ---------- Claims + decisions ----------

@app.get("/api/claims", response_model=list[schemas.ClaimWithDecisionOut])
def list_claims(db: Session = Depends(get_db)):
    claims = db.query(models.Claim).all()
    out = []
    for c in claims:
        latest = (
            db.query(models.Decision)
            .filter(models.Decision.claim_id == c.id)
            .order_by(models.Decision.id.desc())
            .first()
        )
        decision_out = None
        if latest:
            decision_out = schemas.DecisionOut(
                id=latest.id, claim_id=latest.claim_id,
                final_action=latest.final_action,
                applied_rule_id=latest.applied_rule_id,
                rationale=latest.rationale,
                matched_rules=latest.matched_rules(),
                evidence=latest.evidence(),
            )
        out.append(schemas.ClaimWithDecisionOut(claim=schemas.ClaimOut.model_validate(c), decision=decision_out))
    return out


@app.post("/api/run", response_model=list[schemas.ClaimWithDecisionOut])
def run_batch(db: Session = Depends(get_db)):
    """Evaluate every claim against all currently active rules and persist decisions."""
    active_rules = [
        {
            "id": r.id, "raw_text": r.raw_text, "conditions": r.conditions(),
            "action": r.action, "status": r.status, "priority": r.priority,
        }
        for r in db.query(models.Rule).filter(models.Rule.status == "active").all()
    ]
    claims = db.query(models.Claim).all()

    results = []
    for c in claims:
        claim_dict = {
            "id": c.id, "amount": c.amount, "department": c.department,
            "category": c.category, "receipt_attached": c.receipt_attached,
            "description": c.description, "employee": c.employee, "date": c.date,
        }
        result = evaluate_claim(claim_dict, active_rules)

        decision = models.Decision(
            claim_id=c.id,
            final_action=result.final_action,
            applied_rule_id=result.applied_rule_id,
            rationale=result.rationale,
            matched_rules_json=json.dumps([m.__dict__ for m in result.matched_rules]),
            evidence_json=json.dumps(result.evidence),
        )
        db.add(decision)
        db.commit()
        db.refresh(decision)

        results.append(schemas.ClaimWithDecisionOut(
            claim=schemas.ClaimOut.model_validate(c),
            decision=schemas.DecisionOut(
                id=decision.id, claim_id=decision.claim_id,
                final_action=decision.final_action,
                applied_rule_id=decision.applied_rule_id,
                rationale=decision.rationale,
                matched_rules=decision.matched_rules(),
                evidence=decision.evidence(),
            ),
        ))
    return results


@app.get("/api/audit", response_model=list[schemas.DecisionOut])
def audit_trail(db: Session = Depends(get_db)):
    decisions = db.query(models.Decision).order_by(models.Decision.id).all()
    return [
        schemas.DecisionOut(
            id=d.id, claim_id=d.claim_id, final_action=d.final_action,
            applied_rule_id=d.applied_rule_id, rationale=d.rationale,
            matched_rules=d.matched_rules(), evidence=d.evidence(),
        )
        for d in decisions
    ]


@app.get("/api/health")
def health():
    return {"status": "ok"}
