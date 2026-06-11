# MatchSMB Architecture

## System Overview

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│  Data APIs  │────▶│  Agent 1    │────▶│  Agent 2    │
│ (Apollo,    │     │  Scanner    │     │  Profiler   │
│  Clearbit)  │     │             │     │             │
└─────────────┘     └─────────────┘     └─────────────┘
                                              │
                                              ▼
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│  Dashboard  │◀────│  Agent 5    │◀────│  Agent 3    │
│  (Flask)    │     │  Monetize   │     │  Generator  │
│             │     │             │     │             │
└─────────────┘     └─────────────┘     └─────────────┘
                           │                   │
                           ▼                   ▼
                    ┌─────────────┐     ┌─────────────┐
                    │  Stripe     │     │  Agent 4    │
                    │  Payments   │     │  Outreach   │
                    └─────────────┘     └─────────────┘
                                              │
                                              ▼
                                       ┌─────────────┐
                                       │  SendGrid   │
                                       │  Email      │
                                       └─────────────┘
```

## Key Design Decisions

### Turso/SQLite Database
- All agents share the same Turso database via `team-db` CLI
- Simple, zero-config, serverless
- Perfect for the MVP phase

### Python Monorepo
- All code in a single `src/` package
- Each agent is a sub-package with its own responsibilities
- Shared `configs/` and `db/` modules

### Pay-per-Lead Revenue Model
- Clients pre-fund a balance
- Each qualified lead triggers an automatic Stripe charge
- No subscriptions — pure performance pricing

### Dashboard (Port 3000)
- Flask-based web UI for the platform owner
- Shows real-time stats: clients, leads, revenue, outreach metrics
- Health check endpoint for monitoring

## Data Flow

1. **Scanner** queries external APIs to find SMBs
2. **Profiler** enriches each lead with firmographics
3. **Generator** crafts personalized email using LLMs
4. **Outreach** sends email via SendGrid with tracking
5. When a reply comes in, it's classified by LLM
6. If "interested", **Monetization** charges the client via Stripe
7. Dashboard reflects all activity in real-time