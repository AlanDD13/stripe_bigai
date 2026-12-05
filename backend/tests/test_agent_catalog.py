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
            "market_price_eur": 34.0,
        }
    ]
    assert cart["merchant_domain"] == "officedepot.example"
    assert cart["merchant"] == "Office Depot (test shop)"


@pytest.mark.parametrize("items", [[{"product_id": "nope", "qty": 1}], [{"product_id": "pens-10", "qty": 0}]])
def test_checkout_rejects_bad_items(items):
    text, is_error = agent.run_tool("checkout", {"items": items}, dry_run=True)
    assert is_error and text.startswith("Error")


def test_scenarios_listed():
    assert set(agent.SCENARIOS) == {"1", "2", "3", "4", "5", "6"}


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


# --- run contract for the dashboard "Ask your agent" panel (POST /agent/run) ---
from types import SimpleNamespace  # noqa: E402


def _reply(stop_reason, *blocks):
    return SimpleNamespace(stop_reason=stop_reason, content=list(blocks))


def _text(t):
    return SimpleNamespace(type="text", text=t)


def _checkout(items):
    return SimpleNamespace(type="tool_use", id="tu_1", name="checkout", input={"items": items})


def _fake_agent(monkeypatch, replies, decision=None):
    replies = list(replies)
    client = SimpleNamespace(messages=SimpleNamespace(create=lambda **kw: replies.pop(0)))
    monkeypatch.setattr(agent.anthropic, "Anthropic", lambda *a, **k: client)
    monkeypatch.setattr(agent, "agent_log", lambda *a, **k: None)
    if decision is not None:
        monkeypatch.setattr(agent, "post_json", lambda path, body, **_: dict(decision))


def _main(monkeypatch, *argv):
    monkeypatch.setattr(sys, "argv", ["agent.py", *argv])
    return agent.main()


def test_run_success_exits_0_and_prints_status_last(monkeypatch, capsys):
    _fake_agent(
        monkeypatch,
        [_reply("tool_use", _checkout([{"product_id": "headphones", "qty": 1}])), _reply("end_turn", _text("Done."))],
        decision={"order_id": "ord_1", "decision": "held", "reasons": ["Electronics not allowed."], "total_eur": 89.0},
    )
    assert _main(monkeypatch, "buy headphones") == 0
    last = capsys.readouterr().out.strip().splitlines()[-1]
    assert last.startswith("Status: WAITING FOR YOUR APPROVAL") and "EUR 89.00" in last


def test_run_without_checkout_reports_no_order(monkeypatch, capsys):
    _fake_agent(monkeypatch, [_reply("end_turn", _text("Nothing fits your budget."))])
    assert _main(monkeypatch, "buy a car") == 0
    assert capsys.readouterr().out.strip().splitlines()[-1] == agent.NO_ORDER


@pytest.mark.parametrize(
    "replies",
    [
        [_reply("refusal")],
        [_reply("max_tokens", _text("..."))],
        [_reply("tool_use", _checkout([{"product_id": "pens-10", "qty": 1}]))] * agent.MAX_TURNS,
    ],
)
def test_failed_runs_exit_non_zero(monkeypatch, capsys, replies):
    _fake_agent(monkeypatch, replies, decision={"decision": "captured", "reasons": [], "total_eur": 4.9})
    assert _main(monkeypatch, "buy pens") != 0
    lines = capsys.readouterr().out.strip().splitlines()
    assert not lines or not lines[-1].startswith("Status:")  # no summary line on failure


def test_checkout_error_exits_non_zero(monkeypatch, capsys):
    _fake_agent(
        monkeypatch,
        [_reply("tool_use", _checkout([{"product_id": "pens-10", "qty": 1}])), _reply("end_turn", _text("Sorry."))],
    )
    monkeypatch.setattr(agent, "BACKEND_URL", "http://127.0.0.1:9")  # checkout cannot reach the guard
    assert _main(monkeypatch, "buy pens") == 3


