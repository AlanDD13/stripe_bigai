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
    min_balance_eur: float = Field(
        50.0, ge=0, description="Never let a purchase leave the bank balance below this; 0 turns the buffer off"
    )


class CartItem(BaseModel):
    name: str
    price_eur: float = Field(gt=0)
    qty: int = Field(1, ge=1)
    description: str = ""
    category: str = ""
    market_price_eur: Optional[float] = Field(None, gt=0, description="Typical price for this product")


class CheckoutQuote(BaseModel):
    total_eur: float = Field(ge=0)
    payee: str = Field(max_length=253)
    items: List[CartItem] = []


class Cart(BaseModel):
    agent_id: str = "office-agent"
    merchant: str = "Demo Office Shop"
    merchant_domain: Optional[str] = Field(None, max_length=253)
    items: List[CartItem]
    checkout: Optional[CheckoutQuote] = None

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
    merchant_domain: Optional[str] = None
    merchant_status: Optional[Literal["trusted", "new", "blocked", "suspected_scam"]] = None
    risk_signals: List[str] = []
    quoted_total_eur: Optional[float] = None
    checkout_total_eur: Optional[float] = None
    # The hidden-instruction sentence the text filter found, shown to the human.
    injection_evidence: Optional[str] = None


class EvaluateResponse(BaseModel):
    order_id: str
    decision: Decision
    reasons: List[str]
    total_eur: float
    merchant_status: Optional[Literal["trusted", "new", "blocked", "suspected_scam"]] = None
    risk_signals: List[str] = []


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


class Merchant(BaseModel):
    domain: str
    status: Literal["trusted", "blocked", "suspected_scam"]
    source: Literal["mandate", "bank_history", "human", "auto"]


class EventsResponse(BaseModel):
    mandate: Optional[Mandate]
    balance: Optional[Balance]
    spent_eur: float
    orders: List[Order]
    log: List[LogLine]
    modes: Modes = Modes()
    agent_run: AgentRun = AgentRun()
    merchants: List[Merchant] = []
