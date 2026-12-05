"""Demo state. In memory by default; set STATE_FILE to keep it across restarts.
Owner: AlanDD13."""
import json
import logging
import os
import threading
import time
import uuid
from typing import Dict, List, Optional

from .models import Decision, LogLine, Mandate, Merchant, Order

_lock = threading.RLock()
log_ = logging.getLogger("spendlock.store")
mandates: Dict[str, Mandate] = {}
orders: Dict[str, Order] = {}
log: List[LogLine] = []
merchants: Dict[str, Merchant] = {}
# Idempotency-Key -> {"fingerprint": str, "response": dict}: a retried purchase
# returns the first answer instead of creating a second order and payment.
idempotent: Dict[str, dict] = {}

# Orders that currently count against the budget (money taken or reserved).
_COUNTS_AGAINST_BUDGET = {Decision.captured, Decision.held, Decision.approved}


def new_order_id() -> str:
    return "ord_" + uuid.uuid4().hex[:10]


def add_log(source: str, message: str) -> None:
    with _lock:
        log.append(LogLine(ts=time.time(), source=source, message=message))
        del log[:-200]  # keep the last 200 lines
        persist()


def set_mandate(m: Mandate) -> None:
    with _lock:
        mandates[m.agent_id] = m
        persist()


def get_mandate(agent_id: str) -> Optional[Mandate]:
    return mandates.get(agent_id)


def save_order(o: Order) -> None:
    with _lock:
        orders[o.order_id] = o
        persist()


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
        persist()
    return m


def remove_merchant(domain: str) -> None:
    with _lock:
        merchants.pop(domain, None)
        persist()


def reset() -> None:
    with _lock:
        merchants.clear()
        mandates.clear()
        orders.clear()
        log.clear()
        idempotent.clear()
        persist()


def remember(key: str, fingerprint: str, response: dict) -> None:
    with _lock:
        idempotent[key] = {"fingerprint": fingerprint, "response": response}
        persist()


def _state_file() -> str:
    return os.getenv("STATE_FILE", "").strip()


def persist() -> None:
    """Write the whole state to STATE_FILE atomically (temp file + rename). No-op if unset."""
    path = _state_file()
    if not path:
        return
    with _lock:
        data = {
            "mandates": [m.model_dump(mode="json") for m in mandates.values()],
            "orders": [o.model_dump(mode="json") for o in orders.values()],
            "log": [line.model_dump(mode="json") for line in log],
            "merchants": [m.model_dump(mode="json") for m in merchants.values()],
            "idempotent": idempotent,
        }
        tmp = f"{path}.tmp"
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f)
            os.replace(tmp, path)
        except OSError as e:  # never fail a payment decision because the disk is unhappy
            log_.error("could not write %s: %s", path, e)


def load() -> bool:
    """Load STATE_FILE if it exists. Returns True when state was restored."""
    path = _state_file()
    if not path or not os.path.exists(path):
        return False
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    with _lock:
        mandates.clear(); orders.clear(); log.clear(); merchants.clear(); idempotent.clear()
        mandates.update({m["agent_id"]: Mandate.model_validate(m) for m in data.get("mandates", [])})
        orders.update({o["order_id"]: Order.model_validate(o) for o in data.get("orders", [])})
        log.extend(LogLine.model_validate(line) for line in data.get("log", []))
        merchants.update({m["domain"]: Merchant.model_validate(m) for m in data.get("merchants", [])})
        idempotent.update(data.get("idempotent", {}))
    return True
