"""
MatchSMB Data Models — Dataclass representations of database rows.

Each model maps to a table in the Turso SQLite database.
Provides from_row() factory methods to convert query results to objects.
"""

from dataclasses import dataclass, field, asdict
from typing import Optional
from datetime import datetime


# --- Enums as string constants ---

class ClientStatus:
    ACTIVE = "active"
    PAUSED = "paused"
    SUSPENDED = "suspended"


class LeadStatus:
    NEW = "new"
    CONTACTED = "contacted"
    REPLIED = "replied"
    QUALIFIED = "qualified"
    CLOSED = "closed"
    UNQUALIFIED = "unqualified"


class OutreachClassification:
    INTERESTED = "interested"
    NOT_INTERESTED = "not_interested"
    OUT_OF_OFFICE = "out_of_office"
    BOUNCE = "bounce"
    SPAM = "spam"
    UNCLASSIFIED = "unclassified"


class QualifiedLeadStatus:
    PENDING_REVIEW = "pending_review"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    CONVERTED = "converted"


class TransactionStatus:
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    REFUNDED = "refunded"


class ABTestStatus:
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"


# --- Data Models ---

@dataclass
class Client:
    """AI solution provider client account."""
    id: str
    company_name: str
    contact_email: str
    contact_name: Optional[str] = None
    stripe_customer_id: Optional[str] = None
    stripe_connect_account_id: Optional[str] = None
    balance_credits: int = 0
    monthly_quota: int = 100
    webhook_url: Optional[str] = None
    status: str = ClientStatus.ACTIVE
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Lead:
    """SMB lead profile with firmographics and contact info."""
    id: str
    company_name: str
    website: Optional[str] = None
    industry: Optional[str] = None
    employee_range: Optional[str] = None
    revenue_range: Optional[str] = None
    location: Optional[str] = None
    contact_name: Optional[str] = None
    contact_title: Optional[str] = None
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    source: Optional[str] = None
    status: str = LeadStatus.NEW
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class OutreachLog:
    """Record of an outreach message sent to a lead."""
    id: str
    lead_id: str
    client_id: str
    campaign_id: Optional[str] = None
    message_subject: Optional[str] = None
    message_content: Optional[str] = None
    sent_at: Optional[str] = None
    opened_at: Optional[str] = None
    replied_at: Optional[str] = None
    reply_content: Optional[str] = None
    classification: str = OutreachClassification.UNCLASSIFIED
    engagement_score: float = 0.0
    ab_test_variant: Optional[str] = None
    created_at: Optional[str] = None

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class QualifiedLead:
    """A lead that expressed interest, matched to a client."""
    id: str
    lead_id: str
    client_id: str
    outreach_log_id: Optional[str] = None
    qualification_score: float = 0.0
    match_notes: Optional[str] = None
    matched_criteria: Optional[str] = None  # JSON string
    status: str = QualifiedLeadStatus.PENDING_REVIEW
    reviewed_at: Optional[str] = None
    created_at: Optional[str] = None

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Transaction:
    """Payment transaction for a qualified lead."""
    id: str
    client_id: str
    qualified_lead_id: str
    stripe_payment_intent_id: Optional[str] = None
    amount: int = 0
    currency: str = "usd"
    status: str = TransactionStatus.PENDING
    description: Optional[str] = None
    created_at: Optional[str] = None

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class ABTest:
    """A/B test tracking message variant performance."""
    id: str
    client_id: str
    test_name: str
    variant_a_content: Optional[str] = None
    variant_b_content: Optional[str] = None
    variant_a_sent_count: int = 0
    variant_b_sent_count: int = 0
    variant_a_reply_count: int = 0
    variant_b_reply_count: int = 0
    variant_a_qualified_count: int = 0
    variant_b_qualified_count: int = 0
    status: str = ABTestStatus.RUNNING
    started_at: Optional[str] = None
    ended_at: Optional[str] = None
    created_at: Optional[str] = None

    def to_dict(self) -> dict:
        return asdict(self)

    @property
    def variant_a_reply_rate(self) -> float:
        if self.variant_a_sent_count == 0:
            return 0.0
        return self.variant_a_reply_count / self.variant_a_sent_count

    @property
    def variant_b_reply_rate(self) -> float:
        if self.variant_b_sent_count == 0:
            return 0.0
        return self.variant_b_reply_count / self.variant_b_sent_count


@dataclass
class SystemConfig:
    """System-level configuration key-value store."""
    id: str
    config_key: str
    config_value: Optional[str] = None
    config_type: str = "string"
    description: Optional[str] = None
    updated_at: Optional[str] = None
    created_at: Optional[str] = None

    def to_dict(self) -> dict:
        return asdict(self)

    def get_typed_value(self):
        """Return config_value coerced to its declared type."""
        if self.config_value is None:
            return None
        if self.config_type == "int":
            return int(self.config_value)
        elif self.config_type == "float":
            return float(self.config_value)
        elif self.config_type == "bool":
            return self.config_value.lower() in ("true", "1", "yes")
        elif self.config_type == "json":
            import json
            return json.loads(self.config_value)
        return self.config_value


@dataclass
class Metric:
    """Time-series metric for system monitoring."""
    id: str
    metric_name: str
    metric_value: float
    metric_tags: Optional[str] = None  # JSON string
    recorded_at: Optional[str] = None

    def to_dict(self) -> dict:
        return asdict(self)


# --- Factory functions ---

def client_from_row(row: dict) -> Client:
    """Create a Client from a database row dict."""
    if row is None:
        return None
    return Client(**{k: v for k, v in row.items() if k in Client.__dataclass_fields__})


def lead_from_row(row: dict) -> Lead:
    """Create a Lead from a database row dict."""
    if row is None:
        return None
    return Lead(**{k: v for k, v in row.items() if k in Lead.__dataclass_fields__})


def outreach_log_from_row(row: dict) -> OutreachLog:
    """Create an OutreachLog from a database row dict."""
    if row is None:
        return None
    return OutreachLog(**{k: v for k, v in row.items() if k in OutreachLog.__dataclass_fields__})


def qualified_lead_from_row(row: dict) -> QualifiedLead:
    """Create a QualifiedLead from a database row dict."""
    if row is None:
        return None
    return QualifiedLead(**{k: v for k, v in row.items() if k in QualifiedLead.__dataclass_fields__})


def transaction_from_row(row: dict) -> Transaction:
    """Create a Transaction from a database row dict."""
    if row is None:
        return None
    return Transaction(**{k: v for k, v in row.items() if k in Transaction.__dataclass_fields__})


def ab_test_from_row(row: dict) -> ABTest:
    """Create an ABTest from a database row dict."""
    if row is None:
        return None
    return ABTest(**{k: v for k, v in row.items() if k in ABTest.__dataclass_fields__})


def system_config_from_row(row: dict) -> SystemConfig:
    """Create a SystemConfig from a database row dict."""
    if row is None:
        return None
    return SystemConfig(**{k: v for k, v in row.items() if k in SystemConfig.__dataclass_fields__})


def metric_from_row(row: dict) -> Metric:
    """Create a Metric from a database row dict."""
    if row is None:
        return None
    return Metric(**{k: v for k, v in row.items() if k in Metric.__dataclass_fields__})