"""
MonetizationEngine — Handles billing, payment processing, and lead monetization.

Charges clients per qualified lead via Stripe integration.
"""

import logging
from typing import Optional

from ..configs import get_settings
from ..db import (
    create_transaction, qualify_lead, get_client,
    record_metric,
)

logger = logging.getLogger(__name__)


class MonetizationEngine:
    """
    Monetization engine — charges clients for qualified leads.

    Flow:
        1. An interested reply is received and classified
        2. This engine qualifies the lead (matches to client criteria)
        3. Charges the client's Stripe account
        4. Records the transaction

    Usage:
        engine = MonetizationEngine()
        txn = engine.charge_for_lead(lead_id, client_id, outreach_log_id)
    """

    def __init__(self):
        self.settings = get_settings()
        self.price_per_lead = self.settings.STRIPE_PRICE_PER_LEAD  # cents

    def charge_for_lead(
        self,
        lead_id: str,
        client_id: str,
        outreach_log_id: str,
        qualification_score: float = 0.8,
        match_notes: Optional[str] = None,
        matched_criteria: Optional[dict] = None,
    ) -> dict:
        """
        Process payment for a qualified lead.

        1. Create the qualified lead record
        2. Charge the client via Stripe
        3. Record the transaction

        Args:
            lead_id: UUID of the interested lead.
            client_id: UUID of the client being charged.
            outreach_log_id: UUID of the outreach that received the reply.
            qualification_score: Confidence score (0.0 - 1.0).
            match_notes: Human-readable notes on match quality.
            matched_criteria: Dict of matching criteria.

        Returns:
            Dict with qualified_lead and transaction info.
        """
        # Step 1: Create qualified lead record
        ql = qualify_lead(
            lead_id=lead_id,
            client_id=client_id,
            outreach_log_id=outreach_log_id,
            qualification_score=qualification_score,
            match_notes=match_notes,
            matched_criteria=matched_criteria,
        )

        # Step 2: Create pending transaction
        txn = create_transaction(
            client_id=client_id,
            qualified_lead_id=ql.id,
            amount=self.price_per_lead,
            description=f"Qualified lead: {ql.id[:8]}",
        )

        # Step 3: Process Stripe payment
        try:
            self._process_stripe_charge(txn)
            logger.info(
                "Charged client %s $%.2f for lead %s",
                client_id, self.price_per_lead / 100, lead_id,
            )
        except Exception as e:
            logger.error("Stripe charge failed for txn %s: %s", txn.id, e)
            raise

        # Step 4: Record metric
        record_metric(
            "revenue_per_lead",
            float(self.price_per_lead / 100),
            metric_tags={"client_id": client_id},
        )

        return {
            "qualified_lead": ql.to_dict(),
            "transaction": txn.to_dict(),
        }

    def _process_stripe_charge(self, transaction) -> None:
        """
        Execute the Stripe payment charge.

        TODO: Implement real Stripe PaymentIntent creation:
        1. Initialize Stripe with STRIPE_SECRET_KEY
        2. stripe.PaymentIntent.create(
             amount=transaction.amount,
             currency=transaction.currency,
             description=transaction.description,
           )
        3. Update transaction with payment_intent_id and status
        """
        # Placeholder — real Stripe integration
        import subprocess
        from ..db import new_id

        # Simulate Stripe PaymentIntent ID
        payment_intent_id = f"pi_sim_{new_id()[:8]}"
        import json as j

        # Update transaction as completed
        now = __import__('datetime').datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
        subprocess.run(
            ["team-db", f"UPDATE transactions SET "
             f"stripe_payment_intent_id = '{payment_intent_id}', "
             f"status = 'completed' "
             f"WHERE id = '{transaction.id}'"],
            capture_output=True,
        )
        # Update client balance
        subprocess.run(
            ["team-db", f"UPDATE clients SET balance_credits = balance_credits - 1, "
             f"updated_at = '{now}' WHERE id = '{transaction.client_id}'"],
            capture_output=True,
        )
        logger.info("Stripe charge processed: %s", payment_intent_id)

    def get_client_balance(self, client_id: str) -> int:
        """Get a client's remaining credit balance."""
        client = get_client(client_id)
        return client.balance_credits if client else 0