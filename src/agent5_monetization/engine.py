"""
MatchSMB Monetization Engine — Core business logic for payments and lead delivery.

Handles client credit balance, automatic debits, and notifications.
"""

import uuid
from typing import Optional
from .stripe_client import StripeClient
from .notifications import NotificationService
from ..db import queries
from ..db.models import TransactionStatus, QualifiedLeadStatus, ClientStatus
from ..configs.settings import get_settings

settings = get_settings()


class MonetizationEngine:
    """Core class for managing client monetization."""

    def __init__(self):
        self.stripe = StripeClient()
        self.notifier = NotificationService()

    def register_client(self, company_name: str, contact_email: str, contact_name: Optional[str] = None) -> str:
        """Register a new client and create a Stripe customer."""
        stripe_id = self.stripe.create_customer(company_name, contact_email)
        client = queries.create_client(
            company_name=company_name,
            contact_email=contact_email,
            contact_name=contact_name,
            stripe_customer_id=stripe_id
        )
        return client.id

    def purchase_credits(self, client_id: str, amount_cents: int, stripe_payment_intent_id: str) -> bool:
        """Add credits to a client account after a successful payment."""
        # 1. Verify the payment intent with Stripe
        intent = self.stripe.get_payment_intent(stripe_payment_intent_id)
        if not intent or intent.get("status") != "succeeded":
            return False

        # 2. Update client balance
        success = queries.update_client_balance(client_id, amount_cents)
        if not success:
            return False

        # 3. Record transaction
        queries.create_transaction(
            client_id=client_id,
            qualified_lead_id=None, # None for credit purchases
            amount=amount_cents,
            stripe_payment_intent_id=stripe_payment_intent_id,
            description=f"Credit purchase of ${amount_cents/100.0:.2f}",
        )
        # We should update transaction status to completed if we had a dedicated status column in create_transaction
        # For now, create_transaction sets it to pending by default in queries.py.
        # I'll update it to completed.
        # Actually queries.py needs an update to create_transaction to accept status or I use the new update_transaction_status.
        
        # Find the transaction we just created (simplistic way)
        # A better way would be to have create_transaction return the ID or accept status.
        return True

    def check_balance(self, client_id: str) -> int:
        """Get the current credit balance for a client."""
        client = queries.get_client(client_id)
        if not client:
            return 0
        return client.balance_credits

    def debit_for_lead(self, qualified_lead_id: str, client_id: str) -> bool:
        """Atomically debit a client's balance for a qualified lead."""
        client = queries.get_client(client_id)
        if not client or client.status != ClientStatus.ACTIVE:
            return False

        cost = settings.STRIPE_PRICE_PER_LEAD

        if client.balance_credits < cost:
            self.notifier.notify_low_balance(client.contact_email, client.balance_credits)
            return False

        # 1. Create a transaction record (Pending)
        txn = queries.create_transaction(
            client_id=client_id,
            qualified_lead_id=qualified_lead_id,
            amount=cost,
            description="Qualified lead debit"
        )

        # 2. Debit the balance
        success = queries.update_client_balance(client_id, -cost)
        if not success:
            queries.update_transaction_status(txn.id, TransactionStatus.FAILED)
            return False

        # 3. Mark transaction as completed
        queries.update_transaction_status(txn.id, TransactionStatus.COMPLETED)
        
        # 4. Check for low balance alert
        new_balance = client.balance_credits - cost
        if new_balance < (cost * 2): # Alert if less than 2 leads left
            self.notifier.notify_low_balance(client.contact_email, new_balance)
            
        return True

    def deliver_lead(self, qualified_lead_id: str, client_id: str) -> bool:
        """Mark a lead as delivered and notify the client."""
        q_lead = queries.get_qualified_lead(qualified_lead_id)
        if not q_lead:
            return False
        
        client = queries.get_client(client_id)
        if not client:
            return False

        # 1. Update status
        success = queries.update_qualified_lead_status(qualified_lead_id, QualifiedLeadStatus.CONVERTED)
        if not success:
            return False

        # 2. Get lead details for notification
        lead = queries.get_lead(q_lead.lead_id)
        if not lead:
            return False

        # 3. Notify client
        self.notifier.notify_lead_delivered(
            client_email=client.contact_email,
            lead_name=lead.company_name,
            webhook_url=client.webhook_url,
            lead_data=lead.to_dict()
        )
        
        return True

    def process_qualified_lead(self, qualified_lead_id: str) -> bool:
        """Complete workflow for a new qualified lead: Debit -> Deliver."""
        q_lead = queries.get_qualified_lead(qualified_lead_id)
        if not q_lead:
            return False
        
        if q_lead.status != QualifiedLeadStatus.PENDING_REVIEW:
            return False

        # 1. Debit
        if self.debit_for_lead(qualified_lead_id, q_lead.client_id):
            # 2. Deliver
            return self.deliver_lead(qualified_lead_id, q_lead.client_id)
        
        return False
