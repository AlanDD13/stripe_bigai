"""Open Bank Project sandbox. Owner: platonyesin-dev.

STUB: returns fixed data. Replace with DirectLogin + real sandbox calls;
keep the signatures. If OBP is down, fall back to a saved real response.
"""
from typing import List, Optional


def get_balance(account_id: Optional[str]) -> dict:
    return {"amount": 250.00, "currency": "EUR"}


def get_recent_transactions(account_id: Optional[str], limit: int = 10) -> List[dict]:
    return [
        {"description": "Coffee beans - Lavazza", "amount": -14.50, "currency": "EUR"},
        {"description": "Salary", "amount": 1800.00, "currency": "EUR"},
    ][:limit]
