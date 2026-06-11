"""
MatchSMB Owner Monitoring Dashboard

A minimal, secure FastAPI dashboard that monitors the autonomous lead generation system.
Reads from team-db (Turso/SQLite) and optionally Stripe for live revenue data.
"""

import json
import os
import subprocess
import time
from datetime import datetime, timedelta, timezone
UTC = timezone.utc
from pathlib import Path
from typing import Optional

# Ensure ~/.local/bin is in PATH for team-db CLI
_local_bin = os.path.expanduser("~/.local/bin")
_env_path = os.environ.get("PATH", "")
if _local_bin not in _env_path:
    os.environ["PATH"] = f"{_local_bin}:{_env_path}"
TEAM_DB_CMD = "team-db"

import jwt
from fastapi import FastAPI, HTTPException, Depends, status, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel

# ─── Configuration ──────────────────────────────────────────────────────────────

APP_DIR = Path(__file__).parent
STATIC_DIR = APP_DIR / "static"

# Auth
API_KEY = os.environ.get("DASHBOARD_API_KEY", "matchsmb-admin-key-change-me")
JWT_SECRET = os.environ.get("JWT_SECRET", "matchsmb-jwt-secret-change-me")
JWT_ALGO = "HS256"
JWT_EXPIRY_HOURS = 24

# Stripe (optional — graceful fallback if not configured)
STRIPE_SECRET_KEY = os.environ.get("STRIPE_SECRET_KEY", "")

# Business config
LEAD_PRICE_CENTS = int(os.environ.get("LEAD_PRICE", "5000"))  # $50 default

# System start time for uptime tracking
SYSTEM_START_TIME = time.time()

# ─── FastAPI App ────────────────────────────────────────────────────────────────

app = FastAPI(title="MatchSMB Dashboard", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

security = HTTPBearer(auto_error=False)

# ─── Helpers ────────────────────────────────────────────────────────────────────

def run_db_query(sql: str) -> list:
    """Run a SQL query via team-db CLI and return parsed JSON results."""
    try:
        result = subprocess.run(
            [TEAM_DB_CMD, sql],
            capture_output=True,
            text=True,
            timeout=15,
            env=os.environ,
        )
        if result.returncode != 0:
            print(f"[DB Error] {result.stderr}")
            return []
        output = result.stdout.strip()
        if not output:
            return []
        return json.loads(output)
    except Exception as e:
        print(f"[DB Exception] {e}")
        return []


def verify_token(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)):
    """Verify JWT token or API key."""
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication",
        )
    token = credentials.credentials
    
    # Try API key first (direct)
    if token == API_KEY:
        return {"role": "admin", "method": "api_key"}
    
    # Try JWT
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGO])
        return payload
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
        )


def get_stripe_revenue():
    """Fetch revenue data from Stripe (graceful fallback)."""
    if not STRIPE_SECRET_KEY:
        return {
            "total_revenue": 0,
            "monthly_revenue": 0,
            "pending_payouts": 0,
            "connected": False,
        }
    try:
        import stripe
        stripe.api_key = STRIPE_SECRET_KEY
        
        # Get balance transactions for current month
        now = datetime.now(UTC)
        month_start = datetime(now.year, now.month, 1).timestamp()
        
        transactions = stripe.BalanceTransaction.list(
            created={"gte": int(month_start)},
            limit=100,
        )
        
        total = sum(t.amount for t in transactions.auto_paging_iter() if t.type in ("charge", "payment"))
        monthly = sum(t.amount for t in transactions.auto_paging_iter() if t.created >= month_start and t.type in ("charge", "payment"))
        
        # Get pending payouts
        balance = stripe.Balance.retrieve()
        pending = sum(b.amount for b in balance.pending if b.currency == "usd")
        
        return {
            "total_revenue": total / 100 if total else 0,
            "monthly_revenue": monthly / 100 if monthly else 0,
            "pending_payouts": pending / 100 if pending else 0,
            "connected": True,
        }
    except Exception as e:
        print(f"[Stripe Error] {e}")
        return {
            "total_revenue": 0,
            "monthly_revenue": 0,
            "pending_payouts": 0,
            "connected": False,
            "error": str(e),
        }


