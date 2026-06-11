"""
MatchSMB Database Queries — Helper functions for common database operations.

Uses the `team-db` CLI to execute SQL against the shared Turso database.
All functions return dataclass instances or lists thereof.
"""

import json
import uuid
from typing import Optional
from datetime import datetime
from .models import (
    Client, Lead, OutreachLog, QualifiedLead, Transaction, ABTest, SystemConfig, Metric,
    client_from_row, lead_from_row, outreach_log_from_row,
    qualified_lead_from_row, transaction_from_row, ab_test_from_row,
    system_config_from_row, metric_from_row,
)

# --- UUID generation ---

def new_id() -> str:
    """Generate a new UUID4 string."""
    return str(uuid.uuid4())


def _now() -> str:
    """Get current UTC timestamp string."""
    return datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")


# --- Client operations ---

def create_client(
    company_name: str,
    contact_email: str,
    contact_name: Optional[str] = None,
    stripe_customer_id: Optional[str] = None,
    stripe_connect_account_id: Optional[str] = None,
    monthly_quota: int = 100,
    webhook_url: Optional[str] = None,
) -> Client:
    """Create a new client (AI solution provider) account."""
    client_id = new_id()
    import subprocess
    import json as j
    contact_name_val = 'NULL' if contact_name is None else f"'{contact_name}'"
    stripe_id_val = 'NULL' if stripe_customer_id is None else f"'{stripe_customer_id}'"
    stripe_connect_val = 'NULL' if stripe_connect_account_id is None else f"'{stripe_connect_account_id}'"
    webhook_val = 'NULL' if webhook_url is None else f"'{webhook_url}'"
    
    sql = (
        f"INSERT INTO clients (id, company_name, contact_email, contact_name, "
        f"stripe_customer_id, stripe_connect_account_id, monthly_quota, webhook_url, "
        f"created_at, updated_at) VALUES ("
        f"'{client_id}', '{company_name}', '{contact_email}', "
        f"{contact_name_val}, {stripe_id_val}, {stripe_connect_val}, "
        f"{monthly_quota}, {webhook_val}, "
        f"'{_now()}', '{_now()}')"
    )
    result = subprocess.run(["team-db", sql], capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Failed to create client: {result.stderr}")
    return get_client(client_id)


def get_client(client_id: str) -> Optional[Client]:
    """Get a client by ID."""
    import subprocess
    result = subprocess.run(
        ["team-db", f"SELECT * FROM clients WHERE id = '{client_id}'"],
        capture_output=True, text=True
    )
    if result.returncode != 0:
        return None
    rows = json.loads(result.stdout)
    if not rows:
        return None
    return client_from_row(rows[0])


def get_clients(active_only: bool = True) -> list[Client]:
    """Get all clients, optionally filtering to active only."""
    import subprocess
    sql = "SELECT * FROM clients"
    if active_only:
        sql += " WHERE status = 'active'"
    sql += " ORDER BY created_at DESC"
    result = subprocess.run(["team-db", sql], capture_output=True, text=True)
    if result.returncode != 0:
        return []
    rows = json.loads(result.stdout)
    return [client_from_row(r) for r in rows]


# --- Lead operations ---

def create_lead(
    company_name: str,
    website: Optional[str] = None,
    industry: Optional[str] = None,
    employee_range: Optional[str] = None,
    revenue_range: Optional[str] = None,
    location: Optional[str] = None,
    contact_name: Optional[str] = None,
    contact_title: Optional[str] = None,
    contact_email: Optional[str] = None,
    contact_phone: Optional[str] = None,
    source: Optional[str] = None,
) -> Lead:
    """Create a new SMB lead."""
    lead_id = new_id()
    import subprocess
    website_val = 'NULL' if website is None else f"'{website}'"
    industry_val = 'NULL' if industry is None else f"'{industry}'"
    employee_val = 'NULL' if employee_range is None else f"'{employee_range}'"
    revenue_val = 'NULL' if revenue_range is None else f"'{revenue_range}'"
    location_val = 'NULL' if location is None else f"'{location}'"
    contact_name_val = 'NULL' if contact_name is None else f"'{contact_name}'"
    contact_title_val = 'NULL' if contact_title is None else f"'{contact_title}'"
    contact_email_val = 'NULL' if contact_email is None else f"'{contact_email}'"
    contact_phone_val = 'NULL' if contact_phone is None else f"'{contact_phone}'"
    source_val = 'NULL' if source is None else f"'{source}'"

    sql = (
        f"INSERT INTO leads (id, company_name, website, industry, employee_range, "
        f"revenue_range, location, contact_name, contact_title, contact_email, "
        f"contact_phone, source, created_at, updated_at) VALUES ("
        f"'{lead_id}', '{company_name}', "
        f"{website_val}, {industry_val}, {employee_val}, "
        f"{revenue_val}, {location_val}, {contact_name_val}, "
        f"{contact_title_val}, {contact_email_val}, {contact_phone_val}, "
        f"{source_val}, '{_now()}', '{_now()}')"
    )
    result = subprocess.run(["team-db", sql], capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Failed to create lead: {result.stderr}")
    return get_lead(lead_id)


def get_lead(lead_id: str) -> Optional[Lead]:
    """Get a lead by ID."""
    import subprocess, json as j
    result = subprocess.run(
        ["team-db", f"SELECT * FROM leads WHERE id = '{lead_id}'"],
        capture_output=True, text=True
    )
    if result.returncode != 0:
        return None
    rows = j.loads(result.stdout)
    if not rows:
        return None
    return lead_from_row(rows[0])


def get_pending_leads(limit: int = 100) -> list[Lead]:
    """Get leads that haven't been contacted yet."""
    import subprocess, json as j
    result = subprocess.run(
        ["team-db", f"SELECT * FROM leads WHERE status = 'new' ORDER BY created_at ASC LIMIT {limit}"],
        capture_output=True, text=True
    )
    if result.returncode != 0:
        return []
    rows = j.loads(result.stdout)
    return [lead_from_row(r) for r in rows]


# --- Outreach operations ---

def record_outreach(
    lead_id: str,
    client_id: str,
    message_subject: str,
    message_content: str,
    campaign_id: Optional[str] = None,
    ab_test_variant: Optional[str] = None,
) -> OutreachLog:
    """Record an outreach message being sent."""
    log_id = new_id()
    import subprocess
    now = _now()
    campaign_val = 'NULL' if campaign_id is None else f"'{campaign_id}'"
    variant_val = 'NULL' if ab_test_variant is None else f"'{ab_test_variant}'"
    
    sql = (
        f"INSERT INTO outreach_logs (id, lead_id, client_id, campaign_id, "
        f"message_subject, message_content, sent_at, ab_test_variant, classification, created_at) VALUES ("
        f"'{log_id}', '{lead_id}', '{client_id}', "
        f"{campaign_val}, "
        f"'{message_subject}', '{message_content}', "
        f"'{now}', "
        f"{variant_val}, "
        f"'unclassified', '{now}')"
    )
    result = subprocess.run(["team-db", sql], capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Failed to record outreach: {result.stderr}")

    # Update lead status
    subprocess.run(
        ["team-db", f"UPDATE leads SET status = 'contacted', updated_at = '{now}' WHERE id = '{lead_id}'"],
        capture_output=True
    )

    # Update AB test counts if variant is specified
    if ab_test_variant:
        col = "variant_a_sent_count" if ab_test_variant == "A" else "variant_b_sent_count"
        subprocess.run(
            ["team-db", f"UPDATE ab_tests SET {col} = {col} + 1 WHERE id = '{campaign_id}'"],
            capture_output=True
        )

    # Return the created record
    import json as j
    result = subprocess.run(
        ["team-db", f"SELECT * FROM outreach_logs WHERE id = '{log_id}'"],
        capture_output=True, text=True
    )
    rows = j.loads(result.stdout)
    return outreach_log_from_row(rows[0])


def record_reply(
    outreach_log_id: str,
    reply_content: str,
    classification: str = "unclassified",
    engagement_score: float = 0.0,
) -> Optional[OutreachLog]:
    """Record a reply to an outreach message."""
    import subprocess
    now = _now()
    sql = (
        f"UPDATE outreach_logs SET replied_at = '{now}', "
        f"reply_content = '{reply_content}', "
        f"classification = '{classification}', "
        f"engagement_score = {engagement_score} "
        f"WHERE id = '{outreach_log_id}'"
    )
    result = subprocess.run(["team-db", sql], capture_output=True, text=True)
    if result.returncode != 0:
        return None

    # Get the outreach log to find the lead_id
    import json as j
    result = subprocess.run(
        ["team-db", f"SELECT * FROM outreach_logs WHERE id = '{outreach_log_id}'"],
        capture_output=True, text=True
    )
    rows = j.loads(result.stdout)
    if not rows:
        return None
    log = rows[0]

    # Update lead status
    new_status = "replied" if classification != "bounce" else "unqualified"
    subprocess.run(
        ["team-db", f"UPDATE leads SET status = '{new_status}', updated_at = '{now}' WHERE id = '{log['lead_id']}'"],
        capture_output=True
    )

    return outreach_log_from_row(log)


# --- Qualified lead operations ---

def qualify_lead(
    lead_id: str,
    client_id: str,
    outreach_log_id: str,
    qualification_score: float,
    match_notes: Optional[str] = None,
    matched_criteria: Optional[dict] = None,
) -> QualifiedLead:
    """Mark a lead as qualified (interested reply matched to client)."""
    ql_id = new_id()
    criteria_json = json.dumps(matched_criteria) if matched_criteria else None
    import subprocess
    now = _now()
    match_notes_val = 'NULL' if match_notes is None else f"'{match_notes}'"
    criteria_val = 'NULL' if criteria_json is None else f"'{criteria_json}'"
    
    sql = (
        f"INSERT INTO qualified_leads (id, lead_id, client_id, outreach_log_id, "
        f"qualification_score, match_notes, matched_criteria, status, created_at) VALUES ("
        f"'{ql_id}', '{lead_id}', '{client_id}', '{outreach_log_id}', "
        f"{qualification_score}, "
        f"{match_notes_val}, {criteria_val}, "
        f"'pending_review', '{now}')"
    )
    result = subprocess.run(["team-db", sql], capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Failed to qualify lead: {result.stderr}")

    # Update lead status
    subprocess.run(
        ["team-db", f"UPDATE leads SET status = 'qualified', updated_at = '{now}' WHERE id = '{lead_id}'"],
        capture_output=True
    )

    import json as j
    result = subprocess.run(
        ["team-db", f"SELECT * FROM qualified_leads WHERE id = '{ql_id}'"],
        capture_output=True, text=True
    )
    rows = j.loads(result.stdout)
    return qualified_lead_from_row(rows[0])


# --- Transaction operations ---

def create_transaction(
    client_id: str,
    amount: int,
    qualified_lead_id: Optional[str] = None,
    currency: str = "usd",
    stripe_payment_intent_id: Optional[str] = None,
    description: Optional[str] = None,
) -> Transaction:
    """Create a payment transaction for a qualified lead."""
    txn_id = new_id()
    import subprocess
    now = _now()
    stripe_intent_val = 'NULL' if stripe_payment_intent_id is None else f"'{stripe_payment_intent_id}'"
    desc_val = 'NULL' if description is None else f"'{description}'"
    ql_id_val = 'NULL' if qualified_lead_id is None else f"'{qualified_lead_id}'"
    
    sql = (
        f"INSERT INTO transactions (id, client_id, qualified_lead_id, stripe_payment_intent_id, "
        f"amount, currency, status, description, created_at) VALUES ("
        f"'{txn_id}', '{client_id}', {ql_id_val}, "
        f"{stripe_intent_val}, "
        f"{amount}, '{currency}', 'pending', "
        f"{desc_val}, "
        f"'{now}')"
    )
    result = subprocess.run(["team-db", sql], capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Failed to create transaction: {result.stderr}")

    import json as j
    result = subprocess.run(
        ["team-db", f"SELECT * FROM transactions WHERE id = '{txn_id}'"],
        capture_output=True, text=True
    )
    rows = j.loads(result.stdout)
    return transaction_from_row(rows[0])


# --- A/B test operations ---

def create_ab_test(
    client_id: str,
    test_name: str,
    variant_a_content: str,
    variant_b_content: str,
) -> ABTest:
    """Create a new A/B test."""
    test_id = new_id()
    import subprocess
    now = _now()
    sql = (
        f"INSERT INTO ab_tests (id, client_id, test_name, variant_a_content, "
        f"variant_b_content, status, started_at, created_at) VALUES ("
        f"'{test_id}', '{client_id}', '{test_name}', "
        f"'{variant_a_content}', '{variant_b_content}', "
        f"'running', '{now}', '{now}')"
    )
    result = subprocess.run(["team-db", sql], capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Failed to create AB test: {result.stderr}")

    import json as j
    result = subprocess.run(
        ["team-db", f"SELECT * FROM ab_tests WHERE id = '{test_id}'"],
        capture_output=True, text=True
    )
    rows = j.loads(result.stdout)
    return ab_test_from_row(rows[0])


# --- Metrics operations ---

def record_metric(
    metric_name: str,
    metric_value: float,
    metric_tags: Optional[dict] = None,
) -> Metric:
    """Record a system metric."""
    metric_id = new_id()
    tags_json = json.dumps(metric_tags) if metric_tags else None
    import subprocess
    now = _now()
    tags_val = 'NULL' if tags_json is None else f"'{tags_json}'"
    
    sql = (
        f"INSERT INTO metrics (id, metric_name, metric_value, metric_tags, recorded_at) VALUES ("
        f"'{metric_id}', '{metric_name}', {metric_value}, "
        f"{tags_val}, "
        f"'{now}')"
    )
    result = subprocess.run(["team-db", sql], capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Failed to record metric: {result.stderr}")

    import json as j
    result = subprocess.run(
        ["team-db", f"SELECT * FROM metrics WHERE id = '{metric_id}'"],
        capture_output=True, text=True
    )
    rows = j.loads(result.stdout)
    return metric_from_row(rows[0])


def update_client_balance(client_id: str, amount_cents: int) -> bool:
    """Add or subtract from a client's credit balance."""
    import subprocess
    sql = f"UPDATE clients SET balance_credits = balance_credits + ({amount_cents}), updated_at = '{_now()}' WHERE id = '{client_id}'"
    result = subprocess.run(["team-db", sql], capture_output=True, text=True)
    return result.returncode == 0


def update_transaction_status(transaction_id: str, status: str) -> bool:
    """Update the status of a transaction."""
    import subprocess
    sql = f"UPDATE transactions SET status = '{status}', created_at = '{_now()}' WHERE id = '{transaction_id}'"
    result = subprocess.run(["team-db", sql], capture_output=True, text=True)
    return result.returncode == 0


def update_qualified_lead_status(qualified_lead_id: str, status: str) -> bool:
    """Update the status of a qualified lead."""
    import subprocess
    sql = f"UPDATE qualified_leads SET status = '{status}', reviewed_at = '{_now()}' WHERE id = '{qualified_lead_id}'"
    result = subprocess.run(["team-db", sql], capture_output=True, text=True)
    return result.returncode == 0


def get_qualified_lead(qualified_lead_id: str) -> Optional[QualifiedLead]:
    """Get a qualified lead by ID."""
    import subprocess, json as j
    result = subprocess.run(
        ["team-db", f"SELECT * FROM qualified_leads WHERE id = '{qualified_lead_id}'"],
        capture_output=True, text=True
    )
    if result.returncode != 0:
        return None
    rows = j.loads(result.stdout)
    if not rows:
        return None
    return qualified_lead_from_row(rows[0])

def get_client_stats(client_id: str) -> dict:
    """Get aggregate stats for a client."""
    import subprocess, json as j

    # Total qualified leads
    result = subprocess.run(
        ["team-db", f"SELECT COUNT(*) as count FROM qualified_leads WHERE client_id = '{client_id}'"],
        capture_output=True, text=True
    )
    total_qualified = j.loads(result.stdout)[0]["count"] if result.stdout else 0

    # Total outreach sent
    result = subprocess.run(
        ["team-db", f"SELECT COUNT(*) as count FROM outreach_logs WHERE client_id = '{client_id}'"],
        capture_output=True, text=True
    )
    total_outreach = j.loads(result.stdout)[0]["count"] if result.stdout else 0

    # Total replies
    result = subprocess.run(
        ["team-db", f"SELECT COUNT(*) as count FROM outreach_logs WHERE client_id = '{client_id}' AND replied_at IS NOT NULL"],
        capture_output=True, text=True
    )
    total_replies = j.loads(result.stdout)[0]["count"] if result.stdout else 0

    # Total transactions
    result = subprocess.run(
        ["team-db", f"SELECT COUNT(*) as count, COALESCE(SUM(amount), 0) as total_revenue FROM transactions WHERE client_id = '{client_id}' AND status = 'completed'"],
        capture_output=True, text=True
    )
    txn_data = j.loads(result.stdout)[0] if result.stdout else {"count": 0, "total_revenue": 0}

    return {
        "client_id": client_id,
        "total_outreach": total_outreach,
        "total_replies": total_replies,
        "total_qualified": total_qualified,
        "reply_rate": round(total_replies / total_outreach, 4) if total_outreach > 0 else 0.0,
        "total_transactions": txn_data["count"],
        "total_revenue": txn_data["total_revenue"],
    }


def get_daily_metrics(days: int = 7) -> list[dict]:
    """Get daily aggregate metrics for the dashboard."""
    import subprocess, json as j
    # For SQLite, use date functions
    result = subprocess.run(
        ["team-db", f"SELECT date(created_at) as day, COUNT(*) as outreach_sent, "
         f"SUM(CASE WHEN replied_at IS NOT NULL THEN 1 ELSE 0 END) as replies, "
         f"SUM(CASE WHEN classification = 'interested' THEN 1 ELSE 0 END) as interested "
         f"FROM outreach_logs WHERE created_at >= date('now', '-{days} days') "
         f"GROUP BY date(created_at) ORDER BY day DESC"],
        capture_output=True, text=True
    )
    if result.returncode != 0 or not result.stdout:
        return []
    return j.loads(result.stdout)