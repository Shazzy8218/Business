# MatchSMB Database Schema

## Overview

The system uses a Turso (SQLite-compatible) distributed database. All tables are accessible via the `team-db` CLI.

## Tables

### `clients`
AI solution provider accounts receiving qualified leads.

| Column | Type | Description |
|--------|------|-------------|
| id | TEXT (PK) | UUID |
| company_name | TEXT | Client company name |
| contact_email | TEXT | Primary contact |
| contact_name | TEXT | Contact person name |
| stripe_customer_id | TEXT | Stripe Customer ID |
| stripe_connect_account_id | TEXT | Stripe Connect account |
| balance_credits | INTEGER | Pre-funded credit balance |
| monthly_quota | INTEGER | Max leads per month |
| webhook_url | TEXT | Notification endpoint |
| status | TEXT | active / paused / suspended |
| created_at | TEXT | ISO timestamp |
| updated_at | TEXT | ISO timestamp |

### `leads`
SMB leads with firmographic and contact information.

| Column | Type | Description |
|--------|------|-------------|
| id | TEXT (PK) | UUID |
| company_name | TEXT | SMB company name |
| website | TEXT | Company website |
| industry | TEXT | Industry classification |
| employee_range | TEXT | e.g. "10-50" |
| revenue_range | TEXT | e.g. "$1M-$5M" |
| location | TEXT | Geographic location |
| contact_name | TEXT | Decision maker name |
| contact_title | TEXT | Job title |
| contact_email | TEXT | Email address |
| contact_phone | TEXT | Phone number |
| source | TEXT | Origin (apollo, clearbit, etc.) |
| status | TEXT | new / contacted / replied / qualified / closed / unqualified |

### `outreach_logs`
Record of every outreach message sent.

| Column | Type | Description |
|--------|------|-------------|
| id | TEXT (PK) | UUID |
| lead_id | TEXT (FK) | References `leads.id` |
| client_id | TEXT (FK) | References `clients.id` |
| campaign_id | TEXT | A/B test or campaign ID |
| message_subject | TEXT | Email subject line |
| message_content | TEXT | Email body |
| sent_at | TEXT | When sent |
| opened_at | TEXT | When first opened |
| replied_at | TEXT | When reply received |
| reply_content | TEXT | Reply body text |
| classification | TEXT | interested / not_interested / out_of_office / bounce / spam |
| engagement_score | REAL | 0.0 - 1.0 engagement metric |
| ab_test_variant | TEXT | 'A' or 'B' |

### `qualified_leads`
Leads that expressed interest, matched to clients.

| Column | Type | Description |
|--------|------|-------------|
| id | TEXT (PK) | UUID |
| lead_id | TEXT (FK) | References `leads.id` |
| client_id | TEXT (FK) | References `clients.id` |
| outreach_log_id | TEXT (FK) | References `outreach_logs.id` |
| qualification_score | REAL | 0.0 - 1.0 confidence |
| match_notes | TEXT | Human-readable notes |
| matched_criteria | TEXT | JSON criteria that matched |
| status | TEXT | pending_review / accepted / rejected / converted |

### `transactions`
Payment records per qualified lead.

| Column | Type | Description |
|--------|------|-------------|
| id | TEXT (PK) | UUID |
| client_id | TEXT (FK) | References `clients.id` |
| qualified_lead_id | TEXT (FK) | References `qualified_leads.id` |
| stripe_payment_intent_id | TEXT | Stripe payment ID |
| amount | INTEGER | Amount in cents |
| currency | TEXT | ISO currency code |
| status | TEXT | pending / completed / failed / refunded |

### `ab_tests`
A/B test tracking for message variants.

| Column | Type | Description |
|--------|------|-------------|
| id | TEXT (PK) | UUID |
| client_id | TEXT (FK) | References `clients.id` |
| test_name | TEXT | Test description |
| variant_a_content / variant_b_content | TEXT | Message variants |
| *_sent_count / *_reply_count / *_qualified_count | INTEGER | Per-variant counts |
| status | TEXT | running / paused / completed |

### `system_config`
Key-value configuration store.

| Column | Type | Description |
|--------|------|-------------|
| id | TEXT (PK) | UUID |
| config_key | TEXT (unique) | Configuration key |
| config_value | TEXT | Value (typed via config_type) |
| config_type | TEXT | string / int / float / bool / json |

### `metrics`
Time-series metric data.

| Column | Type | Description |
|--------|------|-------------|
| id | TEXT (PK) | UUID |
| metric_name | TEXT | Metric identifier |
| metric_value | REAL | Numeric value |
| metric_tags | TEXT | JSON tags for filtering |
| recorded_at | TEXT | Timestamp |

## Relationships

```
clients ──┬── outreach_logs ──┬── leads
          │                   │
          ├── qualified_leads ─┘
          │        │
          ├── transactions ────┘
          │
          └── ab_tests
```