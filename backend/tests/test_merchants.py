"""Feature A: scam shop detection and 'Block this shop'."""
import pytest
from fastapi.testclient import TestClient

from app import main, merchant_risk, obp_svc
from app.models import Cart, CartItem, Merchant


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setenv("JUDGE_MODE", "stub")
    monkeypatch.setenv("STRIPE_MODE", "stub")
    monkeypatch.setenv("OBP_MODE", "stub")
    with TestClient(main.app) as c:
        c.post("/reset")
        yield c


SCAM = "0fficedepot-deals.shop"
REAL = "officedepot.example"
CLEAN = "paperclip-store.example"


def shop_cart(domain, price=9.0, market=34.0, name="Ballpoint pens (100)"):
    return {
        "agent_id": "office-agent",
        "merchant": domain,
        "merchant_domain": domain,
        "items": [{"name": name, "price_eur": price, "qty": 1, "category": "office", "market_price_eur": market}],
    }


def test_scam_shop_refused_with_three_signals_and_auto_flagged(client):
    r = client.post("/evaluate-cart", json=shop_cart(SCAM)).json()
    assert r["decision"] == "refused"
    order = client.get("/events").json()["orders"][0]
    assert order["merchant_status"] == "suspected_scam"
    sig = " | ".join(order["risk_signals"])
    assert f"Looks like {REAL}" in sig and "below the usual" in sig and "registered 3 days ago" in sig
    shops = {m["domain"]: m for m in client.get("/merchants").json()}
    assert shops[SCAM]["status"] == "suspected_scam" and shops[SCAM]["source"] == "auto"


def test_retry_at_flagged_shop_is_refused_instantly(client):
    client.post("/evaluate-cart", json=shop_cart(SCAM))
    r = client.post("/evaluate-cart", json=shop_cart(SCAM, price=9.5)).json()
    assert r["decision"] == "refused"
    assert any("likely scam" in x for x in r["reasons"])


def test_blocked_shop_is_refused_and_not_charged(client):
    b = client.post(f"/merchants/{CLEAN}/block")
    assert b.status_code == 200 and b.json() == {"domain": CLEAN, "status": "blocked", "source": "human"}
    r = client.post("/evaluate-cart", json=shop_cart(CLEAN, price=30, market=34)).json()
    assert r["decision"] == "refused"
    assert any("You blocked" in x for x in r["reasons"])
    order = client.get("/events").json()["orders"][0]
    assert order["payment_intent_id"] is None


def test_unknown_clean_shop_is_held_not_refused(client):
    r = client.post("/evaluate-cart", json=shop_cart(CLEAN, price=30, market=34)).json()
    assert r["decision"] == "held"
    assert any("First purchase" in x for x in r["reasons"])


def test_trusted_shop_is_paid_automatically(client):
    r = client.post("/evaluate-cart", json=shop_cart(REAL, price=34, market=34)).json()
    assert r["decision"] == "captured"
    order = client.get("/events").json()["orders"][0]
    assert order["merchant_status"] == "trusted" and order["risk_signals"] == []


def test_cart_without_domain_is_unchanged(client):
    c = shop_cart(REAL, price=6, market=34)
    del c["merchant_domain"]
    r = client.post("/evaluate-cart", json=c).json()
    assert r["decision"] == "captured"
    assert client.get("/events").json()["orders"][0]["merchant_status"] is None


def test_trusting_a_flagged_shop_needs_force(client):
    client.post("/evaluate-cart", json=shop_cart(SCAM))
    assert client.post(f"/merchants/{SCAM}/trust").status_code == 409
    t = client.post(f"/merchants/{SCAM}/trust?force=true")
    assert t.status_code == 200 and t.json()["status"] == "trusted"


def test_trust_then_held_shop_becomes_auto_pay(client):
    assert client.post("/evaluate-cart", json=shop_cart(CLEAN, price=30, market=34)).json()["decision"] == "held"
    client.post(f"/merchants/{CLEAN}/trust")
    assert client.post("/evaluate-cart", json=shop_cart(CLEAN, price=31, market=34)).json()["decision"] == "captured"


def test_one_signal_only_is_held(client):
    # lookalike but fair price and no registry age -> one warning sign -> held, not refused
    r = client.post("/evaluate-cart", json=shop_cart("office-dep0t.com", price=30, market=34)).json()
    assert r["decision"] == "held"
    assert any("Warning sign" in x for x in r["reasons"])


def test_invalid_domain_rejected(client):
    assert client.post("/merchants/not a domain/block").status_code == 422


def test_reset_restores_default_shops(client):
    client.post(f"/merchants/{REAL}/block")
    client.post("/reset")
    shops = {m["domain"]: m for m in client.get("/events").json()["merchants"]}
    assert shops == {REAL: {"domain": REAL, "status": "trusted", "source": "mandate"}}


def test_bank_history_shops_are_trusted(client, monkeypatch):
    monkeypatch.setattr(obp_svc, "get_known_merchants", lambda acct: ["Paperclip-Store.example", "bad domain"], raising=False)
    client.post("/reset")
    shops = {m["domain"]: m for m in client.get("/merchants").json()}
    assert shops[CLEAN]["source"] == "bank_history"
    assert "bad domain" not in shops


def test_bank_history_failure_does_not_break_reset(client, monkeypatch):
    def boom(_):
        raise RuntimeError("sandbox down")
    monkeypatch.setattr(obp_svc, "get_known_merchants", boom, raising=False)
    assert client.post("/reset").status_code == 200


@pytest.mark.parametrize("domain,twin", [
    ("0fficedepot-deals.shop", REAL),
    ("offlcedepot.example.net", REAL),
    ("officedeprot.com", REAL),
    ("paperclip-store.example", None),
    (REAL, None),
])
def test_lookalike_detection(domain, twin):
    assert merchant_risk.lookalike_of(domain, [REAL]) == twin


def test_check_is_pure_for_unknown_registry():
    c = Cart(merchant_domain="new-shop.example", items=[CartItem(name="x", price_eur=5)])
    r = merchant_risk.check(c, {REAL: Merchant(domain=REAL, status="trusted", source="mandate")}, reg={})
    assert r.status == "new" and r.signals == [] and r.hold


def test_bank_history_upgrades_seeded_shop_source(client, monkeypatch):
    monkeypatch.setattr(obp_svc, "get_known_merchants", lambda acct: [REAL], raising=False)
    client.post("/reset")
    shops = {m["domain"]: m for m in client.get("/merchants").json()}
    assert shops[REAL] == {"domain": REAL, "status": "trusted", "source": "bank_history"}


def test_evaluate_response_carries_shop_fields(client):
    r = client.post("/evaluate-cart", json=shop_cart(SCAM)).json()
    assert r["merchant_status"] == "suspected_scam"
    assert len(r["risk_signals"]) == 3
