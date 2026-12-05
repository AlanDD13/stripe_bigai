"""OBP merchant trust depends on an outgoing debit to a known sandbox payee."""

import pytest

from app import obp_svc


def test_live_history_uses_payee_routing_and_deduplicates(monkeypatch):
    monkeypatch.setenv("OBP_MODE", "live")
    monkeypatch.setenv("OBP_BANK_ID", "sl.26.it")
    monkeypatch.setenv("OBP_ACCOUNT_ID", "demo-account")

    def row(amount, bank="sl.26.it", routing="2612050001"):
        return {
            "details": {"description": "Office Depot", "value": {"amount": amount, "currency": "EUR"}},
            "other_account": {
                "bank_routing": {"scheme": "OBP", "address": bank},
                "account_routings": [{"scheme": "AccountNumber", "address": routing}],
            },
        }

    def read(path, *, params):
        assert path.endswith("/banks/sl.26.it/accounts/demo-account/owner/transactions")
        assert params == {"limit": 100}
        return {"transactions": [row("4.00"), row("-4.00"), row("-6.00")]}

    monkeypatch.setattr(obp_svc, "_read", read)
    assert obp_svc.get_known_merchants(None) == ["officedepot.example"]

    # An incoming payment, a matching account number at another bank, and a
    # familiar description on the wrong payee do not create trust.
    monkeypatch.setattr(obp_svc, "_read", lambda *a, **k: {
        "transactions": [row("4.00"), row("-4.00", bank="other-bank"), row("-6.00", routing="other-payee")]
    })
    assert obp_svc.get_known_merchants(None) == []


def test_recorded_history_identifies_office_depot(monkeypatch):
    monkeypatch.setenv("OBP_MODE", "fallback")
    monkeypatch.delenv("OBP_BANK_ID", raising=False)
    monkeypatch.delenv("OBP_ACCOUNT_ID", raising=False)
    assert obp_svc.get_known_merchants(None) == ["officedepot.example"]
    assert sorted(row["amount"] for row in obp_svc.get_recent_transactions(None)) == [-6.0, -4.0, 10.0, 250.0]
    with pytest.raises(ValueError, match="different account"):
        obp_svc.get_known_merchants("another-account")


def test_stub_history_does_not_create_merchant_trust(monkeypatch):
    monkeypatch.setenv("OBP_MODE", "stub")
    assert obp_svc.get_known_merchants(None) == []
