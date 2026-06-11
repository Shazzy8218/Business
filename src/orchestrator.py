"""
MatchSMB Pipeline Orchestrator

Orchestrates the full agent pipeline:
    Scanner → Profiler → Generator → Outreach → Monetization

Run with: python -m src.orchestrator
Or as a scheduled job (cron / Cloud Scheduler / Lambda).
"""

import logging
import time
from typing import Optional

from .configs import get_settings, load_environment
from .db import get_clients, record_metric
from .agent1_scanner import NicheScanner
from .agent1_scanner.scanner import ScannerConfig
from .agent2_profiler import SMBProfiler
from .agent3_generator import OutreachGenerator
from .agent4_outreach import OutreachEngine
from .agent5_monetization import MonetizationEngine

logger = logging.getLogger(__name__)


class PipelineOrchestrator:
    """
    Orchestrates the end-to-end lead generation pipeline.

    Runs each agent sequentially, passing data through the pipeline.
    """

    def __init__(self):
        self.settings = get_settings()
        self.scanner = NicheScanner()
        self.profiler = SMBProfiler()
        self.generator = OutreachGenerator()
        self.outreach = OutreachEngine()
        self.monetization = MonetizationEngine()

    def run_full_pipeline(self, client_id: Optional[str] = None):
        """
        Run the complete pipeline for all active clients (or a specific one).

        Args:
            client_id: Optional — run for a specific client only.
        """
        start_time = time.time()
        logger.info("Pipeline run starting")

        clients = get_clients(active_only=True)
        if client_id:
            clients = [c for c in clients if c.id == client_id]

        if not clients:
            logger.warning("No active clients found")
            return

        for client in clients:
            logger.info("Processing client: %s (%s)", client.company_name, client.id)
            try:
                self._run_for_client(client.id)
            except Exception as e:
                logger.error("Pipeline failed for client %s: %s", client.id, e)

        elapsed = time.time() - start_time
        logger.info("Pipeline run completed in %.2f seconds", elapsed)

        record_metric("pipeline_run_duration", round(elapsed, 2))

    def _run_for_client(self, client_id: str):
        """Run the pipeline stages for a single client."""
        settings = get_settings()

        # Stage 1: Scan for leads
        scan_config = ScannerConfig(
            client_id=client_id,
            max_leads=settings.SCANNER_MAX_LEADS_PER_RUN,
        )
        leads = self.scanner.scan(scan_config)
        logger.info("Stage 1 (Scan): found %d leads", len(leads))

        # Stage 2: Enrich leads
        enriched = self.profiler.enrich_all(limit=len(leads))
        logger.info("Stage 2 (Profile): enriched %d leads", len(enriched))

        # Stage 3: Generate & Send outreach
        # In a real system, we might want to split this or batch it.
        for lead_data in enriched:
            lead_id = lead_data["id"]
            try:
                # Generate
                message = self.generator.generate(lead_id, client_id)
                logger.info("Stage 3 (Generate): message created for lead %s", lead_id)

                # Send
                self.outreach.send(
                    lead_id=lead_id,
                    client_id=client_id,
                    subject=message["subject"],
                    body=message["body"],
                    to_email=lead_data["contact_email"]
                )
                logger.info("Stage 4 (Outreach): sent to %s", lead_data["contact_email"])
            except Exception as e:
                logger.error("Failed outreach for lead %s: %s", lead_id, e)

        # Stage 5: Check for replies (This usually happens via webhooks, 
        # but we could poll if we implemented a poller)
        logger.info("Stage 5 (Monetization): Reply processing handled via webhooks.")


def run_pipeline():
    """Entry point for running the pipeline."""
    load_environment()
    logging.basicConfig(
        level=getattr(logging, get_settings().LOG_LEVEL),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    orchestrator = PipelineOrchestrator()
    orchestrator.run_full_pipeline()


if __name__ == "__main__":
    run_pipeline()