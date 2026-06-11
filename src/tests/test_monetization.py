import os
import sys
from pathlib import Path

# Add src to path
sys.path.append(str(Path(__file__).resolve().parent.parent.parent))

from src.agent5_monetization import MonetizationEngine
from src.db import queries

def test_monetization_flow():
    print("Testing Monetization Flow...")
    engine = MonetizationEngine()
    
    # 1. Register a client
    print("Registering client...")
    client_id = engine.register_client("Test AI Agency", "test@example.com", "Test User")
    print(f"Client registered with ID: {client_id}")
    
    # 2. Check initial balance
    balance = engine.check_balance(client_id)
    print(f"Initial balance: {balance} credits")
    
    # 3. Add credits
    print("Adding 5000 credits ($50)...")
    # Mocking a successful payment intent
    engine.purchase_credits(client_id, 5000, "pi_test_123")
    balance = engine.check_balance(client_id)
    print(f"New balance: {balance} credits")
    
    # 4. Create a lead and qualify it
    print("Creating and qualifying a lead...")
    lead = queries.create_lead("Target SMB Inc", website="target.com", contact_email="owner@target.com")
    # We need an outreach log
    log = queries.record_outreach(lead.id, client_id, "Hello", "Sample content")
    q_lead = queries.qualify_lead(lead.id, client_id, log.id, 0.9)
    print(f"Qualified Lead ID: {q_lead.id}")
    
    # 5. Process the qualified lead (Debit & Deliver)
    print("Processing qualified lead...")
    success = engine.process_qualified_lead(q_lead.id)
    print(f"Processing success: {success}")
    
    # 6. Check final balance
    balance = engine.check_balance(client_id)
    print(f"Final balance: {balance} credits")
    
    # Cleanup (Optional, but since it's a shared DB we might want to be careful)
    # For now we leave it as proof of work.

if __name__ == "__main__":
    try:
        test_monetization_flow()
    except Exception as e:
        print(f"Test failed: {e}")
        import traceback
        traceback.print_exc()
