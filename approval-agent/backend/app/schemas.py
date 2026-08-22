from typing import Optional, Any
from pydantic import BaseModel


class RuleCreate(BaseModel):
    raw_text: str
    priority: Optional[int] = 100


class RuleOut(BaseModel):
    id: int
    raw_text: str
    conditions: list[dict[str, Any]]
    action: Optional[str]
    status: str
    unparsed_reason: Optional[str]
    priority: int

    class Config:
        from_attributes = True


class ClaimOut(BaseModel):
    id: int
    employee: str
    department: Optional[str]
    category: Optional[str]
    amount: Optional[float]
    date: Optional[str]
    receipt_attached: Optional[bool]
    description: Optional[str]

    class Config:
        from_attributes = True


class MatchedRuleOut(BaseModel):
    rule_id: int
    raw_text: str
    action: str


class DecisionOut(BaseModel):
    id: int
    claim_id: int
    final_action: str
    applied_rule_id: Optional[int]
    rationale: str
    matched_rules: list[MatchedRuleOut]
    evidence: dict[str, Any]

    class Config:
        from_attributes = True


class ClaimWithDecisionOut(BaseModel):
    claim: ClaimOut
    decision: Optional[DecisionOut]
