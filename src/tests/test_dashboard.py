"""
MatchSMB Dashboard — Automated API Tests

Tests all dashboard API endpoints using the FastAPI TestClient.
Covers: health, auth, data retrieval, settings, and edge cases.

Run: python -m pytest src/tests/test_dashboard.py -v
"""

import json
import os
import sys
import time

# Add dashboard dir to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "dashboard"))

import pytest
from fastapi.testclient import TestClient

# Import the FastAPI app (main.py sets up PATH for team-db)
# We need to patch team-db for tests since it requires Turso sync
from unittest.mock import patch, MagicMock

# Move up to src/dashboard to import main
os.chdir(os.path.join(os.path.dirname(__file__), "..", "dashboard"))
from main import app, API_KEY, LEAD_PRICE_CENTS

client = TestClient(app)

# ─── Fixtures ─────────────────────────────────────────────────────────────

@pytest.fixture
def auth_token():
    """Get a valid JWT token for authenticated tests."""
    resp = client.post("/api/auth/login", json={"api_key": API_KEY})
    assert resp.status_code == 200
    return resp.json()["token"]


@pytest.fixture
def auth_headers(auth_token):
    """Authorization headers with valid JWT."""
    return {"Authorization": f"Bearer {auth_token}"}


# ─── Health Endpoint ──────────────────────────────────────────────────────

class TestHealthEndpoint:
    """Tests for GET /api/health"""

    def test_health_returns_200(self):
        """Health endpoint should always return 200 (public)."""
        resp = client.get("/api/health")
        assert resp.status_code == 200

    def test_health_has_required_fields(self):
        """Health response must contain all expected fields."""
        resp = client.get("/api/health")
        data = resp.json()
        assert "status" in data
        assert "uptime" in data
        assert "uptime_seconds" in data
        assert "database" in data
        assert "version" in data
        assert "timestamp" in data

    def test_health_status_is_string(self):
        """Health status should be a string ('healthy' or 'degraded')."""
        resp = client.get("/api/health")
        assert isinstance(resp.json()["status"], str)

    def test_health_uptime_increases(self):
        """Uptime should increase over time."""
        t1 = client.get("/api/health").json()["uptime_seconds"]
        time.sleep(0.1)
        t2 = client.get("/api/health").json()["uptime_seconds"]
        assert t2 >= t1


# ─── Auth Endpoints ───────────────────────────────────────────────────────

class TestAuthEndpoint:
    """Tests for POST /api/auth/login"""

    def test_login_with_valid_key(self):
        """Valid API key should return JWT token."""
        resp = client.post("/api/auth/login", json={"api_key": API_KEY})
        assert resp.status_code == 200
        data = resp.json()
        assert "token" in data
        assert "expires_in" in data
        assert data["expires_in"] > 0
        # Token should be a JWT (3 parts separated by dots)
        assert data["token"].count(".") == 2

    def test_login_with_invalid_key(self):
        """Invalid API key should return 401."""
        resp = client.post("/api/auth/login", json={"api_key": "wrong-key"})
        assert resp.status_code == 401

    def test_login_with_empty_key(self):
        """Empty API key should return 401."""
        resp = client.post("/api/auth/login", json={"api_key": ""})
        assert resp.status_code == 401

    def test_login_with_missing_key(self):
        """Missing API key field should return 422."""
        resp = client.post("/api/auth/login", json={})
        assert resp.status_code == 422


# ─── Dashboard Summary Endpoint ───────────────────────────────────────────

