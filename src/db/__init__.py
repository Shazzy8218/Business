"""MatchSMB database layer."""

from .models import (
    Client, Lead, OutreachLog, QualifiedLead,
    Transaction, ABTest, SystemConfig, Metric,
    client_from_row, lead_from_row, outreach_log_from_row,
    qualified_lead_from_row, transaction_from_row, ab_test_from_row,
    system_config_from_row, metric_from_row,
)
from .queries import (
    get_client, get_lead, create_client, create_lead,
    record_outreach, record_reply, qualify_lead,
    create_transaction, create_ab_test, record_metric,
    get_pending_leads, get_client_stats, get_daily_metrics,
)

__all__ = [
    "Client", "Lead", "OutreachLog", "QualifiedLead",
    "Transaction", "ABTest", "SystemConfig", "Metric",
    "client_from_row", "lead_from_row", "outreach_log_from_row",
    "qualified_lead_from_row", "transaction_from_row", "ab_test_from_row",
    "system_config_from_row", "metric_from_row",
    "get_client", "get_lead", "create_client", "create_lead",
    "record_outreach", "record_reply", "qualify_lead",
    "create_transaction", "create_ab_test", "record_metric",
    "get_pending_leads", "get_client_stats", "get_daily_metrics",
]