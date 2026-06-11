"""
MatchSMB Stripe Client — Wrapper for Stripe API operations.

Handles payment intent creation, customer management, and webhook verification.
"""

import stripe
from typing import Optional, Dict, Any
from ..configs.settings import get_settings

settings = get_settings()
if settings.STRIPE_SECRET_KEY:
    stripe.api_key = settings.STRIPE_SECRET_KEY


class StripeClient:
    """Wrapper for Stripe API calls."""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.STRIPE_SECRET_KEY
        if self.api_key:
            stripe.api_key = self.api_key

    def create_customer(self, name: str, email: str) -> str:
        """Create a new Stripe customer and return the ID."""
        if not self.api_key:
            # Mock ID for development if no key
            return f"cus_mock_{email.split('@')[0]}"
        
        customer = stripe.Customer.create(
            name=name,
            email=email,
        )
        return customer.id

    def create_payment_intent(self, customer_id: str, amount_cents: int, currency: str = "usd") -> Dict[str, Any]:
        """Create a Payment Intent for credit purchase."""
        if not self.api_key:
            return {
                "id": "pi_mock_123",
                "client_secret": "pi_mock_secret_123",
                "status": "requires_payment_method"
            }

        intent = stripe.PaymentIntent.create(
            customer=customer_id,
            amount=amount_cents,
            currency=currency,
            metadata={"type": "credit_purchase"}
        )
        return intent

    def verify_webhook(self, payload: str, sig_header: str) -> Optional[Dict[str, Any]]:
        """Verify a Stripe webhook signature and return the event."""
        if not self.api_key or not settings.STRIPE_WEBHOOK_SECRET:
            # In dev without keys, we might just parse the payload
            import json
            return json.loads(payload)

        try:
            event = stripe.Webhook.construct_event(
                payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
            )
            return event
        except (ValueError, stripe.error.SignatureVerificationError):
            return None

    def get_payment_intent(self, intent_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a Payment Intent to check its status."""
        if not self.api_key:
            return {"id": intent_id, "status": "succeeded"}
        
        try:
            return stripe.PaymentIntent.retrieve(intent_id)
        except stripe.error.StripeError:
            return None