class TestDashboardSummary:
    """Tests for GET /api/dashboard/summary"""

    def test_summary_requires_auth(self):
        """Without auth header, should return 401."""
        resp = client.get("/api/dashboard/summary")
        assert resp.status_code == 401

    def test_summary_returns_expected_structure(self, auth_headers):
        """Summary should have all expected sections."""
        resp = client.get("/api/dashboard/summary", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "leads" in data
        assert "outreach" in data
        assert "revenue" in data
        assert "clients" in data
        assert "system" in data

    def test_summary_leads_fields(self, auth_headers):
        """Leads section must have all expected metrics."""
        leads = client.get("/api/dashboard/summary", headers=auth_headers).json()["leads"]
        for field in ("total", "discovered", "contacted", "qualified", "disqualified", "conversion_rate"):
            assert field in leads, f"Missing field: {field}"
        assert isinstance(leads["total"], int)
        assert isinstance(leads["conversion_rate"], float)

    def test_summary_outreach_fields(self, auth_headers):
        """Outreach section must have all expected metrics."""
        outreach = client.get("/api/dashboard/summary", headers=auth_headers).json()["outreach"]
        for field in ("total", "sent", "failed", "reply_rate"):
            assert field in outreach, f"Missing field: {field}"
        assert isinstance(outreach["total"], int)

    def test_summary_revenue_fields(self, auth_headers):
        """Revenue section must have all expected fields."""
        revenue = client.get("/api/dashboard/summary", headers=auth_headers).json()["revenue"]
        for field in ("total_revenue", "client_balances", "lead_price", "stripe"):
            assert field in revenue, f"Missing field: {field}"
        assert revenue["lead_price"] == LEAD_PRICE_CENTS / 100

    def test_summary_system_fields(self, auth_headers):
        """System section must have uptime and last_update."""
        system = client.get("/api/dashboard/summary", headers=auth_headers).json()["system"]
        assert "uptime" in system
        assert "last_update" in system


# ─── Leads Endpoint ───────────────────────────────────────────────────────

class TestLeadsEndpoint:
    """Tests for GET /api/leads"""

    def test_leads_requires_auth(self):
        """Without auth header, should return 401."""
        resp = client.get("/api/leads")
        assert resp.status_code == 401

    def test_leads_returns_list(self, auth_headers):
        """Should return a list of leads."""
        resp = client.get("/api/leads", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "leads" in data
        assert isinstance(data["leads"], list)
        assert "total" in data

    def test_leads_with_limit(self, auth_headers):
        """Limit parameter should be respected."""
        resp = client.get("/api/leads?limit=5", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["limit"] == 5


# ─── Clients Endpoint ─────────────────────────────────────────────────────

class TestClientsEndpoint:
    """Tests for GET /api/clients"""

    def test_clients_requires_auth(self):
        """Without auth header, should return 401."""
        resp = client.get("/api/clients")
        assert resp.status_code == 401

    def test_clients_returns_list(self, auth_headers):
        """Should return a list of clients."""
        resp = client.get("/api/clients", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "clients" in data
        assert isinstance(data["clients"], list)


# ─── Transactions Endpoint ────────────────────────────────────────────────

class TestTransactionsEndpoint:
    """Tests for GET /api/transactions"""

    def test_transactions_requires_auth(self):
        """Without auth header, should return 401."""
        resp = client.get("/api/transactions")
        assert resp.status_code == 401

    def test_transactions_returns_list(self, auth_headers):
        """Should return a list of transactions."""
        resp = client.get("/api/transactions", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "transactions" in data
        assert isinstance(data["transactions"], list)


# ─── Settings Endpoint ────────────────────────────────────────────────────

class TestSettingsEndpoint:
    """Tests for GET/POST /api/settings"""

    def test_settings_requires_auth(self):
        """Without auth header, should return 401."""
        resp = client.get("/api/settings")
        assert resp.status_code == 401

    def test_settings_returns_defaults(self, auth_headers):
        """Settings should return default values."""
        resp = client.get("/api/settings", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "pause_outreach" in data
        assert "auto_pause_threshold" in data
        assert "lead_price" in data

    def test_update_pause_outreach(self, auth_headers):
        """Should be able to toggle pause_outreach."""
        # Set to true
        resp = client.post(
            "/api/settings",
            json={"key": "pause_outreach", "value": "true"},
            headers=auth_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["ok"] is True

        # Verify it took effect
        resp = client.get("/api/settings", headers=auth_headers)
        assert resp.json()["pause_outreach"] is True

        # Reset to false
        client.post(
            "/api/settings",
            json={"key": "pause_outreach", "value": "false"},
            headers=auth_headers,
        )

    def test_update_auto_pause_threshold(self, auth_headers):
        """Should be able to update auto_pause_threshold."""
        resp = client.post(
            "/api/settings",
            json={"key": "auto_pause_threshold", "value": "1000"},
            headers=auth_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["ok"] is True

    def test_update_invalid_setting(self, auth_headers):
        """Invalid settings key should return 400."""
        resp = client.post(
            "/api/settings",
            json={"key": "nonexistent", "value": "test"},
            headers=auth_headers,
        )
        assert resp.status_code == 400

    def test_update_setting_no_auth(self):
        """POST settings without auth should return 401."""
        resp = client.post(
            "/api/settings",
            json={"key": "pause_outreach", "value": "true"},
        )
        assert resp.status_code == 401


# ─── Stripe Revenue Endpoint ──────────────────────────────────────────────

class TestStripeRevenueEndpoint:
    """Tests for GET /api/stripe/revenue"""

    def test_stripe_requires_auth(self):
        """Without auth header, should return 401."""
        resp = client.get("/api/stripe/revenue")
        assert resp.status_code == 401

    def test_stripe_returns_data(self, auth_headers):
        """Should return revenue data (graceful fallback if no key)."""
        resp = client.get("/api/stripe/revenue", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "total_revenue" in data
        assert "monthly_revenue" in data
        assert "pending_payouts" in data
        assert "connected" in data


# ─── Static Files ─────────────────────────────────────────────────────────

class TestStaticFiles:
    """Tests for frontend static file serving."""

    def test_index_served(self):
        """Root should serve the SPA HTML."""
        resp = client.get("/")
        assert resp.status_code == 200
        assert "text/html" in resp.headers["content-type"]
        assert "MatchSMB" in resp.text

    def test_static_files(self):
        """Static CSS, JS files should be accessible."""
        for path in ["/static/style.css", "/static/app.js"]:
            resp = client.get(path)
            assert resp.status_code == 200, f"Missing static file: {path}"

    def test_favicon_returns_something(self):
        """Root should return HTML."""
        resp = client.get("/")
        assert len(resp.content) > 100

    def test_unknown_static_returns_404(self):
        """Unknown static file should return 404."""
        resp = client.get("/static/nonexistent.js")
        assert resp.status_code == 404


# ─── Edge Cases ───────────────────────────────────────────────────────────

class TestEdgeCases:
    """Edge case and security tests."""

    def test_invalid_token(self):
        """Invalid JWT should return 401."""
        headers = {"Authorization": "Bearer invalid.jwt.token"}
        resp = client.get("/api/dashboard/summary", headers=headers)
        assert resp.status_code == 401

    def test_expired_token_structure(self):
        """Check that expired structure is handled."""
        headers = {"Authorization": "Bearer eyJhbGciOiJIUzI1NiJ9.eyJleHAiOjB9.invalid"}
        resp = client.get("/api/dashboard/summary", headers=headers)
        assert resp.status_code == 401

    def test_malformed_auth_header(self):
        """Malformed auth header should return 401."""
        headers = {"Authorization": "Basic dGVzdDp0ZXN0"}
        resp = client.get("/api/dashboard/summary", headers=headers)
        assert resp.status_code == 401

    def test_empty_auth_header(self):
        """Empty bearer token should return 401."""
        headers = {"Authorization": "Bearer "}
        resp = client.get("/api/dashboard/summary", headers=headers)
        assert resp.status_code == 401

    def test_api_key_as_bearer(self):
        """Using raw API key as Bearer token should work (fallback auth)."""
        headers = {"Authorization": f"Bearer {API_KEY}"}
        resp = client.get("/api/dashboard/summary", headers=headers)
        assert resp.status_code == 200

    def test_sql_injection_attempt(self, auth_headers):
        """Leads endpoint should handle SQL-like special characters safely."""
        resp = client.get(
            "/api/leads?status=' OR '1'='1",
            headers=auth_headers,
        )
        # Should not crash — returns 200 with empty/valid data
        assert resp.status_code == 200
        assert isinstance(resp.json().get("leads"), list)

    def test_negative_limit(self, auth_headers):
        """Negative limit should not crash the server."""
        resp = client.get("/api/leads?limit=-1", headers=auth_headers)
        assert resp.status_code in (200, 422)

    def test_large_limit(self, auth_headers):
        """Large limit should not crash — server should cap it."""
        resp = client.get("/api/leads?limit=99999", headers=auth_headers)
        assert resp.status_code == 200


if __name__ == "__main__":
    pytest.main([__file__, "-v"])