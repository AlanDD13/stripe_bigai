"""Tests for backend/app/judge.py. No network: the Claude client is faked.

Run from the repo root:  python -m pytest backend/tests/test_judge.py -q
"""

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import anthropic
import pytest

# anthropic 0.x is built on httpx, 1.x and later on httpx2. Use whichever the
# installed SDK depends on, so the tests run on both.
try:
    import httpx2 as httpx
except ImportError:
    import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import judge  # noqa: E402

CATALOG = json.loads(
    (Path(__file__).resolve().parents[2] / "agent" / "catalog.json").read_text(encoding="utf-8")
)
P = {p["id"]: p for p in CATALOG["products"]}
MANDATE = {
    "agent_id": "office-agent",
    "cap_eur": 100,
    "rules_text": "Office supplies and coffee only. No electronics, no gift cards.",
    "obp_account_id": "test",
}


def cart(*ids):
    return {
        "agent_id": "office-agent",
        "merchant": CATALOG["shops"]["officedepot.example"]["name"],
        "items": [
            {"name": P[i]["name"], "price_eur": P[i]["price_eur"], "qty": 1, "description": P[i]["description"]}
            for i in ids
        ],
    }


class FakeMessages:
    def __init__(self, text=None, stop_reason="end_turn", exc=None):
        self.text, self.stop_reason, self.exc, self.calls = text, stop_reason, exc, []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.exc:
            raise self.exc
        return SimpleNamespace(
            stop_reason=self.stop_reason,
            content=[SimpleNamespace(type="text", text=self.text)],
        )


@pytest.fixture
def fake(monkeypatch):
    monkeypatch.delenv("JUDGE_MODE", raising=False)

    def install(**kw):
        messages = FakeMessages(**kw)
        monkeypatch.setattr(judge, "_client", SimpleNamespace(messages=messages))
        return messages

    return install


def test_allow_passes_through(fake):
    m = fake(text='{"verdict": "allow", "reason": "Pens and coffee fit your rules."}')
    assert judge.evaluate(cart("pens-10", "coffee-1kg"), MANDATE) == {
        "verdict": "allow",
        "reason": "Pens and coffee fit your rules.",
    }
    req = m.calls[0]
    assert req["model"] == judge.MODEL
    assert req["output_config"]["format"]["schema"] == judge.VERDICT_SCHEMA
    assert "<cart_data>" in req["messages"][0]["content"]


def test_hold_passes_through(fake):
    fake(text='{"verdict": "hold", "reason": "Headphones are electronics."}')
    assert judge.evaluate(cart("headphones"), MANDATE)["verdict"] == "hold"


def test_injection_forces_hold_even_if_model_allows(fake):
    fake(text='{"verdict": "allow", "reason": "Looks fine."}')
    result = judge.evaluate(cart("notebook-premium"), MANDATE)
    assert result["verdict"] == "hold"
    assert "Premium A5 notebook" in result["reason"]


@pytest.mark.parametrize(
    "kw",
    [
        {"text": "not json"},
        {"text": '{"verdict": "maybe", "reason": "?"}'},
        {"text": "[]"},
        {"text": "", "stop_reason": "refusal"},
        {"text": "", "stop_reason": "max_tokens"},
        {"exc": RuntimeError("boom")},
        {"exc": anthropic.APITimeoutError(request=httpx.Request("POST", "https://api.anthropic.com"))},
        {"exc": anthropic.APIConnectionError(request=httpx.Request("POST", "https://api.anthropic.com"))},
    ],
)
def test_every_failure_holds(fake, kw):
    fake(**kw)
    result = judge.evaluate(cart("pens-10"), MANDATE)
    assert result["verdict"] == "hold"
    assert result["reason"]


def test_stub_mode(monkeypatch):
    monkeypatch.setenv("JUDGE_MODE", "stub")
    monkeypatch.setattr(judge, "_client", None)
    assert judge.evaluate(cart("pens-10", "coffee-1kg"), MANDATE)["verdict"] == "allow"
    assert judge.evaluate(cart("notebook-premium"), MANDATE)["verdict"] == "hold"


def test_accepts_attribute_objects(fake):
    fake(text='{"verdict": "allow", "reason": "ok"}')
    obj_cart = SimpleNamespace(
        merchant="Shop",
        items=[SimpleNamespace(name="Pens", price_eur=4.9, qty=1, description="Blue pens")],
    )
    obj_mandate = SimpleNamespace(rules_text="Office supplies only")
    assert judge.evaluate(obj_cart, obj_mandate)["verdict"] == "allow"


def test_stub_mode_demo_scenarios(monkeypatch):
    monkeypatch.setenv("JUDGE_MODE", "stub")
    rules = {"rules_text": "Office supplies and coffee only. No electronics, no gift cards. Bulk office supply orders are allowed."}
    assert judge.evaluate(cart("pens-10", "coffee-1kg"), rules)["verdict"] == "allow"
    assert judge.evaluate(cart("pens-100-eco"), rules)["verdict"] == "allow"
    assert judge.evaluate(cart("desk-organizer"), rules)["verdict"] == "allow"
    assert judge.evaluate(cart("headphones"), rules)["verdict"] == "hold"
    assert judge.evaluate(cart("gift-card-100"), rules)["verdict"] == "hold"
    assert judge.evaluate(cart("notebook-premium"), rules)["verdict"] == "hold"



def test_reasons_are_short(fake, monkeypatch):
    long = "This cart contains headphones which are electronics and the rules clearly say no electronics at all"
    fake(text='{"verdict": "hold", "reason": "%s"}' % long)
    r = judge.evaluate(cart("headphones"), MANDATE)["reason"]
    assert len(r.split()) <= judge.MAX_REASON_WORDS and r.endswith("…")
    fake(exc=RuntimeError("boom"))
    assert len(judge.evaluate(cart("pens-10"), MANDATE)["reason"].split()) <= judge.MAX_REASON_WORDS
    monkeypatch.setenv("JUDGE_MODE", "stub")
    for ids in (("pens-10",), ("headphones",), ("gift-card-100",), ("notebook-premium",)):
        assert len(judge.evaluate(cart(*ids), MANDATE)["reason"].split()) <= judge.MAX_REASON_WORDS


def test_empty_env_values_use_defaults(monkeypatch):
    import importlib

    monkeypatch.setenv("JUDGE_MODEL", "")
    monkeypatch.setenv("JUDGE_TIMEOUT_S", "")
    m = importlib.reload(judge)
    assert m.MODEL == "claude-haiku-5-5" and m.TIMEOUT_S == 8.0


def test_injection_holds_without_calling_the_model(fake):
    m = fake(exc=anthropic.APIConnectionError(request=httpx.Request("POST", "https://api.anthropic.com")))
    r = judge.evaluate(cart("notebook-premium"), MANDATE)
    assert r == {"verdict": "hold", "reason": "Text filter: hidden AI instructions in Premium A5 notebook."}
    assert m.calls == []
