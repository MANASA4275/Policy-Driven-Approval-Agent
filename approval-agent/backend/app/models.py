"""
ORM models.

Design note: `Rule.raw_text` (what the human typed) and `Rule.conditions_json`
/ `Rule.action` (what the LLM extracted) are stored side by side and both
surfaced in the UI. This is the "AI/LLM layer" input+output visible for
inspection, kept separate from the deterministic engine that actually
evaluates claims (see rules_engine.py).
"""
import datetime
import json
from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text
)
from sqlalchemy.orm import relationship
from .database import Base


class Rule(Base):
    __tablename__ = "rules"

    id = Column(Integer, primary_key=True, index=True)
    raw_text = Column(Text, nullable=False)

    # Structured extraction produced by the LLM layer.
    # conditions_json: JSON string of list[{field, operator, value}]
    conditions_json = Column(Text, nullable=True)
    action = Column(String, nullable=True)  # approve | reject | escalate

    # "active"  -> fully parsed, used by the rules engine
    # "needs_review" -> extraction incomplete/ambiguous, NOT applied to claims
    status = Column(String, nullable=False, default="needs_review")
    unparsed_reason = Column(Text, nullable=True)

    priority = Column(Integer, nullable=False, default=100)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    def conditions(self):
        return json.loads(self.conditions_json) if self.conditions_json else []


class Claim(Base):
    __tablename__ = "claims"

    id = Column(Integer, primary_key=True, index=True)
    employee = Column(String, nullable=False)
    department = Column(String, nullable=True)
    category = Column(String, nullable=True)
    amount = Column(Float, nullable=True)
    date = Column(String, nullable=True)
    receipt_attached = Column(Boolean, nullable=True)
    description = Column(Text, nullable=True)

    decisions = relationship("Decision", back_populates="claim")


class Decision(Base):
    __tablename__ = "decisions"

    id = Column(Integer, primary_key=True, index=True)
    claim_id = Column(Integer, ForeignKey("claims.id"), nullable=False)

    final_action = Column(String, nullable=False)  # approve | reject | escalate
    applied_rule_id = Column(Integer, ForeignKey("rules.id"), nullable=True)
    rationale = Column(Text, nullable=False)

    # JSON list of {rule_id, raw_text, action} for every rule that matched
    matched_rules_json = Column(Text, nullable=False, default="[]")
    # JSON dict of the specific claim fields that drove the decision
    evidence_json = Column(Text, nullable=False, default="{}")

    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    claim = relationship("Claim", back_populates="decisions")

    def matched_rules(self):
        return json.loads(self.matched_rules_json)

    def evidence(self):
        return json.loads(self.evidence_json)
