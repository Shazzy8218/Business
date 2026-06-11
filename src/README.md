# MatchSMB — Fully Autonomous SMB Lead Generation Platform

MatchSMB is an AI agentic system that identifies, engages, and qualifies SMB leads for AI solution providers — operating 24/7 without human intervention.

## Architecture

```
src/
├── agent1_scanner/       # Niche Scanner — finds SMBs matching client criteria
├── agent2_profiler/      # SMB Profiler — enriches lead data with firmographics
├── agent3_generator/     # Outreach Generator — crafts personalized messages
├── agent4_outreach/      # Outreach Engine — sends & tracks email campaigns
├── agent5_monetization/  # Monetization Engine — billing & lead qualification
├── dashboard/            # Dashboard backend for monitoring
├── configs/              # Configuration management (env, settings)
├── db/                   # Database layer (models, migrations, queries)
├── deployment/           # Deployment scripts (AWS Lambda, Cloud Functions)
├── ci_cd/                # CI/CD pipeline templates (GitHub Actions)
└── tests/                # Test suite (unit + integration)
```

## Agent Pipeline

```
Client Config → Agent1 (Scanner) → Agent2 (Profiler) → Agent3 (Generator)
    → Agent4 (Outreach) → Agent5 (Monetization) → Dashboard
```

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Copy environment config
cp .env.template .env
# Edit .env with your API keys

# Run the pipeline
python -m src.orchestrator
```

## Database

Uses Turso (SQLite-compatible distributed DB). Schema managed via `src/db/schema.sql`.
Tables: clients, leads, outreach_logs, qualified_leads, transactions, ab_tests, system_config, metrics.