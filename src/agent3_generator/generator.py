"""
OutreachGenerator — Generates personalized outreach messages using LLMs.

Supports A/B testing by generating variant messages for the same lead.
"""

import logging
import json
from typing import Optional, Tuple
from openai import OpenAI

from ..configs import get_settings
from ..db import get_lead, get_client

logger = logging.getLogger(__name__)


class OutreachGenerator:
    """
    Generates personalized outreach messages for SMB leads.

    Uses configured LLM (OpenAI or Anthropic) to craft context-aware,
    personalized messages based on lead profile and client offering.
    """

    def __init__(self):
        self.settings = get_settings()
        self.openai_client = None
        if self.settings.OPENAI_API_KEY:
            self.openai_client = OpenAI(api_key=self.settings.OPENAI_API_KEY)

    def generate(
        self,
        lead_id: str,
        client_id: str,
        context: Optional[dict] = None,
        tone: str = "professional",
    ) -> dict:
        """
        Generate a personalized outreach message for a lead.
        """
        lead = get_lead(lead_id)
        if lead is None:
            raise ValueError(f"Lead {lead_id} not found")

        client = get_client(client_id)
        client_name = client.company_name if client else "MatchSMB"
        
        # Merge context
        base_context = context or {}
        value_prop = base_context.get("value_prop", "AI automation and optimization solutions")

        if not self.openai_client:
            logger.warning("OPENAI_API_KEY not set. Returning template.")
            return {
                "subject": f"Quick question for {lead.company_name}",
                "body": f"Hi {lead.contact_name or 'there'},\n\nI noticed {lead.company_name} is doing great work in {lead.industry or 'your industry'}. Would you be open to a quick chat about how AI can help you scale?\n\nBest,\n{client_name}",
            }

        prompt = f"""
You are an expert sales copywriter specializing in personalized SMB outreach.
Tone: {tone}

Target Lead:
Company: {lead.company_name}
Industry: {lead.industry or 'N/A'}
Website: {lead.website or 'N/A'}
Contact Name: {lead.contact_name or 'there'}
Contact Title: {lead.contact_title or 'N/A'}
Location: {lead.location or 'N/A'}

Our Offering (Client):
Company Name: {client_name}
Value Proposition: {value_prop}

Task: Write a highly personalized, 3-sentence outreach email.
- Sentence 1: A specific observation or compliment about their company/industry.
- Sentence 2: Connect their potential pain point to how we can help using the Value Proposition.
- Sentence 3: A low-friction Call to Action (e.g., "Mind if I send over a 2-min video?", "Open to a brief chat next week?").

Output ONLY valid JSON:
{{
  "subject": "Compelling subject line",
  "body": "Email body content"
}}
"""
        try:
            response = self.openai_client.chat.completions.create(
                model=self.settings.OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": "You are a professional sales outreach assistant."},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"}
            )
            return json.loads(response.choices[0].message.content)
        except Exception as e:
            logger.error("LLM generation failed: %s", e)
            return {
                "subject": f"Re: {lead.company_name}",
                "body": f"Hi {lead.contact_name or 'there'}, I'd love to connect regarding your operations at {lead.company_name}.",
            }

    def generate_ab_pair(
        self,
        lead_id: str,
        client_id: str,
        context: Optional[dict] = None,
    ) -> Tuple[dict, dict]:
        """
        Generate two message variants for A/B testing.
        """
        variant_a = self.generate(lead_id, client_id, context, tone="professional")
        variant_b = self.generate(lead_id, client_id, context, tone="casual/conversational")
        return variant_a, variant_b
