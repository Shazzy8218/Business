"""
Agent 2: SMB Profiler

Responsibility: Enriches SMB lead data with firmographic details and
contact information from external enrichment APIs.

Output: Updated lead records with enriched firmographics.
"""

from .profiler import SMBProfiler

__all__ = ["SMBProfiler"]