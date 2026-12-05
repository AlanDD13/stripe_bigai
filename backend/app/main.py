"""SpendLock AI API. Owner: AlanDD13.

Decision order: hard rules -> AI judge (can only make it stricter) -> Stripe.
Run: uvicorn app.main:app --reload --port 8000   (from backend/)
"""
import hashlib
import importlib
import os
import secrets
import threading
import time
from contextlib import asynccontextmanager
from typing import List, Optional

from dotenv import load_dotenv

load_dotenv()

from fastapi import Depends, FastAPI, Header, HTTPException  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402

from . import checkout_check, judge, merchant_risk, obp_svc, rules, store, stripe_svc  # noqa: E402
from .models import (  # noqa: E402
    AgentLogIn,
    AgentRun,
    Modes,
    Balance,
    Cart,
    Decision,
    EvaluateResponse,
    EventsResponse,
    JudgeResult,
    Mandate,
    Merchant,
    Order,
)

DEFAULT_AGENT = "office-agent"


def _seed() -> None:
    if store.get_mandate(DEFAULT_AGENT) is None:
        store.set_mandate(Mandate())
        store.add_log("system", "Default mandate loaded: €200 budget, auto-pay under €50")
    _seed_merchants()


def _seed_merchants() -> None:
    """Trusted shops: the demo's known shop, plus shops the bank says you've paid before (OBP)."""
    for d in merchant_risk.DEMO_TRUSTED:
        if d not in store.merchants:
            store.set_merchant(d, "trusted", "mandate")
    known = getattr(obp_svc, "get_known_merchants", None)  # A3, platonyesin-dev; optional
    if known is None:
        return
    try:
        m = store.get_mandate(DEFAULT_AGENT)
        domains = known(m.obp_account_id if m else None) or []
    except Exception as e:  # never block startup on the bank
        store.add_log("obp", f"Known shops unavailable: {type(e).__name__}")
        return
    added = []
    for d in domains:
        d = merchant_risk.normalize_domain(str(d))
        cur = store.merchants.get(d)
        # Bank history outranks the demo seed (it's the stronger evidence), but never
        # overrides a human block or a scam flag.
        if merchant_risk.valid_domain(d) and (cur is None or cur.source == "mandate"):
            store.set_merchant(d, "trusted", "bank_history")
            added.append(d)
    if added:
        store.add_log("obp", f"Trusted from bank history: {', '.join(added)}")


@asynccontextmanager
async def lifespan(_app):
    if store.load():
        store.add_log("system", "State restored after restart")
    _seed()
    yield


# One decision at a time: the budget check, the duplicate check and the reservation
# happen as one step, so two concurrent carts cannot both spend the same budget.
# Approve/reject take the same lock, so a held order changes state exactly once.
_decision_lock = threading.RLock()


def require_approver(x_approver_token: Optional[str] = Header(default=None)) -> None:
    """Human-only routes. When APPROVER_TOKEN is set, the caller must present it.
    The dashboard's dev proxy adds it server-side; the agent never has it."""
    expected = os.getenv("APPROVER_TOKEN", "").strip()
    if not expected:
        return
    if not x_approver_token or not secrets.compare_digest(x_approver_token, expected):
        raise HTTPException(401, "Approver authentication required")


HUMAN = [Depends(require_approver)]


app = FastAPI(title="SpendLock AI", lifespan=lifespan)
# Feature 0: dashboard-launched agent runs. agent_runner.py is owned by Tezqx; until it
# exists, /events.agent_run reports "idle" and the /agent/* routes are simply absent.
try:
    agent_runner = importlib.import_module(f"{__package__}.agent_runner")
except ModuleNotFoundError as e:  # only "file not there yet"; real import bugs still raise
    if e.name != f"{__package__}.agent_runner":
        raise
    agent_runner = None


def _agent_run() -> AgentRun:
    if agent_runner is None:
        return AgentRun()
    try:
        return AgentRun.model_validate(agent_runner.current_run())
    except Exception:
        return AgentRun(state="failed", summary="Agent status unavailable")


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # local hackathon demo only
    allow_methods=["*"],
    allow_headers=["*"],
)

def _balance(mandate: Optional[Mandate]) -> Balance:
    raw = obp_svc.get_balance(mandate.obp_account_id if mandate else None)
    return Balance(**raw)


def _mode(module, default: str = "stub") -> str:
    try:
        return str(getattr(module, "mode")())
    except Exception:
        return default


def _modes() -> Modes:
    return Modes(stripe=_mode(stripe_svc), obp=_mode(obp_svc), judge=_mode(judge, os.getenv("JUDGE_MODE", "llm")))


