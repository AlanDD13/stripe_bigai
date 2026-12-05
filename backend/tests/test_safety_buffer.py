"""Tests for Feature C: OBP safety buffer."""
import pytest
from fastapi.testclient import TestClient

from app import main, rules
from app.models import Cart, CartItem, Mandate


def _cart(price_eur: float) -> Cart:
    return Cart(
        agent_id="office-agent",
        merchant="Demo Office Shop",
        items=[CartItem(name="Office supplies", price_eur=price_eur, qty=1, category="office")],
    )


def test_buffer_refuses_when_purchase_leaves_balance_below_buffer():
    mandate = Mandate(cap_eur=1000.0, auto_approve_under_eur=1000.0, min_balance_eur=50.0)
    res = rules.check(_cart(60.0), mandate, balance_eur=100.0, spent_eur=0.0)
    assert res.refuse == ["Would leave your bank balance at €40.00, below your €50.00 safety buffer"]


def test_buffer_allows_exact_buffer_remaining():
    mandate = Mandate(cap_eur=1000.0, auto_approve_under_eur=1000.0, min_balance_eur=50.0)
    res = rules.check(_cart(200.0), mandate, balance_eur=250.0, spent_eur=0.0)
    assert res.refuse == []


def test_buffer_refuses_one_cent_below_buffer():
    mandate = Mandate(cap_eur=1000.0, auto_approve_under_eur=1000.0, min_balance_eur=50.0)
    res = rules.check(_cart(200.01), mandate, balance_eur=250.0, spent_eur=0.0)
    assert res.refuse == ["Would leave your bank balance at €49.99, below your €50.00 safety buffer"]


def test_buffer_zero_turns_buffer_off():
    mandate = Mandate(cap_eur=1000.0, auto_approve_under_eur=1000.0, min_balance_eur=0.0)
    res = rules.check(_cart(99.0), mandate, balance_eur=100.0, spent_eur=0.0)
    assert not any("safety buffer" in r for r in res.refuse)
    assert res.refuse == []


def test_total_above_balance_does_not_add_buffer_reason():
    mandate = Mandate(cap_eur=1000.0, auto_approve_under_eur=1000.0, min_balance_eur=50.0)
    res = rules.check(_cart(120.0), mandate, balance_eur=100.0, spent_eur=0.0)
    assert len(res.refuse) == 1
    assert "more than the bank balance" in res.refuse[0]
    assert not any("safety buffer" in r for r in res.refuse)


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setenv("JUDGE_MODE", "stub")
    monkeypatch.setenv("STRIPE_MODE", "stub")
    monkeypatch.setenv("OBP_MODE", "stub")
    with TestClient(main.app) as c:
        c.post("/reset")
        yield c


def test_api_refuses_cart_breaching_safety_buffer_without_payment_intent(client):
    m = client.post("/mandate", json={"cap_eur": 1000, "auto_approve_under_eur": 1000, "min_balance_eur": 50})
    assert m.status_code == 200

    res = client.post(
        "/evaluate-cart",
        json={
            "agent_id": "office-agent",
            "merchant": "Demo Office Shop",
            "items": [{"name": "Paper crate", "price_eur": 210.0, "qty": 1, "category": "office"}],
        },
    ).json()
    assert res["decision"] == "refused"
    assert "Would leave your bank balance at €40.00, below your €50.00 safety buffer" in res["reasons"]

    events = client.get("/events").json()
    matching = [o for o in events["orders"] if o["order_id"] == res["order_id"]]
    assert len(matching) == 1
    assert matching[0]["payment_intent_id"] is None


def test_api_mandate_defaults_min_balance_to_50(client):
    post_res = client.post("/mandate", json={"cap_eur": 300, "auto_approve_under_eur": 50})
    assert post_res.status_code == 200

    get_res = client.get("/mandate/office-agent")
    assert get_res.status_code == 200
    assert get_res.json()["min_balance_eur"] == 50.0
