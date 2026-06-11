"""
NicheScanner — Scans configured data sources for SMB leads matching client criteria.

Designed to be extensible: add new source handlers to the SOURCES registry.
"""

import logging
from typing import Optional
from dataclasses import dataclass

from ..configs import get_settings
from ..db import create_lead

logger = logging.getLogger(__name__)


@dataclass
class ScannerConfig:
    """Configuration for a scanner run."""
    client_id: str
    industries: Optional[list[str]] = None
    locations: Optional[list[str]] = None
    employee_min: Optional[int] = None
    employee_max: Optional[int] = None
    max_leads: int = 100


class NicheScanner:
    """
    Scans external data sources to discover SMB leads.

    Usage:
        scanner = NicheScanner()
        leads = scanner.scan(config)
    """

    def __init__(self):
        self.settings = get_settings()
        self.sources = self.settings.scanner_sources_list

    def scan(self, config: ScannerConfig) -> list[dict]:
        """
        Execute a scan operation.

        Args:
            config: ScannerConfig with client targeting criteria.

        Returns:
            List of lead dicts that were stored in the database.
        """
        logger.info(
            "Starting scan for client %s (industries=%s, max=%d)",
            config.client_id, config.industries, config.max_leads
        )

        all_leads = []
        for source in self.sources:
            source_method = getattr(self, f"_scan_{source}", None)
            if source_method:
                try:
                    leads = source_method(config)
                    all_leads.extend(leads)
                    logger.debug("Source '%s' returned %d leads", source, len(leads))
                except Exception as e:
                    logger.error("Source '%s' failed: %s", source, e)

        # Store leads in database
        stored = []
        for lead_data in all_leads[:config.max_leads]:
            try:
                lead = create_lead(
                    company_name=lead_data.get("company_name", "Unknown"),
                    website=lead_data.get("website"),
                    industry=lead_data.get("industry"),
                    employee_range=lead_data.get("employee_range"),
                    revenue_range=lead_data.get("revenue_range"),
                    location=lead_data.get("location"),
                    contact_name=lead_data.get("contact_name"),
                    contact_title=lead_data.get("contact_title"),
                    contact_email=lead_data.get("contact_email"),
                    contact_phone=lead_data.get("contact_phone"),
                    source=lead_data.get("source", "scanner"),
                )
                stored.append(lead)
            except Exception as e:
                logger.warning("Failed to store lead: %s", e)

        logger.info("Scan complete: stored %d new leads", len(stored))
        return stored

    def _scan_mock(self, config: ScannerConfig) -> list[dict]:
        """Generate mock leads for testing."""
        logger.info("Generating mock leads for industries: %s", config.industries)
        mock_leads = []
        industries = config.industries or ["Retail", "Professional Services"]
        
        for i, industry in enumerate(industries):
            for j in range(2): # 2 leads per industry
                mock_leads.append({
                    "company_name": f"{industry} Pros {j+1}",
                    "website": f"https://{industry.lower().replace(' ', '')}{j+1}.example.com",
                    "industry": industry,
                    "employee_range": "11-50",
                    "revenue_range": "$1M-$5M",
                    "location": "New York, NY",
                    "contact_name": f"Jane Doe {i}{j}",
                    "contact_title": "Owner",
                    "contact_email": f"jane{i}{j}@{industry.lower().replace(' ', '')}{j+1}.example.com",
                    "contact_phone": "555-0199",
                    "source": "mock",
                })
        return mock_leads

    def _scan_apollo(self, config: ScannerConfig) -> list[dict]:
        """Scan Apollo.io for leads. Placeholder — requires API key."""
        api_key = self.settings.APOLLO_API_KEY
        if not api_key:
            logger.warning("Apollo API key not configured, skipping Apollo source")
            return []
        # TODO: Implement Apollo.io API integration
        # See: https://docs.apollo.io/reference
        logger.info("Apollo scan placeholder — API integration needed")
        return []

    def _scan_clearbit(self, config: ScannerConfig) -> list[dict]:
        """Scan Clearbit for leads. Placeholder — requires API key."""
        api_key = self.settings.CLEARBIT_API_KEY
        if not api_key:
            logger.warning("Clearbit API key not configured, skipping Clearbit source")
            return []
        # TODO: Implement Clearbit API integration
        # See: https://dashboard.clearbit.com/docs
        logger.info("Clearbit scan placeholder — API integration needed")
        return []

    def _scan_custom(self, config: ScannerConfig) -> list[dict]:
        """Process custom lead data. Placeholder for custom data feeds."""
        logger.info("Custom scan placeholder — implement for custom data feeds")
        return []