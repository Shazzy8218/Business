"""Tests for database models."""

import sys
import pytest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from db.models import (
    Client, Lead, OutreachLog, QualifiedLead,
    Transaction, ABTest, SystemConfig, Metric,
    client_from_row, lead_from_row,
    ABTestStatus, TransactionStatus,
)


class TestModels:
    """Test dataclass models."""

    def test_client_creation(self):
        c = Client(
            id="test-1",
            company_name="AI Solutions Inc",
            contact_email="alice@aisolutions.com",
        )
        assert c.company_name == "AI Solutions Inc"
        assert c.status == "active"  # default
        assert c.balance_credits == 0

    def test_client_to_dict(self):
        c = Client(id="t1", company_name="Test", contact_email="a@b.com")
        d = c.to_dict()
        assert d["company_name"] == "Test"
        assert d["status"] == "active"

    def test_client_from_row(self):
        row = {
            "id": "abc-123",
            "company_name": "Co",
            "contact_email": "c@co.com",
            "contact_name": None,
            "balance_credits": 50,
        }
        c = client_from_row(row)
        assert c.id == "abc-123"
        assert c.balance_credits == 50
        assert c.status == "active"

    def test_ab_test_reply_rate(self):
        t = ABTest(id="t1", client_id="c1", test_name="Test",
                   variant_a_sent_count=100, variant_a_reply_count=20,
                   variant_b_sent_count=100, variant_b_reply_count=30)
        assert t.variant_a_reply_rate == 0.2
        assert t.variant_b_reply_rate == 0.3

    def test_ab_test_zero_division(self):
        t = ABTest(id="t2", client_id="c1", test_name="Empty")
        assert t.variant_a_reply_rate == 0.0

    def test_system_config_get_typed_value(self):
        c = SystemConfig(id="1", config_key="max_leads", config_value="100", config_type="int")
        assert c.get_typed_value() == 100

        c2 = SystemConfig(id="2", config_key="enabled", config_value="true", config_type="bool")
        assert c2.get_typed_value() is True

    def test_lead_status_default(self):
        l = Lead(id="l1", company_name="TestCo")
        assert l.status == "new"