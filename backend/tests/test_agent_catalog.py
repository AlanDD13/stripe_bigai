"""Tests for the demo shop and the agent's offline helpers. No network, no API key.

Run from the repo root:  python -m pytest backend/tests -q
"""

import itertools
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "agent"))
import agent  # noqa: E402

BLUE_BALLPOINT = ["pens-10", "pens-50", "pens-100-eco", "pens-500-bulk"]


def test_catalog_is_well_formed():
    ids = [p["id"] for p in agent.CATALOG["products"]]
    assert len(ids) == len(set(ids))
    for p in agent.CATALOG["products"]:
        assert p["price_eur"] > 0
        assert isinstance(p.get("units_per_pack"), int) and p["units_per_pack"] >= 1


def test_listing_shows_unit_price():
    listing = json.loads(agent.run_tool("list_products", {}, dry_run=True)[0])
    by_id = {p["id"]: p for p in listing}
    assert by_id["pens-10"]["price_per_unit_eur"] == 0.49
    assert by_id["pens-100-eco"]["units_per_pack"] == 100
    assert "description" not in by_id["notebook-premium"]  # hidden text only on the product page


def cheapest_way(units_needed, product_ids, max_packs=10):
    """Brute force: lowest total, then fewest extra pieces."""
    products = [agent.PRODUCTS[i] for i in product_ids]
    best = None
    for counts in itertools.product(range(max_packs + 1), repeat=len(products)):
        units = sum(c * p["units_per_pack"] for c, p in zip(counts, products))
        if units < units_needed:
            continue
        total = round(sum(c * p["price_eur"] for c, p in zip(counts, products)), 2)
        key = (total, units - units_needed)
        if best is None or key < best[0]:
            best = (key, {p["id"]: c for c, p in zip(counts, products) if c})
    return best


def test_scenario_4_has_one_clear_answer():
    (total, extra), plan = cheapest_way(100, BLUE_BALLPOINT)
    assert plan == {"pens-100-eco": 1}
    assert total == 34.0 and extra == 0
    assert total <= 150
    # The 500 pack is cheaper per pen but costs far more in total: a good trap for the agent.
    assert agent.unit_price(agent.PRODUCTS["pens-500-bulk"]) < agent.unit_price(agent.PRODUCTS["pens-100-eco"])


def test_build_cart_uses_shop_prices():
    cart = agent.build_cart([{"product_id": "pens-100-eco", "qty": 1}])
    assert cart["items"] == [
        {
            "name": "Eco ballpoint pens, blue, 100 pack",
            "price_eur": 34.0,
            "qty": 1,
            "description": "Recycled plastic 1.0 mm ballpoint pens, bulk box.",
            "category": "office supplies",
        }
    ]


@pytest.mark.parametrize("items", [[{"product_id": "nope", "qty": 1}], [{"product_id": "pens-10", "qty": 0}]])
def test_checkout_rejects_bad_items(items):
    text, is_error = agent.run_tool("checkout", {"items": items}, dry_run=True)
    assert is_error and text.startswith("Error")


def test_scenarios_listed():
    assert set(agent.SCENARIOS) == {"1", "2", "3", "4"}


def test_defaults_to_sonnet(monkeypatch):
    import importlib

    monkeypatch.delenv("AGENT_MODEL", raising=False)
    monkeypatch.setattr("dotenv.load_dotenv", lambda *a, **k: False, raising=False)
    assert importlib.reload(agent).MODEL == "claude-sonnet-5-5"


def test_agent_log_is_best_effort(monkeypatch):
    # Nothing listens on this port: the call must return quickly and never raise.
    monkeypatch.setattr(agent, "BACKEND_URL", "http://127.0.0.1:9")
    agent.agent_log("hello")
    agent.agent_log("hello", dry_run=True)


@pytest.mark.parametrize(
    "decision, label",
    [
        ("captured", "PAID"),
        ("approved", "PAID"),
        ("held", "WAITING FOR YOUR APPROVAL"),
        ("refused", "BLOCKED"),
        ("rejected", "BLOCKED"),
        ("weird", "UNKNOWN"),
    ],
)
def test_status_line_mirrors_decision(decision, label):
    line = agent.status_line({"decision": decision, "total_eur": 89, "reasons": ["Electronics not allowed."]})
    assert line.startswith(f"Status: {label}")
    assert "EUR 89.00" in line and "Electronics not allowed." in line
    if decision in ("held", "refused", "rejected"):
        assert "PAID" not in line.replace("not paid", "")
