"""Compare the shop's checkout quote with the cart the agent chose."""
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List

from .merchant_risk import normalize_domain
from .models import Cart


@dataclass
class CheckoutResult:
    refuse: List[str] = field(default_factory=list)
    hold: List[str] = field(default_factory=list)


def check(cart: Cart) -> CheckoutResult:
    r = CheckoutResult()
    checkout = cart.checkout
    if checkout is None:
        return r

    if cart.merchant_domain is not None:
        payee = normalize_domain(checkout.payee)
        domain = normalize_domain(cart.merchant_domain)
        if payee != domain:
            r.refuse.append(f"Payment redirected to {payee} instead of {domain}")

    quoted = Decimal(str(cart.total_eur))
    actual = Decimal(str(checkout.total_eur))
    if actual > quoted + max(Decimal("0.50"), Decimal("0.01") * quoted):
        r.hold.append(f"Checkout €{actual:.2f} ≠ the €{quoted:.2f} the agent chose (+€{actual - quoted:.2f} unexplained)")

    if not checkout.items:
        return r

    remaining: Dict[str, int] = {}
    for item in cart.items:
        name = item.name.strip().casefold()
        remaining[name] = remaining.get(name, 0) + item.qty
    for item in checkout.items:
        label = item.name.strip()
        name = label.casefold()
        if name not in remaining:
            r.hold.append(f"Checkout changed the items: added {label}")
            break
        remaining[name] -= item.qty
        if remaining[name] < 0:
            r.hold.append(f"Checkout changed the items: increased quantity of {label}")
            break
    return r