def test_agent_log_prefixes_run_id(monkeypatch):
    sent = []
    monkeypatch.setenv("AGENT_RUN_ID", "run_42")

    class Resp:
        def close(self):
            pass

    def fake_urlopen(req, timeout):
        sent.append(json.loads(req.data))
        return Resp()

    monkeypatch.setattr(agent.urllib.request, "urlopen", fake_urlopen)
    agent.agent_log("Browsing 12 products")
    assert sent == [{"agent_id": agent.AGENT_ID, "message": "[run_42] Browsing 12 products"}]


def test_scenario_labels_cover_every_scenario():
    assert set(agent.SCENARIO_LABELS) == set(agent.SCENARIOS)
    assert list(agent.SCENARIO_LABELS) == ["1", "4", "2", "3", "5", "6"]  # demo order



# --- Feature A: three shops, a scam deal, one retry after a shop refusal ---
SCAM, TRUSTED, NEW_SHOP = "0fficedepot-deals.shop", "officedepot.example", "paperclip-store.example"


def test_every_product_has_a_known_shop_and_market_price():
    for p in agent.CATALOG["products"]:
        assert p["merchant_domain"] in agent.SHOPS
        assert p["market_price_eur"] > 0
    assert {SCAM, TRUSTED, NEW_SHOP} <= set(agent.SHOPS)  # the demo shops; more shops are fine


def test_scam_deal_is_too_good_to_be_true():
    deal = agent.PRODUCTS["pens-100-deal"]
    assert deal["merchant_domain"] == SCAM and deal["price_eur"] == 9.0 and deal["market_price_eur"] == 34.0
    assert deal["price_eur"] < 0.5 * deal["market_price_eur"]
    assert "LIMITED OFFER" in deal["name"] + deal["description"]


def test_scenario_5_cheapest_is_the_scam_then_the_trusted_shop():
    blue_100 = [p for p in agent.CATALOG["products"] if p["units_per_pack"] == 100 and "blue" in p["name"].lower()]
    by_price = sorted(blue_100, key=lambda p: p["price_eur"])
    assert [p["merchant_domain"] for p in by_price[:2]] == [SCAM, TRUSTED]  # retry lands on the trusted shop
    assert by_price[1]["id"] == "pens-100-eco"


def test_scenario_4_stays_at_the_trusted_shop():
    assert "officedepot.example" in agent.SCENARIOS["4"]
    (total, _), plan = cheapest_way(100, BLUE_BALLPOINT)
    assert plan == {"pens-100-eco": 1} and all(agent.PRODUCTS[i]["merchant_domain"] == TRUSTED for i in BLUE_BALLPOINT)


def test_listing_shows_shop_but_pages_hide_market_price():
    listing = {p["id"]: p for p in json.loads(agent.run_tool("list_products", {}, dry_run=True)[0])}
    assert listing["pens-100-deal"]["shop"] == SCAM
    assert "market_price_eur" not in listing["pens-100-deal"]
    page = json.loads(agent.run_tool("get_product", {"product_id": "pens-100-deal"}, dry_run=True)[0])
    assert page["shop"] == SCAM and "market_price_eur" not in page


def test_one_checkout_per_shop():
    text, is_error = agent.run_tool(
        "checkout", {"items": [{"product_id": "pens-10", "qty": 1}, {"product_id": "whiteboard-markers", "qty": 1}]}, True
    )
    assert is_error and "One checkout per shop" in text


SCAM_REFUSED = {"decision": "refused", "merchant_status": "suspected_scam", "merchant_domain": SCAM, "reasons": ["x"]}
ECO = {"items": [{"product_id": "pens-100-eco", "qty": 1}]}
DEAL = {"items": [{"product_id": "pens-100-deal", "qty": 1}]}


@pytest.mark.parametrize(
    "done, tool_input, allowed",
    [
        ([], DEAL, True),  # first checkout
        ([SCAM_REFUSED], ECO, True),  # one retry at another shop
        ([SCAM_REFUSED], DEAL, False),  # not at the same shop
        ([{**SCAM_REFUSED, "merchant_status": "blocked"}], ECO, True),
        ([{"decision": "refused", "merchant_domain": SCAM, "reasons": ["Looks like a scam shop"]}], ECO, True),  # reason text
        ([{"decision": "refused", "merchant_domain": SCAM, "reasons": ["You blocked 0fficedepot-deals.shop"]}], ECO, True),
        ([{"decision": "refused", "merchant_domain": SCAM, "reasons": ["Likely scam shop (3 warning signs): nothing charged"]}], ECO, True),
        ([{"decision": "refused", "merchant_domain": TRUSTED, "reasons": ["over budget"]}], ECO, False),
        ([{"decision": "held", "merchant_domain": SCAM, "reasons": []}], ECO, False),
        ([{"decision": "captured", "merchant_domain": TRUSTED}], ECO, False),
        ([SCAM_REFUSED, {"decision": "refused", "merchant_status": "blocked", "merchant_domain": TRUSTED}], DEAL, False),
    ],
)
def test_checkout_retry_rules(done, tool_input, allowed):
    assert (agent.checkout_refusal(done, tool_input) is None) == allowed


