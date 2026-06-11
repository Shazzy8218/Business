# MatchSMB Agent Modules

## Agent 1: Niche Scanner (`agent1_scanner/`)
**Purpose:** Discovers SMBs matching client criteria from data sources.

- `scanner.py` — `NicheScanner` class with pluggable source handlers
- Sources: Apollo.io, Clearbit, custom feeds
- Outputs: Creates `leads` rows via `create_lead()`

## Agent 2: SMB Profiler (`agent2_profiler/`)
**Purpose:** Enriches lead data with firmographic details.

- `profiler.py` — `SMBProfiler` class
- Uses external enrichment APIs or LLM inference
- Outputs: Updated lead records with enriched fields

## Agent 3: Outreach Generator (`agent3_generator/`)
**Purpose:** Crafts personalized outreach messages using LLMs.

- `generator.py` — `OutreachGenerator` class
- Supports A/B message variant generation
- Uses OpenAI or Anthropic APIs

## Agent 4: Outreach Engine (`agent4_outreach/`)
**Purpose:** Sends emails, tracks opens/clicks, classifies replies.

- `outreach.py` — `OutreachEngine` class
- SendGrid integration for delivery
- LLM-based response classification

## Agent 5: Monetization Engine (`agent5_monetization/`)
**Purpose:** Handles billing and payment processing.

- `monetization.py` — `MonetizationEngine` class
- Stripe integration for per-lead charges
- Creates qualified_lead and transaction records

## Orchestrator (`orchestrator.py`)
Runs all five agents in sequence as a pipeline.

```
Scanner → Profiler → Generator → Outreach → Monetization
```