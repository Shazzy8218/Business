
import sys
import os
import logging
from typing import List

# Add src to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.agent1_scanner.scanner import NicheScanner, ScannerConfig
from src.agent2_profiler.profiler import SMBProfiler
from src.agent3_generator.generator import OutreachGenerator
from src.agent4_outreach.outreach import OutreachEngine
from src.agent5_monetization.engine import MonetizationEngine
from src.db import queries

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("FullPipelineTest")

def test_full_pipeline():
    logger.info("Starting Full Pipeline Test...")

    # 1. Setup Client
    engine5 = MonetizationEngine()
    client_id = engine5.register_client("Acme AI Solutions", "contact@acmeai.test", "Acme Owner")
    logger.info(f"Registered client: {client_id}")
    
    # Pre-fund client
    engine5.purchase_credits(client_id, 10000, "pi_full_test")
    logger.info("Pre-funded client with 10,000 credits")

    # 2. Scanner (Agent 1)
    scanner = NicheScanner()
    config = ScannerConfig(
        client_id=client_id,
        industries=["Dental", "HVAC"],
        max_leads=5
    )
    new_leads = scanner.scan(config)
    logger.info(f"Scanner found and stored {len(new_leads)} leads")
    if not new_leads:
        logger.error("No leads found, test failed.")
        return

    # 3. Profiler (Agent 2)
    profiler = SMBProfiler()
    enriched_leads = profiler.enrich_all(limit=5)
    logger.info(f"Profiler enriched {len(enriched_leads)} leads")

    # 4. Generator (Agent 3)
    generator = OutreachGenerator()
    lead = new_leads[0]
    message = generator.generate(lead.id, client_id, context={"value_prop": "AI-powered appointment scheduling"})
    logger.info(f"Generator created message for {lead.company_name}: {message['subject']}")

    # 5. Outreach (Agent 4)
    outreach = OutreachEngine()
    log = outreach.send(
        lead_id=lead.id,
        client_id=client_id,
        subject=message["subject"],
        body=message["body"],
        to_email=lead.contact_email
    )
    logger.info(f"Outreach recorded for lead {lead.id}: {log['id']}")

    # 6. Response & Monetization (Agent 4 & 5)
    # Simulate an interested reply
    reply_text = "This sounds interesting! How does the scheduling work?"
    processed_log = outreach.process_reply(log["id"], reply_text)
    logger.info(f"Reply processed. Classification: {processed_log['classification']}")

    if processed_log["classification"] == "interested":
        # Qualify the lead
        ql = queries.qualify_lead(
            lead_id=lead.id,
            client_id=client_id,
            outreach_log_id=log["id"],
            qualification_score=processed_log["engagement_score"],
            match_notes="Interested in appointment scheduling."
        )
        logger.info(f"Lead qualified: {ql.id}")
        
        # Monetize
        success = engine5.debit_for_lead(ql.id, client_id)
        logger.info(f"Monetization debit success: {success}")
        
        final_balance = engine5.check_balance(client_id)
        logger.info(f"Final client balance: {final_balance}")

    logger.info("Full Pipeline Test Complete!")

if __name__ == "__main__":
    test_full_pipeline()