if agent_runner is not None:
    app.include_router(agent_runner.router)


@app.get("/health")
def health() -> dict:
    return {"ok": True}


@app.post("/mandate", response_model=Mandate, dependencies=HUMAN)
def set_mandate(m: Mandate) -> Mandate:
    store.set_mandate(m)
    buf = f", safety buffer €{m.min_balance_eur:.0f}" if m.min_balance_eur > 0 else ""
    store.add_log(
        "human",
        f"Mandate for {m.agent_id}: €{m.cap_eur:.0f} budget, auto-pay under €{m.auto_approve_under_eur:.0f}{buf}",
    )
    return m


@app.get("/mandate/{agent_id}", response_model=Mandate)
def get_mandate(agent_id: str) -> Mandate:
    m = store.get_mandate(agent_id)
    if m is None:
        raise HTTPException(404, "No mandate for this agent")
    return m


@app.get("/balance", response_model=Balance)
def balance(agent_id: str = DEFAULT_AGENT) -> Balance:
    return _balance(store.get_mandate(agent_id))


@app.post("/evaluate-cart", response_model=EvaluateResponse)
def evaluate_cart(cart: Cart, idempotency_key: Optional[str] = Header(default=None)) -> EvaluateResponse:
    """Idempotency-Key (optional): a retry with the same key and the same cart gets the
    first answer back; no second order, no second payment."""
    fingerprint = hashlib.sha256(cart.model_dump_json().encode()).hexdigest()
    with _decision_lock:
        if idempotency_key:
            seen = store.idempotent.get(idempotency_key)
            if seen is not None:
                if seen["fingerprint"] != fingerprint:
                    raise HTTPException(409, "Idempotency-Key was already used for a different cart")
                store.add_log("system", f"Retry of {seen['response']['order_id']}: same answer, no new payment")
                return EvaluateResponse.model_validate(seen["response"])
        response = _evaluate(cart)
        if idempotency_key:
            store.remember(idempotency_key, fingerprint, response.model_dump(mode="json"))
        return response


