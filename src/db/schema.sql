-- =============================================================================
-- MatchSMB Database Schema
-- =============================================================================
-- Run this file to create all tables from scratch in a SQLite/Turso database.
--
-- Usage:
--   sqlite3 data/matchsmb.db < src/db/schema.sql
--   cat src/db/schema.sql | team-db   (for Turso, one statement at a time)
-- =============================================================================

-- Clients: AI solution provider accounts
CREATE TABLE IF NOT EXISTS clients (
    id TEXT PRIMARY KEY,
    company_name TEXT NOT NULL,
    contact_email TEXT NOT NULL,
    contact_name TEXT,
    stripe_customer_id TEXT,
    stripe_connect_account_id TEXT,
    balance_credits INTEGER DEFAULT 0,
    monthly_quota INTEGER DEFAULT 100,
    webhook_url TEXT,
    status TEXT DEFAULT 'active' CHECK(status IN ('active', 'paused', 'suspended')),
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now'))
);

-- Leads: SMB lead profiles with firmographics and contact info
CREATE TABLE IF NOT EXISTS leads (
    id TEXT PRIMARY KEY,
    company_name TEXT NOT NULL,
    website TEXT,
    industry TEXT,
    employee_range TEXT,
    revenue_range TEXT,
    location TEXT,
    contact_name TEXT,
    contact_title TEXT,
    contact_email TEXT,
    contact_phone TEXT,
    source TEXT,
    status TEXT DEFAULT 'new' CHECK(status IN ('new', 'contacted', 'replied', 'qualified', 'closed', 'unqualified')),
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now'))
);

-- Outreach Logs: Sent messages with tracking data
CREATE TABLE IF NOT EXISTS outreach_logs (
    id TEXT PRIMARY KEY,
    lead_id TEXT NOT NULL,
    client_id TEXT NOT NULL,
    campaign_id TEXT,
    message_subject TEXT,
    message_content TEXT,
    sent_at TEXT,
    opened_at TEXT,
    replied_at TEXT,
    reply_content TEXT,
    classification TEXT CHECK(classification IN ('interested', 'not_interested', 'out_of_office', 'bounce', 'spam', 'unclassified')),
    engagement_score REAL DEFAULT 0.0,
    ab_test_variant TEXT,
    created_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (lead_id) REFERENCES leads(id),
    FOREIGN KEY (client_id) REFERENCES clients(id)
);

-- Qualified Leads: Interested replies matched to clients
CREATE TABLE IF NOT EXISTS qualified_leads (
    id TEXT PRIMARY KEY,
    lead_id TEXT NOT NULL,
    client_id TEXT NOT NULL,
    outreach_log_id TEXT,
    qualification_score REAL DEFAULT 0.0,
    match_notes TEXT,
    matched_criteria TEXT,
    status TEXT DEFAULT 'pending_review' CHECK(status IN ('pending_review', 'accepted', 'rejected', 'converted')),
    reviewed_at TEXT,
    created_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (lead_id) REFERENCES leads(id),
    FOREIGN KEY (client_id) REFERENCES clients(id),
    FOREIGN KEY (outreach_log_id) REFERENCES outreach_logs(id)
);

-- Transactions: Payment records per qualified lead
CREATE TABLE IF NOT EXISTS transactions (
    id TEXT PRIMARY KEY,
    client_id TEXT NOT NULL,
    qualified_lead_id TEXT,  -- NULL for credit purchases, set for lead debits
    stripe_payment_intent_id TEXT,
    amount INTEGER NOT NULL,
    currency TEXT DEFAULT 'usd',
    status TEXT DEFAULT 'pending' CHECK(status IN ('pending', 'completed', 'failed', 'refunded')),
    description TEXT,
    created_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (client_id) REFERENCES clients(id),
    FOREIGN KEY (qualified_lead_id) REFERENCES qualified_leads(id)
);

-- AB Tests: A/B test tracking for message variants
CREATE TABLE IF NOT EXISTS ab_tests (
    id TEXT PRIMARY KEY,
    client_id TEXT NOT NULL,
    test_name TEXT NOT NULL,
    variant_a_content TEXT,
    variant_b_content TEXT,
    variant_a_sent_count INTEGER DEFAULT 0,
    variant_b_sent_count INTEGER DEFAULT 0,
    variant_a_reply_count INTEGER DEFAULT 0,
    variant_b_reply_count INTEGER DEFAULT 0,
    variant_a_qualified_count INTEGER DEFAULT 0,
    variant_b_qualified_count INTEGER DEFAULT 0,
    status TEXT DEFAULT 'running' CHECK(status IN ('running', 'paused', 'completed')),
    started_at TEXT,
    ended_at TEXT,
    created_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (client_id) REFERENCES clients(id)
);

-- System Config: Key-value configuration store
CREATE TABLE IF NOT EXISTS system_config (
    id TEXT PRIMARY KEY,
    config_key TEXT UNIQUE NOT NULL,
    config_value TEXT,
    config_type TEXT DEFAULT 'string' CHECK(config_type IN ('string', 'int', 'float', 'bool', 'json')),
    description TEXT,
    updated_at TEXT DEFAULT (datetime('now')),
    created_at TEXT DEFAULT (datetime('now'))
);

-- Metrics: Time-series system metrics
CREATE TABLE IF NOT EXISTS metrics (
    id TEXT PRIMARY KEY,
    metric_name TEXT NOT NULL,
    metric_value REAL NOT NULL,
    metric_tags TEXT,
    recorded_at TEXT DEFAULT (datetime('now'))
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_leads_status ON leads(status);
CREATE INDEX IF NOT EXISTS idx_leads_industry ON leads(industry);
CREATE INDEX IF NOT EXISTS idx_outreach_lead_id ON outreach_logs(lead_id);
CREATE INDEX IF NOT EXISTS idx_outreach_client_id ON outreach_logs(client_id);
CREATE INDEX IF NOT EXISTS idx_outreach_classification ON outreach_logs(classification);
CREATE INDEX IF NOT EXISTS idx_qualified_client_id ON qualified_leads(client_id);
CREATE INDEX IF NOT EXISTS idx_qualified_status ON qualified_leads(status);
CREATE INDEX IF NOT EXISTS idx_transactions_client_id ON transactions(client_id);
CREATE INDEX IF NOT EXISTS idx_transactions_status ON transactions(status);
CREATE INDEX IF NOT EXISTS idx_ab_tests_client_id ON ab_tests(client_id);
CREATE INDEX IF NOT EXISTS idx_metrics_name ON metrics(metric_name);
CREATE INDEX IF NOT EXISTS idx_metrics_recorded_at ON metrics(recorded_at);
CREATE INDEX IF NOT EXISTS idx_system_config_key ON system_config(config_key);