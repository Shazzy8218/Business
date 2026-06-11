"""
Agent 3: Outreach Generator

Responsibility: Crafts personalized outreach messages for each lead using
LLM-powered generation with A/B testing support.

Output: Generated message content stored for the outreach engine.
"""

from .generator import OutreachGenerator

__all__ = ["OutreachGenerator"]