def _evaluate(cart: Cart) -> EvaluateResponse:
    mandate = store.get_mandate(cart.agent_id)
    if mandate is None:
        raise HTTPException(404, f"No mandate for agent '{cart.agent_id}'")

    total = cart.total_eur
    names = ", ".join(f"{i.qty}× {i.name}" for i in cart.items)
    store.add_log("agent", f"{cart.agent_id} wants to pay €{total:.2f} at {cart.merchant}: {names}")

    # 1. Hard rules (no AI)
    try:
        bal = _balance(mandate).amount
        store.add_log("obp", f"Bank balance €{bal:.2f}")
    except Exception as e:  # fail closed: no balance, no payment
        bal = 0.0
        store.add_log("obp", f"Balance unavailable: {type(e).__name__}")
    result = rules.check(cart, mandate, bal, store.spent_eur(cart.agent_id), list(store.orders.values()))
    shop = merchant_risk.check(cart, dict(store.merchants))
    co = checkout_check.check(cart)
    refuse = result.refuse + shop.refuse + co.refuse
    hold = result.hold + shop.hold + co.hold
    # A refused cart doesn't list "needs your OK" reasons (auto-pay limit, first purchase):
    # they suggest it could still be approved. Checkout-tampering evidence stays.
    reasons = (refuse + co.hold) if refuse else hold
    for r in reasons:
        store.add_log("rules", r)
    for sig in shop.signals:
        store.add_log("rules", f"Shop warning: {sig}")
    if shop.auto_flag and cart.merchant_domain:
        domain = merchant_risk.normalize_domain(cart.merchant_domain)
        store.set_merchant(domain, "suspected_scam", "auto")
        store.add_log("system", f"{domain} flagged as a likely scam shop")

    decision = Decision.refused if refuse else (Decision.held if hold else Decision.captured)

    # 2. AI judge: can only make the decision stricter. On refused carts it runs
    #    for explanation only (e.g. to surface prompt injection); refused stays refused.
    try:
        raw = judge.evaluate(cart, mandate)
        # Contract is a dict {"verdict", "reason"}; also accept a JudgeResult.
        verdict = JudgeResult.model_validate(raw.model_dump() if hasattr(raw, "model_dump") else raw)
    except Exception:
        verdict = None
    if verdict is None:
        if decision != Decision.refused:
            decision = Decision.held
            reasons.append("Policy check unavailable, needs review")
    else:
        # The phrase filter is deterministic code, so it is logged as a rule, not as the AI.
        by_filter = verdict.reason.startswith(judge.TEXT_FILTER)
        store.add_log("rules" if by_filter else "judge", f"{verdict.verdict}: {verdict.reason}")
        if verdict.verdict == "hold":
            also = "Also flagged" if by_filter else "AI check also flagged"
            reasons.append(verdict.reason if decision != Decision.refused else f"{also}: {verdict.reason}")
            if decision != Decision.refused:
                decision = Decision.held

    evidence = judge.injection_evidence(cart) if verdict is not None and verdict.reason.startswith(judge.TEXT_FILTER) else None
    if evidence:
        store.add_log("rules", f'Hidden text: "{evidence}"')

    # 3. Money
    order_id = store.new_order_id()
    pi_id = None
    if decision != Decision.refused:
        try:
            # Stripe always reserves the agent's quoted total, never checkout.total_eur.
            pi_id = stripe_svc.hold(
                int(round(total * 100)), "eur",
                {"agent_id": cart.agent_id, "merchant": cart.merchant, "order_id": order_id},
            )
            store.add_log("stripe", f"€{total:.2f} reserved ({pi_id})")
            if decision == Decision.captured:
                stripe_svc.capture(pi_id)
                store.add_log("stripe", f"Captured {pi_id}")
        except Exception as e:
            decision = Decision.refused
            reasons.append(f"Payment provider error ({type(e).__name__})")
            store.add_log("stripe", f"Error: {type(e).__name__}")

    if decision == Decision.captured:
        reasons.append("Within budget and mandate: paid automatically")

    order = Order(
        order_id=order_id,
        agent_id=cart.agent_id,
        merchant=cart.merchant,
        items=cart.items,
        total_eur=total,
        decision=decision,
        reasons=reasons,
        payment_intent_id=pi_id,
        created_at=time.time(),
        merchant_domain=merchant_risk.normalize_domain(cart.merchant_domain) if cart.merchant_domain else None,
        merchant_status=shop.status,
        risk_signals=shop.signals,
        quoted_total_eur=total if cart.checkout is not None else None,
        checkout_total_eur=cart.checkout.total_eur if cart.checkout is not None else None,
        injection_evidence=evidence,
    )
    store.save_order(order)
    store.add_log("system", f"{order.order_id}: {decision.value.upper()}")
    return EvaluateResponse(
        order_id=order.order_id,
        decision=decision,
        reasons=reasons,
        total_eur=total,
        merchant_status=order.merchant_status,
        risk_signals=order.risk_signals,
    )


def _held_order(order_id: str) -> Order:
    o = store.orders.get(order_id)
    if o is None:
        raise HTTPException(404, "Order not found")
    if o.decision != Decision.held:
        raise HTTPException(409, f"Order is {o.decision.value}, not held")
    return o


@app.post("/orders/{order_id}/approve", response_model=Order, dependencies=HUMAN)
def approve(order_id: str) -> Order:
    with _decision_lock:
        return _approve(order_id)


def _approve(order_id: str) -> Order:
    o = _held_order(order_id)
    try:
        stripe_svc.capture(o.payment_intent_id)
    except Exception as e:  # keep the order held; the money is still only reserved
        store.add_log("stripe", f"Capture failed for {order_id}: {type(e).__name__}")
        raise HTTPException(502, f"Capture failed ({type(e).__name__}); order is still held")
    o.decision = Decision.approved
    store.save_order(o)
    store.add_log("human", f"Approved {order_id}: €{o.total_eur:.2f} captured")
    return o


@app.post("/orders/{order_id}/reject", response_model=Order, dependencies=HUMAN)
def reject(order_id: str) -> Order:
    with _decision_lock:
        return _reject(order_id)


def _reject(order_id: str) -> Order:
    o = _held_order(order_id)
    try:
        stripe_svc.cancel(o.payment_intent_id)
    except Exception as e:  # keep the order held; the reservation may still exist
        store.add_log("stripe", f"Cancel failed for {order_id}: {type(e).__name__}")
        raise HTTPException(502, f"Cancel failed ({type(e).__name__}); order is still held")
    o.decision = Decision.rejected
    store.save_order(o)
    store.add_log("human", f"Rejected {order_id}: €{o.total_eur:.2f} released")
    return o


@app.post("/agent-log")
def agent_log(entry: AgentLogIn) -> dict:
    """Agent posts what it is doing (browsing, comparing) so the dashboard can show it."""
    store.add_log("agent", f"{entry.agent_id}: {entry.message[:300]}")
    return {"ok": True}


