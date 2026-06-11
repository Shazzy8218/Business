"""
MatchSMB Notifications — Notification system for client alerts.

Handles sending emails and triggering webhooks.
"""

import requests
from typing import Optional, Any
from ..configs.settings import get_settings

settings = get_settings()


class NotificationService:
    """Handles client-facing notifications."""

    def __init__(self):
        self.sendgrid_key = settings.SENDGRID_API_KEY
        self.from_email = settings.SENDGRID_FROM_EMAIL
        self.from_name = settings.SENDGRID_FROM_NAME

    def notify_lead_delivered(self, client_email: str, lead_name: str, webhook_url: Optional[str] = None, lead_data: Optional[Any] = None):
        """Notify client of a new qualified lead."""
        subject = f"MatchSMB: New Qualified Lead — {lead_name}"
        body = f"Good news! We've identified a new interested lead: {lead_name}.\n\nLead details have been added to your dashboard."
        
        self._send_email(client_email, subject, body)
        
        if webhook_url and lead_data:
            self._trigger_webhook(webhook_url, {"event": "lead.qualified", "data": lead_data})

    def notify_low_balance(self, client_email: str, current_balance_cents: int):
        """Alert client that their balance is low."""
        balance_dollars = current_balance_cents / 100.0
        subject = "MatchSMB Alert: Low Lead Credit Balance"
        body = (
            f"Your current balance is ${balance_dollars:.2f}.\n\n"
            "To ensure uninterrupted outreach and lead delivery, please top up your account "
            "at your MatchSMB dashboard."
        )
        self._send_email(client_email, subject, body)

    def notify_balance_exhausted(self, client_email: str):
        """Alert client that their balance is zero and outreach is paused."""
        subject = "MatchSMB CRITICAL: Outreach Paused (Zero Balance)"
        body = (
            "Your lead credit balance has been exhausted. Outreach campaigns for your account "
            "have been automatically paused.\n\n"
            "Please purchase more credits to resume identifying and qualifying SMB leads."
        )
        self._send_email(client_email, subject, body)

    def _send_email(self, to_email: str, subject: str, body: str):
        """Send email via SendGrid (mocked if no key)."""
        if not self.sendgrid_key:
            print(f"[MOCK EMAIL] To: {to_email} | Subject: {subject}")
            return

        # Implementation would use sendgrid python library
        # For now, a simple requests-based call or placeholder
        print(f"[SENDGRID] Sending to {to_email}...")

    def _trigger_webhook(self, url: str, payload: dict):
        """Trigger client-provided webhook."""
        try:
            response = requests.post(url, json=payload, timeout=10)
            response.raise_for_status()
        except requests.RequestException as e:
            print(f"Webhook delivery failed: {e}")
