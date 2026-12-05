"""Manual-capture Stripe test payments for SpendLock."""

import os
import uuid
from typing import Optional

import stripe


def _test_key() -> Optional[str]:
    key = os.getenv("STRIPE_SECRET_KEY", "").strip()
    if key.startswith(("sk_live_", "rk_live_")):
        raise ValueError("Live Stripe keys are not supported")
    if os.getenv("STRIPE_MODE", "").strip().lower() == "stub":
        return None
    if key.startswith("sk_test_") and key != "sk_test_xxx":
        return key
    return None


def mode() -> str:
    return "test" if _test_key() else "stub"


def hold(amount_cents: int, currency: str, metadata: dict) -> str:
    """Authorize the exact amount and return the uncaptured intent ID."""
    key = _test_key()
    if key is None:
        return f"pi_stub_{uuid.uuid4().hex[:12]}"

    intent = stripe.PaymentIntent.create(
        amount=amount_cents,
        currency=currency.lower(),
        metadata=metadata,
        capture_method="manual",
        payment_method="pm_card_visa",
        confirm=True,
        automatic_payment_methods={"enabled": True, "allow_redirects": "never"},
        api_key=key,
        # One key per SpendLock order: a network retry of this call cannot authorize twice.
        idempotency_key=f"spendlock-hold-{metadata.get('order_id') or uuid.uuid4().hex}",
    )
    if intent.livemode or intent.status != "requires_capture":
        raise RuntimeError("Stripe did not return an uncaptured test PaymentIntent")
    return intent.id


def status(pi_id: str) -> Optional[str]:
    """The PaymentIntent's current status in Stripe, or None for a stub payment."""
    if pi_id.startswith("pi_stub_"):
        return None
    key = _test_key()
    if key is None:
        raise RuntimeError("A Stripe test key is required to read this PaymentIntent")
    intent = stripe.PaymentIntent.retrieve(pi_id, api_key=key)
    if intent.livemode:
        raise RuntimeError("Live PaymentIntents are not supported")
    return intent.status


def capture(pi_id: str) -> str:
    """Capture the held payment and return its confirmed status."""
    return _finish(pi_id, "capture", "succeeded")


def cancel(pi_id: str) -> str:
    """Release the held payment and return its confirmed status."""
    return _finish(pi_id, "cancel", "canceled")


def _finish(pi_id: str, action: str, expected: str) -> str:
    key = _test_key()
    if pi_id.startswith("pi_stub_"):
        return expected
    if key is None:
        raise RuntimeError("A Stripe test key is required to resolve this PaymentIntent")

    operation = stripe.PaymentIntent.capture if action == "capture" else stripe.PaymentIntent.cancel
    intent = operation(pi_id, api_key=key, idempotency_key=f"spendlock-{action}-{pi_id}")
    if intent.livemode or intent.status != expected:
        raise RuntimeError(f"Stripe did not confirm {action} for the test PaymentIntent")
    return intent.status
