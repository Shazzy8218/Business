"""Tests for configuration management."""

import os
import sys
import pytest
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from configs import Settings, get_settings, load_environment


class TestSettings:
    """Test the Settings class."""

    def test_defaults(self):
        """Test that defaults are sensible."""
        s = Settings()
        assert s.ENV == "development"
        assert s.LOG_LEVEL == "INFO"
        assert s.STRIPE_PRICE_PER_LEAD == 500
        assert s.DASHBOARD_PORT == 5000
        assert not s.is_production

    def test_env_override(self, monkeypatch):
        """Test environment variable overrides."""
        monkeypatch.setenv("MATCHSMB_ENV", "production")
        monkeypatch.setenv("MATCHSMB_LOG_LEVEL", "DEBUG")
        monkeypatch.setenv("STRIPE_PRICE_PER_LEAD", "1000")

        load_environment()
        # Clear cache
        get_settings.cache_clear()
        s = get_settings()

        assert s.ENV == "production"
        assert s.LOG_LEVEL == "DEBUG"
        assert s.STRIPE_PRICE_PER_LEAD == 1000
        assert s.is_production

    def test_scanner_sources_list(self):
        """Test parsed list from comma-separated string."""
        s = Settings()
        s.SCANNER_SOURCES = "apollo, clearbit , custom"
        assert s.scanner_sources_list == ["apollo", "clearbit", "custom"]

    def test_database_url_fallback(self, monkeypatch):
        """Test Turso URL preferred over SQLite."""
        s = Settings()
        assert s.database_url == s.SQLITE_DATABASE_PATH

        s.TURSO_DATABASE_URL = "https://db.turso.io"
        s.TURSO_AUTH_TOKEN = "token123"
        assert s.database_url == "https://db.turso.io"