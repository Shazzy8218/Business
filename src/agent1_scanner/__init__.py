"""
Agent 1: Niche Scanner

Responsibility: Identifies SMBs matching client criteria from configured sources.

Sources:
- Apollo.io API
- Clearbit API
- Custom data feeds

Output: List of SMB leads stored in the `leads` table.
"""

from .scanner import NicheScanner

__all__ = ["NicheScanner"]