# ─── Auth Routes ────────────────────────────────────────────────────────────────

class LoginRequest(BaseModel):
    api_key: str


@app.post("/api/auth/login")
async def login(req: LoginRequest):
    """Exchange API key for a JWT session token."""
    if req.api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API key")
    
    now = datetime.now(UTC)
    expiry = now + timedelta(hours=JWT_EXPIRY_HOURS)
    token = jwt.encode(
        {"role": "admin", "exp": expiry, "iat": now},
        JWT_SECRET,
        algorithm=JWT_ALGO,
    )
    return {"token": token, "expires_in": JWT_EXPIRY_HOURS * 3600}


# ─── Dashboard API Routes ───────────────────────────────────────────────────────

@app.get("/api/health")
async def health(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)):
    """System health check."""
    try:
        verify_token(credentials)
    except HTTPException:
        # Health endpoint is public for monitoring
        pass
    
    uptime_seconds = time.time() - SYSTEM_START_TIME
    uptime_str = str(timedelta(seconds=int(uptime_seconds)))
    
    # Quick DB check
    db_ok = False
    try:
        result = run_db_query("SELECT 1 as ping")
        db_ok = len(result) > 0 and result[0].get("ping") == 1
    except Exception:
        pass
    
    return {
        "status": "healthy" if db_ok else "degraded",
        "uptime": uptime_str,
        "uptime_seconds": int(uptime_seconds),
        "database": "connected" if db_ok else "error",
        "version": "1.0.0",
        "timestamp": datetime.now(UTC).isoformat(),
    }


@app.get("/api/dashboard/summary")
async def dashboard_summary(credentials: HTTPAuthorizationCredentials = Depends(verify_token)):
    """Aggregated metrics for the dashboard overview."""
    # Leads data
    all_leads = run_db_query("SELECT status FROM leads")
    total_leads = len(all_leads)
    qualified = sum(1 for l in all_leads if l.get("status") == "qualified")
    contacted = sum(1 for l in all_leads if l.get("status") in ("contacted", "qualified", "disqualified"))
    discovered = sum(1 for l in all_leads if l.get("status") == "discovered")
    disqualified = sum(1 for l in all_leads if l.get("status") == "disqualified")
    
    conversion_rate = (qualified / total_leads * 100) if total_leads > 0 else 0
    
    # Client balances
    clients = run_db_query("SELECT id, name, email, balance FROM clients")
    total_client_balance = sum(c.get("balance", 0) for c in clients)
    client_count = len(clients)
    
    # Outreach stats
    outreach = run_db_query("SELECT status FROM outreach_logs")
    total_outreach = len(outreach)
    sent = sum(1 for o in outreach if o.get("status") in ("sent", "delivered", "opened"))
    failed = sum(1 for o in outreach if o.get("status") == "failed")
    
    # Transaction stats
    transactions = run_db_query("SELECT amount, type FROM transactions")
    total_revenue = sum(
        abs(t.get("amount", 0)) / 100
        for t in transactions
        if t.get("type") in ("lead_debit", "credit_purchase")
    )
    
    # Recent activity (leads in last 24h)
    last_24h = sum(1 for l in all_leads if l.get("created_at"))
    
    # Stripe revenue (optional)
    stripe_data = get_stripe_revenue()
    
    return {
        "leads": {
            "total": total_leads,
            "discovered": discovered,
            "contacted": contacted,
            "qualified": qualified,
            "disqualified": disqualified,
            "conversion_rate": round(float(conversion_rate), 2),
        },
        "outreach": {
            "total": total_outreach,
            "sent": sent,
            "failed": failed,
            "reply_rate": round(float(qualified / total_outreach * 100), 2) if total_outreach > 0 else 0.0,
        },
        "revenue": {
            "total_revenue": round(total_revenue, 2),
            "client_balances": round(total_client_balance / 100, 2),
            "stripe": stripe_data,
            "lead_price": LEAD_PRICE_CENTS / 100,
        },
        "clients": {
            "total": client_count,
            "total_balance_cents": total_client_balance,
        },
        "system": {
            "uptime": str(timedelta(seconds=int(time.time() - SYSTEM_START_TIME))),
            "last_update": datetime.now(UTC).isoformat(),
        },
    }


