# MatchSMB Dashboard

## Overview

The dashboard is a Flask web application served on port 3000 — the team's single public surface.

## Quick Start

```bash
cd /home/team/shared
./src/deployment/deploy_dashboard.sh
```

This starts the dashboard on `http://0.0.0.0:3000`.

## Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | HTML dashboard overview |
| `/health` | GET | Health check (JSON) |
| `/clients` | GET | JSON list of all clients |
| `/clients/<id>` | GET | Client detail + stats |
| `/metrics` | GET | JSON daily metrics |

## Architecture Decision

The dashboard Flask app listens on port 3000 (the public surface). For the MVP, it serves both HTML and API routes directly. In production, the backend API could run on a loopback port with nginx proxying `/api` requests.

## Security

- Basic auth protection (configurable via `DASHBOARD_USERNAME` / `DASHBOARD_PASSWORD`)
- Change the default password in production

## Stopping

```bash
./src/deployment/deploy_dashboard.sh --stop
```