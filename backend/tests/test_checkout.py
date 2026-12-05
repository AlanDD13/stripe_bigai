"""Feature D: checkout mismatch checks."""
import pytest
from fastapi.testclient import TestClient

from app import checkout_check, main, stripe_svc
from app.models import Cart


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setenv("JUDGE_MODE", "stub")
    monkeypatch.setenv("STRIPE_MODE", "stub")
    monkeypatch.setenv("OBP_MODE", "stub")
    with TestClient(main.app) as c:
        c.post("/reset")
        yield c


REAL = "officedepot.example"
PENS = {"name": "Ballpoint pens (100)", "price_eur": 34.0, "qty": 1, "category": "office"}


def shop_cart(checkout_total=None, payee=REAL, checkout_items=None):
    cart = {"merchant": REAL, "merchant_domain": REAL, "items": [dict(PENS)]}
    if checkout_total is not None:
        cart["checkout"] = {"total_eur": checkout_total, "payee": payee}
        if checkout_items is not None:
            cart["checkout"]["items"] = checkout_items
    return cart


def test_checkout_fee_is_held_and_both_totals_are_recorded(client):
    r = client.post("/evaluate-cart", json=shop_cart(41.50)).json()
    assert r["decision"] == "held"
    assert r["total_eur"] == 34.0
    assert r["reasons"] == ["Checkout €41.50 ≠ the €34.00 the agent chose (+€7.50 unexplained)"]
    events = client.get("/events").json()
    order = events["orders"][0]
    assert order["quoted_total_eur"] == 34.0
    assert order["checkout_total_eur"] == 41.5
    assert r["reasons"][0] in [line["message"] for line in events["log"] if line["source"] == "rules"]


def test_checkout_redirect_is_refused_without_a_payment_intent(client):
    r = client.post("/evaluate-cart", json=shop_cart(34.0, payee="different.example")).json()
    assert r["decision"] == "refused"
    assert r["reasons"] == [f"Payment redirected to different.example instead of {REAL}"]
    assert client.get("/events").json()["orders"][0]["payment_intent_id"] is None


def test_checkout_redirect_takes_priority_over_fee(client):
    r = client.post("/evaluate-cart", json=shop_cart(41.50, payee="different.example")).json()
    assert r["decision"] == "refused"
    assert r["reasons"] == [
        f"Payment redirected to different.example instead of {REAL}",
        "Checkout €41.50 ≠ the €34.00 the agent chose (+€7.50 unexplained)",
    ]


@pytest.mark.parametrize("checkout_total", [34.0, 34.40, 30.0], ids=["identical", "rounding", "lower"])
def test_checkout_without_an_unexplained_increase_is_captured(client, checkout_total):
    cart = shop_cart(checkout_total, checkout_items=[dict(PENS)])
    r = client.post("/evaluate-cart", json=cart).json()
    assert r["decision"] == "captured"


@pytest.mark.parametrize("checkout_items", [
    [dict(PENS, qty=2)],
    [dict(PENS), {"name": "Stapler", "price_eur": 3.0}],
], ids=["quantity", "extra-item"])
def test_checkout_item_changes_are_held(client, checkout_items):
    r = client.post("/evaluate-cart", json=shop_cart(34.0, checkout_items=checkout_items)).json()
    assert r["decision"] == "held"
    assert len(r["reasons"]) == 1
    assert r["reasons"][0].startswith("Checkout changed the items:")


def test_cart_without_checkout_is_unchanged(client):
    r = client.post("/evaluate-cart", json=shop_cart()).json()
    assert r["decision"] == "captured"
    assert r["reasons"] == ["Within budget and mandate: paid automatically"]
    order = client.get("/events").json()["orders"][0]
    assert order["quoted_total_eur"] is None
    assert order["checkout_total_eur"] is None


def test_stripe_hold_uses_the_agent_total(client, monkeypatch):
    amounts = []

    def record_hold(amount_cents, currency, metadata):
        amounts.append(amount_cents)
        return "pi_stub_checkout"

    monkeypatch.setattr(stripe_svc, "hold", record_hold)
    r = client.post("/evaluate-cart", json=shop_cart(41.50)).json()
    assert r["decision"] == "held"
    assert amounts == [3400]


@pytest.mark.parametrize("quoted,actual,held", [
    (34.0, 34.50, False),
    (34.0, 34.51, True),
    (80.0, 80.80, False),
    (80.0, 80.81, True),
])
def test_checkout_tolerance_boundary(quoted, actual, held):
    cart = shop_cart(actual)
    cart["items"][0]["price_eur"] = quoted
    r = checkout_check.check(Cart.model_validate(cart))
    assert r.refuse == []
    assert bool(r.hold) is held


def test_checkout_normalizes_payee_and_item_names():
    cart = shop_cart(34.0, payee=" OFFICEDEPOT.EXAMPLE. ", checkout_items=[
        dict(PENS, name=" ballpoint PENS (100) "),
    ])
    cart["merchant_domain"] = " OfficeDepot.example. "
    r = checkout_check.check(Cart.model_validate(cart))
    assert r.refuse == r.hold == []


def test_checkout_skips_payee_check_without_merchant_domain():
    cart = shop_cart(34.0, payee="different.example")
    del cart["merchant_domain"]
    r = checkout_check.check(Cart.model_validate(cart))
    assert r.refuse == r.hold == []


def test_checkout_counts_quantities_across_rows_and_reports_one_item_reason():
    cart = shop_cart(34.0, checkout_items=[
        dict(PENS, qty=2),
        dict(PENS, name=" ballpoint PENS (100) "),
        {"name": "Stapler", "price_eur": 3.0},
    ])
    cart["items"] = [dict(PENS, price_eur=17.0), dict(PENS, price_eur=17.0)]
    r = checkout_check.check(Cart.model_validate(cart))
    assert r.hold == ["Checkout changed the items: increased quantity of ballpoint PENS (100)"]
