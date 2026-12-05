"""In-memory state. Restarting the server resets the demo. Owner: AlanDD13."""
import threading
import time
import uuid
from typing import Dict, List, Optional

from .models import Decision, LogLine, Mandate, Merchant, Order

_lock = threading.Lock()
mandates: Dict[str, Mandate] = {}
orders: Dict[str, Order] = {}
log: List[LogLine] = []
merchants: Dict[str, Merchant] = {}

# Orders that currently count against the budget (money taken or reserved).
_COUNTS_AGAINST_BUDGET = {Decision.captured, Decision.held, Decision.approved}


def new_order_id() -> str:
    return "ord_" + uuid.uuid4().hex[:10]


def add_log(source: str, message: str) -> None:
    with _lock:
        log.append(LogLine(ts=time.time(), source=source, message=message))
        del log[:-200]  # keep the last 200 lines


def set_mandate(m: Mandate) -> None:
    with _lock:
        mandates[m.agent_id] = m


def get_mandate(agent_id: str) -> Optional[Mandate]:
    return mandates.get(agent_id)


def save_order(o: Order) -> None:
    with _lock:
        orders[o.order_id] = o


def spent_eur(agent_id: Optional[str] = None) -> float:
    return round(
        sum(
            o.total_eur
            for o in orders.values()
            if o.decision in _COUNTS_AGAINST_BUDGET
            and (agent_id is None or o.agent_id == agent_id)
        ),
        2,
    )


def set_merchant(domain: str, status: str, source: str) -> Merchant:
    m = Merchant(domain=domain, status=status, source=source)
    with _lock:
        merchants[domain] = m
    return m


def reset() -> None:
    with _lock:
        merchants.clear()
        mandates.clear()
        orders.clear()
        log.clear()
