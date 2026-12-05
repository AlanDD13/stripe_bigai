"""Read the OBP demo account or replay its recorded sandbox response."""

import hashlib
import json
import math
import os
from contextvars import ContextVar
from functools import lru_cache
from pathlib import Path
from threading import Lock
from typing import Optional
from urllib.parse import quote

import httpx


_SANDBOX = "https://apisandbox.openbankproject.com"
_FIXTURE = Path(__file__).with_name("obp_demo_response.json")
_STUB_BALANCE = {"amount": 250.00, "currency": "EUR"}
_STUB_TRANSACTIONS = (
    {"description": "Coffee beans - Lavazza", "amount": -14.50, "currency": "EUR"},
    {"description": "Salary", "amount": 1800.00, "currency": "EUR"},
)
# Bank and account routing for the synthetic payee in the SpendLock demo bank.
_DEMO_MERCHANT_ROUTES = {("sl.26.it", "AccountNumber", "2612050001"): "officedepot.example"}
_client = httpx.Client(timeout=3.0, follow_redirects=False)
_login_lock = Lock()
_balance_source: ContextVar[Optional[str]] = ContextVar("obp_balance_source", default=None)


class SandboxUnavailable(RuntimeError):
    """The sandbox could not answer a valid request."""


def _credentials() -> tuple[str, str, str]:
    return tuple(os.getenv(name, "") for name in ("OBP_USERNAME", "OBP_PASSWORD", "OBP_CONSUMER_KEY"))


def _configured_mode() -> str:
    configured = os.getenv("OBP_MODE", "").strip().lower()
    if configured in {"stub", "fallback", "live"}:
        return configured
    if configured:
        raise ValueError("OBP_MODE must be live, fallback or stub")
    return "live" if any(_credentials()) or os.getenv("OBP_DIRECT_LOGIN_TOKEN") else "stub"


def mode() -> str:
    """Report the source of the balance read in this request, or the configured mode."""
    configured = _configured_mode()
    return (_balance_source.get() or configured) if configured == "live" else configured


def _send(method: str, path: str, auth: str, *, params=None) -> httpx.Response:
    base = os.getenv("OBP_BASE_URL", _SANDBOX).strip().rstrip("/")
    if base != _SANDBOX:
        raise ValueError("OBP_BASE_URL must point to the official demo sandbox")
    try:
        response = _client.request(method, base + path, headers={"DirectLogin": auth}, params=params)
    except (httpx.NetworkError, httpx.TimeoutException, httpx.RemoteProtocolError) as error:
        raise SandboxUnavailable("OBP sandbox connection failed") from error
    if response.status_code == 429 or 500 <= response.status_code < 600:
        raise SandboxUnavailable(f"OBP sandbox returned HTTP {response.status_code}")
    return response


@lru_cache(maxsize=1)
def _login(username: str, password: str, consumer_key: str) -> str:
    if not all((username, password, consumer_key)):
        raise ValueError("OBP DirectLogin credentials are incomplete")
    fields = {"username": username, "password": password, "consumer_key": consumer_key}
    auth = ", ".join(f"{key}={json.dumps(value)}" for key, value in fields.items())
    response = _send("POST", "/obp/v6.0.0/my/logins/direct", auth)
    response.raise_for_status()
    token = response.json().get("token")
    if not isinstance(token, str) or not token:
        raise ValueError("OBP did not return a DirectLogin token")
    return token


def _read(path: str, *, params=None) -> dict:
    credentials = _credentials()
    with _login_lock:
        token = os.getenv("OBP_DIRECT_LOGIN_TOKEN", "").strip() or _login(*credentials)
    response = _send("GET", path, f"token={json.dumps(token)}", params=params)
    if response.status_code == 401 and all(credentials):
        with _login_lock:
            if _login(*credentials) == token:
                _login.cache_clear()
            token = _login(*credentials)
        response = _send("GET", path, f"token={json.dumps(token)}", params=params)
    response.raise_for_status()
    return response.json()


def _account_ids(account_id: Optional[str]) -> tuple[str, str]:
    bank = os.getenv("OBP_BANK_ID", "").strip()
    account = (account_id or os.getenv("OBP_ACCOUNT_ID", "")).strip()
    return bank, account


def _segments(bank: str, account: str) -> tuple[str, str]:
    if not bank or not account or bank in {".", ".."} or account in {".", ".."}:
        raise ValueError("OBP bank and account IDs must be configured")
    return quote(bank, safe=""), quote(account, safe="")


def _recording(bank: str, account: str) -> dict:
    recording = json.loads(_FIXTURE.read_text(encoding="utf-8"))
    if bank or account:
        reference = hashlib.sha256(f"{bank}/{account}".encode()).hexdigest()
        if reference != recording["account_ref"]:
            raise ValueError("The OBP recording belongs to a different account")
    return recording


def _amount(value: dict) -> dict:
    amount = float(value["amount"])
    currency = value["currency"]
    if not math.isfinite(amount) or not isinstance(currency, str) or not currency:
        raise ValueError("OBP returned an invalid amount or currency")
    return {"amount": amount, "currency": currency}


def get_balance(account_id: Optional[str]) -> dict:
    source = _configured_mode()
    _balance_source.set(source)
    if source == "stub":
        return _STUB_BALANCE.copy()

    bank, account = _account_ids(account_id)
    if source == "live":
        bank_path, account_path = _segments(bank, account)
        try:
            payload = _read(f"/obp/v5.1.0/my/banks/{bank_path}/accounts/{account_path}/account")
        except SandboxUnavailable:
            payload = _recording(bank, account)
            _balance_source.set("fallback")
    else:
        payload = _recording(bank, account)

    balance = _amount(payload["balance"])
    if balance["currency"] != "EUR":
        raise ValueError("SpendLock requires a EUR bank balance")
    return balance


def get_recent_transactions(account_id: Optional[str], limit: int = 10) -> list[dict]:
    if limit <= 0:
        return []
    if _configured_mode() == "stub":
        return [row.copy() for row in _STUB_TRANSACTIONS[:limit]]

    return [
        {"description": row["details"].get("description") or "", **_amount(row["details"]["value"])}
        for row in _recent_transaction_rows(account_id, limit)
    ]


def get_known_merchants(account_id: Optional[str]) -> list[str]:
    """Return demo merchant domains matched to the payees of outgoing OBP payments."""
    if _configured_mode() == "stub":
        return []

    known = set()
    for row in _recent_transaction_rows(account_id, limit=100):
        counterparty = row.get("other_account") or {}
        bank = counterparty.get("bank_routing") or {}
        if bank.get("scheme") != "OBP":
            continue
        payment = _amount(row["details"]["value"])
        if payment["amount"] >= 0 or payment["currency"] != "EUR":
            continue
        for route in counterparty.get("account_routings") or []:
            domain = _DEMO_MERCHANT_ROUTES.get((bank.get("address"), route.get("scheme"), route.get("address")))
            if domain:
                known.add(domain)
    return sorted(known)


def _recent_transaction_rows(account_id: Optional[str], limit: int) -> list[dict]:
    bank, account = _account_ids(account_id)
    if _configured_mode() == "live":
        bank_path, account_path = _segments(bank, account)
        try:
            payload = _read(
                f"/obp/v4.0.0/banks/{bank_path}/accounts/{account_path}/owner/transactions",
                params={"limit": limit},
            )
        except SandboxUnavailable:
            payload = _recording(bank, account)
    else:
        payload = _recording(bank, account)

    return payload["transactions"][:limit]
