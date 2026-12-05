"""Shared types: the contract between all backend modules and the frontend.

Owner: AlanDD13. Changes here affect everyone; post on the team board first.
Kept compatible with Python 3.9 (typing.Optional/List, no `X | None`).
"""
from enum import Enum
from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class Mandate(BaseModel):
    """What the human allows their agent to spend."""

    agent_id: str = "office-agent"
    cap_eur: float = Field(200.0, gt=0, description="Total budget for this agent")
    auto_approve_under_eur: float = Field(
        50.0, ge=0, description="Carts below this are paid without asking"
    )
    rules_text: str = "Office supplies and coffee only. No electronics, no gift cards."
    obp_account_id: Optional[str] = None


class CartItem(BaseModel):
    name: str
    price_eur: float = Field(gt=0)
    qty: int = Field(1, ge=1)
    description: str = ""
    category: str = ""


class Cart(BaseModel):
    agent_id: str = "office-agent"
    merchant: str = "Demo Office Shop"
    items: List[CartItem]

    @property
    def total_eur(self) -> float:
        return round(sum(i.price_eur * i.qty for i in self.items), 2)


class JudgeResult(BaseModel):
    verdict: Literal["allow", "hold"]
    reason: str


class Decision(str, Enum):
    captured = "captured"  # paid automatically
    held = "held"  # money reserved, waiting for the human
    refused = "refused"  # nothing charged
    approved = "approved"  # was held, human approved -> captured
    rejected = "rejected"  # was held, human rejected -> cancelled


class Order(BaseModel):
    order_id: str
    agent_id: str
    merchant: str
    items: List[CartItem]
    total_eur: float
    decision: Decision
    reasons: List[str]
    payment_intent_id: Optional[str] = None
    created_at: float


class EvaluateResponse(BaseModel):
    order_id: str
    decision: Decision
    reasons: List[str]
    total_eur: float


class LogLine(BaseModel):
    ts: float
    source: Literal["agent", "rules", "judge", "stripe", "obp", "human", "system"]
    message: str


class Balance(BaseModel):
    amount: float
    currency: str = "EUR"


class AgentLogIn(BaseModel):
    agent_id: str = "office-agent"
    message: str


class Modes(BaseModel):
    """What is real vs fake right now, so the dashboard never overclaims."""

    stripe: str = "stub"  # "test" | "stub"
    obp: str = "stub"  # "live" | "fallback" | "stub"
    judge: str = "stub"  # "llm" | "stub"


class AgentRun(BaseModel):
    """State of the dashboard-launched agent run (Feature 0)."""

    run_id: Optional[str] = None
    state: Literal["idle", "running", "done", "failed"] = "idle"
    request: Optional[str] = None
    started_at: Optional[float] = None
    finished_at: Optional[float] = None
    summary: Optional[str] = None
    order_id: Optional[str] = None


class EventsResponse(BaseModel):
    mandate: Optional[Mandate]
    balance: Optional[Balance]
    spent_eur: float
    orders: List[Order]
    log: List[LogLine]
    modes: Modes = Modes()
    agent_run: AgentRun = AgentRun()