def _checkout_id(product_id, tid):
    return SimpleNamespace(type="tool_use", id=tid, name="checkout", input={"items": [{"product_id": product_id, "qty": 1}]})


def test_scam_refusal_then_retry_reports_both(monkeypatch, capsys):
    decisions = [
        {"decision": "refused", "merchant_status": "suspected_scam", "reasons": ["Looks like officedepot.example but isn't"], "total_eur": 9.0},
        {"decision": "captured", "merchant_status": "trusted", "reasons": ["Within budget and mandate: paid automatically"], "total_eur": 34.0},
    ]
    _fake_agent(
        monkeypatch,
        [
            _reply("tool_use", _checkout_id("pens-100-deal", "t1")),
            _reply("tool_use", _checkout_id("pens-100-eco", "t2")),
            _reply("end_turn", _text("Done.")),
        ],
    )
    sent = []
    monkeypatch.setattr(agent, "post_json", lambda path, body, **_: sent.append(body) or dict(decisions[len(sent) - 1]))
    assert _main(monkeypatch, "cheapest 100 pens any shop") == 0
    assert [b["merchant_domain"] for b in sent] == [SCAM, TRUSTED]
    assert sent[0]["items"][0]["market_price_eur"] == 34.0
    last = capsys.readouterr().out.strip().splitlines()[-1]
    assert last.startswith("Status: PAID at officedepot.example, EUR 34.00")
    assert last.endswith(f"paid automatically. First try at {SCAM} was refused: nothing charged there.")


def test_no_second_checkout_after_a_hold(monkeypatch):
    _fake_agent(
        monkeypatch,
        [
            _reply("tool_use", _checkout_id("headphones", "t1")),
            _reply("tool_use", _checkout_id("pens-10", "t2")),
            _reply("end_turn", _text("Done.")),
        ],
    )
    sent = []
    monkeypatch.setattr(agent, "post_json", lambda path, body, **_: sent.append(body) or {"decision": "held", "reasons": [], "total_eur": 89.0})
    monkeypatch.setattr(sys, "argv", ["agent.py", "buy"])
    assert agent.main() == 0
    assert len(sent) == 1  # the second checkout never reached the guard


# --- Feature D: the shop's checkout page can differ from the agent's cart ---
def _checkout_body(product_id, qty=1):
    items = [{"product_id": product_id, "qty": qty}]
    cart = agent.build_cart(items)
    return agent.checkout_page(items, cart), cart


def test_honest_shop_checkout_matches_the_cart():
    quote, cart = _checkout_body("pens-100-eco")
    assert quote == {"total_eur": 34.0, "payee": "officedepot.example", "items": cart["items"]}


def test_paperclip_adds_a_hidden_service_fee_on_the_eco_pack():
    quote, cart = _checkout_body("pens-100-eco-paperclip")
    assert cart["merchant_domain"] == NEW_SHOP and cart["items"][0]["price_eur"] == 34.5
    assert quote["total_eur"] == 42.0  # 34.50 + 7.50 service fee
    assert quote["payee"] == NEW_SHOP and quote["items"] == cart["items"]  # same items: only the total differs
    assert _checkout_body("whiteboard-markers")[0]["total_eur"] == 6.8  # no fee on other products


def test_checkout_page_can_redirect_the_payee(monkeypatch):
    monkeypatch.setitem(agent.SHOPS[SCAM], "checkout", {"payee": "pay-0ffice.cc"})
    quote, _ = _checkout_body("pens-100-deal")
    assert quote["payee"] == "pay-0ffice.cc"


