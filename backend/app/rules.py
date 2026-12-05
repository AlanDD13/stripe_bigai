"""Hard rules: deterministic, no AI. Owner: AlanDD13.

These run before the AI judge. The judge can only make a decision stricter,
so anything refused here is refused no matter what the model says.
"""
from dataclasses import dataclass, field
from typing import List

from .models import Cart, Mandate


@dataclass
class RuleResult:
    refuse: List[str] = field(default_factory=list)  # any entry -> refused
    hold: List[str] = field(default_factory=list)  # any entry -> at least held


def check(cart: Cart, mandate: Mandate, balance_eur: float, spent_eur: float) -> RuleResult:
    r = RuleResult()
    total = cart.total_eur
    remaining = round(mandate.cap_eur - spent_eur, 2)

    if total > balance_eur:
        r.refuse.append(f"€{total:.2f} is more than the bank balance (€{balance_eur:.2f})")
    if total > remaining:
        r.refuse.append(f"€{total:.2f} exceeds the remaining budget (€{remaining:.2f} of €{mandate.cap_eur:.2f})")
    if total >= mandate.auto_approve_under_eur:
        r.hold.append(f"€{total:.2f} is at or above the auto-pay limit (€{mandate.auto_approve_under_eur:.2f})")
    return r
