"""Stripe payments. Owner: platonyesin-dev.

STUB: returns fake PaymentIntent ids so everyone can build against the API.
Replace the bodies with real Stripe test-mode calls; keep the signatures.
Real version: PaymentIntent.create(..., capture_method="manual",
payment_method="pm_card_visa", confirm=True,
automatic_payment_methods={"enabled": True, "allow_redirects": "never"}).
"""
import uuid


def hold(amount_cents: int, currency: str, metadata: dict) -> str:
    """Reserve money without taking it. Returns the PaymentIntent id."""
    return "pi_stub_" + uuid.uuid4().hex[:12]


def capture(pi_id: str) -> str:
    """Take the reserved money. Returns the new status."""
    return "succeeded"


def cancel(pi_id: str) -> str:
    """Release the reserved money. Returns the new status."""
    return "canceled"
