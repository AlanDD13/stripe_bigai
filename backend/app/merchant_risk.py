"""Shop (merchant) risk: deterministic scam signals. Owner: AlanDD13.

Policy: 2+ signals -> refused and auto-flagged as a likely scam; 1 signal -> held;
an unknown but clean shop -> held ("first purchase"), never refused; trusted -> no reason.
"""
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

from .models import Cart, Merchant

NEW_DOMAIN_DAYS = 30
TOO_CHEAP_RATIO = 0.5  # price below half the usual price is suspicious
LOOKALIKE_DISTANCE = 2
DEMO_TRUSTED = ["officedepot.example"]  # seeded as "trusted by the person" at startup

_REGISTRY_PATH = Path(__file__).with_name("merchant_registry.json")
_DOMAIN_RE = re.compile(r"^(?=.{1,253}$)([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z0-9-]{2,63}$")
_HOMOGLYPHS = str.maketrans({"0": "o", "1": "l", "3": "e", "5": "s", "4": "a", "7": "t"})


def registry() -> Dict[str, dict]:
    try:
        return {k: v for k, v in json.loads(_REGISTRY_PATH.read_text()).items() if not k.startswith("_")}
    except Exception:
        return {}


def normalize_domain(domain: str) -> str:
    return (domain or "").strip().lower().rstrip(".")


def valid_domain(domain: str) -> bool:
    return bool(_DOMAIN_RE.match(normalize_domain(domain)))


def _skeleton(domain: str) -> str:
    """Brand part of a domain: '0fficedepot-deals.shop' -> 'officedepotdeals'
    (first label only, homoglyphs folded, hyphens dropped)."""
    name = normalize_domain(domain).split(".", 1)[0]
    return name.translate(_HOMOGLYPHS).replace("rn", "m").replace("-", "")


def _distance(a: str, b: str) -> int:
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def lookalike_of(domain: str, trusted: List[str]) -> Optional[str]:
    d = normalize_domain(domain)
    sk = _skeleton(d)
    for t in trusted:
        if d == t:
            continue
        tsk = _skeleton(t)
        if len(tsk) >= 4 and (tsk in sk or _distance(sk, tsk) <= LOOKALIKE_DISTANCE):
            return t
    return None


@dataclass
class ShopResult:
    status: Optional[str] = None  # trusted | new | blocked | suspected_scam | None (no domain)
    refuse: List[str] = field(default_factory=list)
    hold: List[str] = field(default_factory=list)
    signals: List[str] = field(default_factory=list)
    auto_flag: bool = False


def check(cart: Cart, merchants: Dict[str, Merchant], reg: Optional[Dict[str, dict]] = None) -> ShopResult:
    r = ShopResult()
    if not cart.merchant_domain:
        return r  # old-style carts: no shop checks
    domain = normalize_domain(cart.merchant_domain)
    known = merchants.get(domain)
    if known is not None and known.status == "blocked":
        r.status = "blocked"
        r.refuse.append(f"You blocked {domain}")
        return r
    if known is not None and known.status == "suspected_scam":
        r.status = "suspected_scam"
        r.refuse.append(f"{domain} was flagged as a likely scam shop")
        return r
    if known is not None and known.status == "trusted":
        r.status = "trusted"
        return r

    reg = registry() if reg is None else reg
    trusted = [d for d, m in merchants.items() if m.status == "trusted"]
    twin = lookalike_of(domain, trusted)
    if twin:
        r.signals.append(f"Looks like {twin} but isn't")
    for item in cart.items:
        mp = item.market_price_eur
        if mp and item.price_eur < TOO_CHEAP_RATIO * mp:
            pct = round(100 * (1 - item.price_eur / mp))
            r.signals.append(f"{item.name}: €{item.price_eur:.2f} is {pct}% below the usual €{mp:.2f}")
            break
    age = reg.get(domain, {}).get("age_days")
    if age is not None and age < NEW_DOMAIN_DAYS:
        r.signals.append(f"Website registered {age} days ago")

    if len(r.signals) >= 2:
        r.status = "suspected_scam"
        r.auto_flag = True
        r.refuse.append(f"Likely scam shop ({len(r.signals)} warning signs): nothing charged")
    elif r.signals:
        r.status = "new"
        r.hold.append(f"Warning sign at {domain}: needs your OK")
    else:
        r.status = "new"
        r.hold.append(f"First purchase at {domain}: needs your OK")
    return r
