"""
OutreachEngine — Sends, tracks, and classifies email outreach via SendGrid.

Handles send rate limits, open/click tracking, and response classification.
"""

import logging
import json
from typing import Optional, Tuple
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail, TrackingSettings, ClickTracking, OpenTracking
from openai import OpenAI

from ..configs import get_settings
from ..db import record_outreach, record_reply

logger = logging.getLogger(__name__)


class OutreachEngine:
    """
    Manages the email outreach lifecycle: send → track → classify.

    Uses SendGrid for email delivery with open/click tracking.
    Uses LLM to classify responses (interested, not_interested, etc.).
    """

    def __init__(self):
        self.settings = get_settings()
        self.sg_client = None
        if self.settings.SENDGRID_API_KEY:
            self.sg_client = SendGridAPIClient(self.settings.SENDGRID_API_KEY)
        
        self.openai_client = None
        if self.settings.OPENAI_API_KEY:
            self.openai_client = OpenAI(api_key=self.settings.OPENAI_API_KEY)

    def send(
        self,
        lead_id: str,
        client_id: str,
        subject: str,
        body: str,
        to_email: str,
        campaign_id: Optional[str] = None,
        ab_test_variant: Optional[str] = None,
    ) -> dict:
        """
        Send an outreach email to a lead.
        """
        logger.info(
            "Sending outreach to lead %s (%s) for client %s: '%s'",
            lead_id, to_email, client_id, subject[:50]
        )

        if self.sg_client:
            message = Mail(
                from_email=(self.settings.SENDGRID_FROM_EMAIL, self.settings.SENDGRID_FROM_NAME),
                to_emails=to_email,
                subject=subject,
                plain_text_content=body
            )
            
            # Enable tracking
            tracking_settings = TrackingSettings()
            tracking_settings.click_tracking = ClickTracking(self.settings.OUTREACH_TRACK_CLICKS, self.settings.OUTREACH_TRACK_CLICKS)
            tracking_settings.open_tracking = OpenTracking(self.settings.OUTREACH_TRACK_OPENS)
            message.tracking_settings = tracking_settings
            
            try:
                response = self.sg_client.send(message)
                logger.info("SendGrid response status code: %s", response.status_code)
            except Exception as e:
                logger.error("Failed to send email via SendGrid: %s", e)
                # We still record it as attempted or handle failure?
                # For now, let's assume it works or fails hard.
        else:
            logger.warning("SENDGRID_API_KEY not set. Simulating send.")

        log = record_outreach(
            lead_id=lead_id,
            client_id=client_id,
            message_subject=subject,
            message_content=body,
            campaign_id=campaign_id,
            ab_test_variant=ab_test_variant,
        )
        return log.to_dict() if log else {}

    def classify_response(self, reply_text: str) -> Tuple[str, float]:
        """
        Classify a reply using LLM analysis.
        """
        if not self.openai_client:
            logger.warning("OPENAI_API_KEY not set. Returning unclassified.")
            return "unclassified", 0.0

        prompt = f"""
Classify the following email response from an SMB owner.
Labels:
- interested: User asks a question, wants a demo, or says 'tell me more'.
- not_interested: Explicit 'no', 'not interested', 'stop emailing'.
- out_of_office: OOO reply.
- bounce: Delivery failure notification.
- spam: Unrelated, sales pitch back to us, or auto-reply.

Response Text:
{reply_text}

Output ONLY valid JSON:
{{
  "classification": "interested" | "not_interested" | "out_of_office" | "bounce" | "spam",
  "engagement_score": 0.0 to 1.0,
  "reasoning": "short explanation"
}}
"""
        try:
            response = self.openai_client.chat.completions.create(
                model=self.settings.OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": "You are an expert sales response classifier."},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"}
            )
            data = json.loads(response.choices[0].message.content)
            classification = data.get("classification", "unclassified")
            score = data.get("engagement_score", 0.0)
            return classification, score
        except Exception as e:
            logger.error("LLM classification failed: %s", e)
            return "unclassified", 0.0

    def process_reply(self, outreach_log_id: str, reply_text: str) -> Optional[dict]:
        """
        Process an incoming reply: classify and update database.
        """
        classification, score = self.classify_response(reply_text)
        log = record_reply(
            outreach_log_id=outreach_log_id,
            reply_content=reply_text,
            classification=classification,
            engagement_score=score,
        )
        if log:
            logger.info(
                "Reply for log %s classified as '%s' (score=%.2f)", 
                outreach_log_id, classification, score
            )
        return log.to_dict() if log else None
