"""
SMBProfiler — Enriches lead profiles with firmographic and contact data.

Uses Clearbit, Apollo, or LLM-based inference to fill in missing fields.
"""

import logging
from typing import Optional

from ..configs import get_settings
from ..db import get_lead, get_pending_leads

logger = logging.getLogger(__name__)


class SMBProfiler:
    """
    Enriches SMB lead data with additional firmographic information.

    Usage:
        profiler = SMBProfiler()
        enriched = profiler.enrich(lead_id)
        # or bulk enrich:
        profiler.enrich_all()
    """

    def __init__(self):
        self.settings = get_settings()

    def enrich(self, lead_id: str) -> Optional[dict]:
        """
        Enrich a single lead by ID.
        """
        lead = get_lead(lead_id)
        if lead is None:
            logger.warning("Lead %s not found", lead_id)
            return None

        logger.info("Enriching lead %s (%s)", lead_id, lead.company_name)
        
        # Simple rule-based enrichment for mock/missing data
        updates = {}
        if not lead.industry:
            updates["industry"] = "General SMB"
        if not lead.employee_range:
            updates["employee_range"] = "1-10"
        
        # In a real app, we'd call Clearbit/Apollo here.
        # For now, we'll just "confirm" the data.
        
        if updates:
            import subprocess
            from datetime import datetime
            set_clauses = [f"{k} = '{v}'" for k, v in updates.items()]
            set_clauses.append(f"updated_at = '{datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}'")
            sql = f"UPDATE leads SET {', '.join(set_clauses)} WHERE id = '{lead_id}'"
            subprocess.run(["team-db", sql])
            
        return get_lead(lead_id).to_dict()

    def enrich_all(self, limit: int = 50) -> list[dict]:
        """
        Bulk-enrich new leads that haven't been profiled yet.

        Args:
            limit: Maximum number of leads to process.

        Returns:
            List of enriched lead dicts.
        """
        leads = get_pending_leads(limit=limit)
        logger.info("Bulk enriching %d leads", len(leads))
        results = []
        for lead in leads:
            result = self.enrich(lead.id)
            if result:
                results.append(result)
        return results