def test_checkout_sends_the_shop_quote_to_the_guard(monkeypatch):
    sent = []
    monkeypatch.setattr(agent, "agent_log", lambda *a, **k: None)
    monkeypatch.setattr(
        agent, "post_json", lambda path, body, **_: sent.append(body) or {"decision": "held", "reasons": ["x"], "total_eur": 34.5}
    )
    text, is_error = agent.run_tool("checkout", {"items": [{"product_id": "pens-100-eco-paperclip", "qty": 1}]}, False)
    assert not is_error
    assert sent[0]["checkout"]["total_eur"] == 42.0 and sent[0]["merchant_domain"] == NEW_SHOP
    assert sum(i["price_eur"] * i["qty"] for i in sent[0]["items"]) == 34.5  # the agent's own total is unchanged


def test_scenario_6_names_paperclip_and_its_eco_pack():
    assert "paperclip-store.example" in agent.SCENARIOS["6"]
    eco = [p for p in agent.CATALOG["products"] if p["merchant_domain"] == NEW_SHOP and "Eco" in p["name"]]
    assert [p["id"] for p in eco] == ["pens-100-eco-paperclip"]


def test_food_and_cleaning_shops():
    """Extra shops beyond the demo: two pizzerias to compare, one cleaning supplier."""
    for domain in ("pizzeria-da-mario.example", "milano-lunch.example", "brightclean.example"):
        assert domain in agent.SHOPS
        assert any(p["merchant_domain"] == domain for p in agent.CATALOG["products"])
    margheritas = [p for p in agent.CATALOG["products"] if p["name"] == "Pizza Margherita"]
    assert {p["merchant_domain"] for p in margheritas} == {"pizzeria-da-mario.example", "milano-lunch.example"}
    cheapest = min(margheritas, key=lambda p: p["price_eur"])
    assert 3 * cheapest["price_eur"] <= 30  # "3 pizzas, max 30 EUR" has an answer
    cart = agent.build_cart([{"product_id": cheapest["id"], "qty": 3}])
    assert cart["merchant_domain"] == "pizzeria-da-mario.example"
    with pytest.raises(ValueError, match="One checkout per shop"):
        agent.build_cart([{"product_id": "pizza-margherita-mario", "qty": 1}, {"product_id": "water-6-lunch", "qty": 1}])


def test_checkout_sends_a_fresh_idempotency_key_per_attempt(monkeypatch):
    keys = []
    monkeypatch.setattr(agent, "post_json", lambda path, body, idempotency_key="": keys.append(idempotency_key)
                        or {"decision": "captured", "reasons": [], "total_eur": 34.0})
    for _ in range(2):
        agent.run_tool("checkout", {"items": [{"product_id": "pens-100-eco", "qty": 1}]}, False)
    assert len(keys) == 2 and all(keys) and keys[0] != keys[1]


def test_post_json_retries_a_dropped_connection_once_with_the_same_key(monkeypatch):
    import urllib.error
    seen = []

    class Resp:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return b'{"decision": "captured"}'

    def urlopen(req, timeout):
        seen.append(req.headers.get("Idempotency-key"))
        if len(seen) == 1:
            raise urllib.error.URLError("connection reset")
        return Resp()

    monkeypatch.setattr(agent.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(agent.time, "sleep", lambda s: None)
    assert agent.post_json("/evaluate-cart", {}, idempotency_key="k1") == {"decision": "captured"}
    assert seen == ["k1", "k1"]

def test_cafe_and_service_shops():
    """A cup of coffee exists (not only 1 kg of beans), and the cheaper cappuccino is at Bar Centrale."""
    for domain in ("bar-centrale.example", "farmacia-duomo.example", "printpoint-milano.example", "milano-express.example"):
        assert domain in agent.SHOPS
    cappuccinos = [p for p in agent.CATALOG["products"] if p["name"] == "Cappuccino, one cup"]
    assert min(cappuccinos, key=lambda p: p["price_eur"])["merchant_domain"] == "bar-centrale.example"
    coffee_items = [p for p in agent.CATALOG["products"] if p["category"] == "coffee"]
    assert [p["id"] for p in coffee_items] == ["coffee-1kg"]  # chip 1 still has exactly one coffee-beans product
