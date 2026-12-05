"""Hard rules: deterministic, no AI. Owner: AlanDD13.

These run before the AI judge. The judge can only make a decision stricter,
so anything refused here is refused no matter what the model says.
"""
import time
from dataclasses import dataclass, field
from typing import Iterable, List, Optional

from .models import Cart, Decision, Mandate, Order

DUPLICATE_WINDOW_S = 60  # same cart again within this window -> refused (retry / double-buy)
VELOCITY_WINDOW_S = 60
VELOCITY_MAX = 5  # more than this many orders in the window -> held (the 4-order demo stays under it)
_ACTIVE = {Decision.captured, Decision.held, Decision.approved}


@dataclass
class RuleResult:
    refuse: List[str] = field(default_factory=list)  # any entry -> refused
    hold: List[str] = field(default_factory=list)  # any entry -> at least held


def _signature(merchant: str, items) -> tuple:
    return (merchant, tuple(sorted((i.name, round(i.price_eur, 2), i.qty) for i in items)))


def check(
    cart: Cart,
    mandate: Mandate,
    balance_eur: float,
    spent_eur: float,
    recent_orders: Iterable[Order] = (),
    now: Optional[float] = None,
) -> RuleResult:
    r = RuleResult()
    now = time.time() if now is None else now
    mine = [o for o in recent_orders if o.agent_id == cart.agent_id]
    total = cart.total_eur
    remaining = round(mandate.cap_eur - spent_eur, 2)

    if total > balance_eur:
        r.refuse.append(f"€{total:.2f} is more than the bank balance (€{balance_eur:.2f})")
    elif mandate.min_balance_eur > 0 and round(balance_eur - total, 2) < round(mandate.min_balance_eur, 2):
        after = round(balance_eur - total, 2)
        r.refuse.append(
            f"Would leave your bank balance at €{after:.2f}, below your €{mandate.min_balance_eur:.2f} safety buffer"
        )
    if total > remaining:
        r.refuse.append(f"€{total:.2f} exceeds the remaining budget (€{remaining:.2f} of €{mandate.cap_eur:.2f})")
    if total >= mandate.auto_approve_under_eur:
        r.hold.append(f"€{total:.2f} is at or above the auto-pay limit (€{mandate.auto_approve_under_eur:.2f})")

    sig = _signature(cart.merchant, cart.items)
    for o in mine:
        age = now - o.created_at
        if o.decision in _ACTIVE and age <= DUPLICATE_WINDOW_S and _signature(o.merchant, o.items) == sig:
            r.refuse.append(f"Same cart as {o.order_id} {int(age)} s ago: possible retry, not charged twice")
            break
    recent = [o for o in mine if now - o.created_at <= VELOCITY_WINDOW_S]
    if len(recent) >= VELOCITY_MAX:
        r.hold.append(f"{len(recent) + 1} orders in {VELOCITY_WINDOW_S} s: unusual pace for this agent")
    return r