@app.get("/events", response_model=EventsResponse)
def events(agent_id: str = DEFAULT_AGENT) -> EventsResponse:
    m = store.get_mandate(agent_id)
    try:
        bal = _balance(m)
    except Exception:
        bal = None
    return EventsResponse(
        mandate=m,
        balance=bal,
        spent_eur=store.spent_eur(agent_id),
        orders=sorted(store.orders.values(), key=lambda o: o.created_at, reverse=True),
        log=store.log[-100:],
        modes=_modes(),
        agent_run=_agent_run(),
        merchants=list(store.merchants.values()),
    )


def _domain_arg(domain: str) -> str:
    d = merchant_risk.normalize_domain(domain)
    if not merchant_risk.valid_domain(d):
        raise HTTPException(422, "Not a valid shop domain")
    return d


@app.get("/merchants", response_model=List[Merchant])
def merchants() -> List[Merchant]:
    return list(store.merchants.values())


@app.post("/merchants/{domain}/block", response_model=Merchant, dependencies=HUMAN)
def block_merchant(domain: str) -> Merchant:
    d = _domain_arg(domain)
    m = store.set_merchant(d, "blocked", "human")
    store.add_log("human", f"Blocked shop {d}: the agent can't pay there any more")
    return m


@app.post("/merchants/{domain}/trust", response_model=Merchant, dependencies=HUMAN)
def trust_merchant(domain: str, force: bool = False) -> Merchant:
    d = _domain_arg(domain)
    cur = store.merchants.get(d)
    if cur is not None and cur.status == "suspected_scam" and not force:
        raise HTTPException(409, f"{d} was flagged as a likely scam; pass ?force=true to trust it anyway")
    m = store.set_merchant(d, "trusted", "human")
    store.add_log("human", f"Trusted shop {d}")
    return m


@app.post("/merchants/{domain}/untrust", dependencies=HUMAN)
def untrust_merchant(domain: str) -> dict:
    """Remove a shop from the trusted list. Its next purchase is held as a new shop."""
    d = _domain_arg(domain)
    cur = store.merchants.get(d)
    if cur is None or cur.status != "trusted":
        raise HTTPException(409, f"{d} is not a trusted shop")
    store.remove_merchant(d)
    store.add_log("human", f"Removed {d} from trusted shops")
    return {"domain": d, "status": "new"}


# What each SpendLock decision means for the Stripe PaymentIntent behind it.
_EXPECTED_PI = {
    Decision.captured: "succeeded",
    Decision.approved: "succeeded",
    Decision.held: "requires_capture",
    Decision.rejected: "canceled",
}


@app.get("/reconcile")
def reconcile(agent_id: Optional[str] = None) -> dict:
    """Compare every order with its PaymentIntent in Stripe. Read-only."""
    rows = []
    for o in sorted(store.orders.values(), key=lambda o: o.created_at):
        if agent_id and o.agent_id != agent_id:
            continue
        expected = _EXPECTED_PI.get(o.decision)
        if o.payment_intent_id is None:
            status = "none" if expected is None else "missing"
            rows.append({"order_id": o.order_id, "decision": o.decision.value, "payment_intent_id": None,
                         "expected": expected, "stripe_status": None, "ok": expected is None, "detail": status})
            continue
        try:
            actual = stripe_svc.status(o.payment_intent_id)
            detail = None
        except Exception as e:
            actual, detail = None, f"lookup failed ({type(e).__name__})"
        ok = actual is None and detail is None or actual == expected
        rows.append({"order_id": o.order_id, "decision": o.decision.value, "payment_intent_id": o.payment_intent_id,
                     "expected": expected, "stripe_status": actual, "ok": bool(ok),
                     "detail": detail or ("not checked (stub payment)" if actual is None else None)})
    mismatches = [r for r in rows if not r["ok"]]
    return {"ok": not mismatches, "checked": len(rows), "mismatches": mismatches, "orders": rows}


@app.post("/reset", dependencies=HUMAN)
def reset() -> dict:
    """Demo helper: release every held reservation, wipe state, reload the default mandate."""
    failed = []
    for o in list(store.orders.values()):
        if o.decision == Decision.held and o.payment_intent_id:
            try:
                stripe_svc.cancel(o.payment_intent_id)
            except Exception:
                failed.append(o.order_id)
    if failed:  # don't wipe state that still has money reserved
        raise HTTPException(502, f"Could not release reservations for {failed}; state kept")
    store.reset()
    if agent_runner is not None:
        agent_runner.reset()  # clear the last finished run from the chat panel
    _seed()
    return {"ok": True}