@app.get("/api/leads")
async def get_leads(
    status: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    credentials: HTTPAuthorizationCredentials = Depends(verify_token),
):
    """Get leads with optional filters."""
    where = ""
    params = []
    if status:
        where = f"WHERE status = '{status}'"
    
    query = f"SELECT id, company_name, dm_name, dm_email, dm_role, website, status, created_at FROM leads {where} ORDER BY created_at DESC LIMIT {limit} OFFSET {offset}"
    leads = run_db_query(query)
    return {"leads": leads, "total": len(leads), "limit": limit, "offset": offset}


@app.get("/api/clients")
async def get_clients(credentials: HTTPAuthorizationCredentials = Depends(verify_token)):
    """Get all clients with balances."""
    clients = run_db_query("SELECT id, name, email, balance, created_at FROM clients ORDER BY created_at DESC")
    return {"clients": clients}


@app.get("/api/transactions")
async def get_transactions(
    limit: int = 50,
    offset: int = 0,
    credentials: HTTPAuthorizationCredentials = Depends(verify_token),
):
    """Get financial transactions."""
    txns = run_db_query(
        f"SELECT id, client_id, lead_id, amount, type, created_at FROM transactions ORDER BY created_at DESC LIMIT {limit} OFFSET {offset}"
    )
    return {"transactions": txns}


@app.get("/api/settings")
async def get_settings(credentials: HTTPAuthorizationCredentials = Depends(verify_token)):
    """Get current global settings/toggles."""
    settings_rows = run_db_query("SELECT key, value FROM config WHERE key IN ('pause_outreach', 'auto_pause_threshold', 'lead_price')")
    
    settings = {
        "pause_outreach": False,
        "auto_pause_threshold": 500,
        "lead_price": LEAD_PRICE_CENTS / 100,
    }
    
    for row in settings_rows:
        key = row.get("key")
        val = row.get("value")
        if key == "pause_outreach":
            settings["pause_outreach"] = val.lower() == "true"
        elif key == "auto_pause_threshold":
            settings["auto_pause_threshold"] = float(val)
        elif key == "lead_price":
            settings["lead_price"] = float(val)
    
    return settings


class SettingUpdate(BaseModel):
    key: str
    value: str


@app.post("/api/settings")
async def update_setting(
    setting: SettingUpdate,
    credentials: HTTPAuthorizationCredentials = Depends(verify_token),
):
    """Update a global toggle/setting."""
    valid_keys = {"pause_outreach", "auto_pause_threshold", "lead_price"}
    if setting.key not in valid_keys:
        raise HTTPException(status_code=400, detail=f"Invalid setting key. Valid: {valid_keys}")
    
    # Check if key exists
    existing = run_db_query(f"SELECT key FROM config WHERE key = '{setting.key}'")
    
    if existing:
        run_db_query(f"UPDATE config SET value = '{setting.value}' WHERE key = '{setting.key}'")
    else:
        run_db_query(f"INSERT INTO config (key, value) VALUES ('{setting.key}', '{setting.value}')")
    
    return {"ok": True, "key": setting.key, "value": setting.value}


@app.get("/api/stripe/revenue")
async def stripe_revenue(credentials: HTTPAuthorizationCredentials = Depends(verify_token)):
    """Get live Stripe revenue data."""
    return get_stripe_revenue()


# ─── Static File Serving (SPA) ──────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def serve_index():
    html_path = STATIC_DIR / "index.html"
    if html_path.exists():
        return HTMLResponse(content=html_path.read_text())
    return HTMLResponse("<h1>MatchSMB Dashboard</h1><p>Frontend not built yet.</p>")


@app.get("/static/{path:path}")
async def serve_static(path: str):
    file_path = STATIC_DIR / path
    if file_path.exists() and file_path.is_file():
        return FileResponse(str(file_path))
    raise HTTPException(status_code=404, detail="File not found")


# ─── Startup ────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=3000)