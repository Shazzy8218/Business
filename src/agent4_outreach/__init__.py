"""
Agent 4: Outreach Engine

Responsibility: Sends personalized emails, tracks opens/clicks/replies,
and classifies responses using LLM analysis.

Output: Outreach logs and classified responses in the database.
"""

from .outreach import OutreachEngine

__all__ = ["OutreachEngine"]