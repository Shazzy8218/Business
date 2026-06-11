"""
MatchSMB Settings — Central configuration management.

Loads from environment variables (with .env file support via python-dotenv).
Provides a pydantic-settings based Settings class for type-safe config access.
"""

import os
from pathlib import Path
from typing import Optional, Literal
from functools import lru_cache

try:
    from pydantic_settings import BaseSettings
    from pydantic import Field, field_validator
    HAS_PYDANTIC = True
except ImportError:
    HAS_PYDANTIC = False


class Settings:
    """
    MatchSMB configuration container.

    In production, instantiate via get_settings() which loads from environment.
    Falls back to dict-based config if pydantic is not installed.
    """

    # --- General ---
    ENV: str = "development"
    LOG_LEVEL: str = "INFO"
    SECRET_KEY: str = "change-me"

    # --- Database ---
    TURSO_DATABASE_URL: Optional[str] = None
    TURSO_AUTH_TOKEN: Optional[str] = None
    SQLITE_DATABASE_PATH: str = "data/matchsmb.db"

    # --- LLM APIs ---
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_MODEL: str = "gpt-4o"
    ANTHROPIC_API_KEY: Optional[str] = None
    ANTHROPIC_MODEL: str = "claude-sonnet-4-20250514"

    # --- Stripe ---
    STRIPE_SECRET_KEY: Optional[str] = None
    STRIPE_PUBLISHABLE_KEY: Optional[str] = None
    STRIPE_WEBHOOK_SECRET: Optional[str] = None
    STRIPE_PRICE_PER_LEAD: int = 500  # cents ($5.00)
    STRIPE_CURRENCY: str = "usd"

    # --- Email ---
    SENDGRID_API_KEY: Optional[str] = None
    SENDGRID_FROM_EMAIL: str = "noreply@matchsmb.com"
    SENDGRID_FROM_NAME: str = "MatchSMB"

    # --- Lead Enrichment ---
    CLEARBIT_API_KEY: Optional[str] = None
    APOLLO_API_KEY: Optional[str] = None

    # --- Outreach ---
    OUTREACH_MAX_PER_CLIENT_DAY: int = 50
    OUTREACH_COOLDOWN_HOURS: int = 48
    OUTREACH_TRACK_OPENS: bool = True
    OUTREACH_TRACK_CLICKS: bool = True

    # --- Scanner ---
    SCANNER_SOURCES: str = "mock,apollo,clearbit,custom"
    SCANNER_MAX_LEADS_PER_RUN: int = 500
    SCANNER_INTERVAL_MINUTES: int = 60

    # --- Dashboard ---
    DASHBOARD_HOST: str = "0.0.0.0"
    DASHBOARD_PORT: int = 5000
    DASHBOARD_USERNAME: str = "admin"
    DASHBOARD_PASSWORD: str = "change-me"

    # --- Computed ---
    @property
    def is_production(self) -> bool:
        return self.ENV.lower() == "production"

    @property
    def is_development(self) -> bool:
        return self.ENV.lower() == "development"

    @property
    def scanner_sources_list(self) -> list[str]:
        return [s.strip() for s in self.SCANNER_SOURCES.split(",") if s.strip()]

    @property
    def database_url(self) -> str:
        """Returns Turso URL if available, else falls back to SQLite."""
        if self.TURSO_DATABASE_URL and self.TURSO_AUTH_TOKEN:
            return self.TURSO_DATABASE_URL
        return self.SQLITE_DATABASE_PATH


def load_environment(env_file: Optional[str] = None):
    """
    Load environment variables from a .env file.

    Uses python-dotenv if available. Falls back to manual parsing.
    """
    if env_file is None:
        # Look for .env in project root
        env_file = str(Path(__file__).resolve().parent.parent.parent / ".env")

    env_path = Path(env_file)
    if not env_path.exists():
        return

    try:
        from dotenv import load_dotenv
        load_dotenv(env_path)
        return
    except ImportError:
        pass

    # Manual parsing fallback
    with open(env_path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key = key.strip()
            value = value.strip().strip("\"'")
            os.environ.setdefault(key, value)


def _build_settings_from_env() -> Settings:
    """Create Settings instance from environment variables."""
    s = Settings()

    s.ENV = os.getenv("MATCHSMB_ENV", s.ENV)
    s.LOG_LEVEL = os.getenv("MATCHSMB_LOG_LEVEL", s.LOG_LEVEL)
    s.SECRET_KEY = os.getenv("MATCHSMB_SECRET_KEY", s.SECRET_KEY)

    s.TURSO_DATABASE_URL = os.getenv("TURSO_DATABASE_URL")
    s.TURSO_AUTH_TOKEN = os.getenv("TURSO_AUTH_TOKEN")
    s.SQLITE_DATABASE_PATH = os.getenv("SQLITE_DATABASE_PATH", s.SQLITE_DATABASE_PATH)

    s.OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    s.OPENAI_MODEL = os.getenv("OPENAI_MODEL", s.OPENAI_MODEL)
    s.ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
    s.ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", s.ANTHROPIC_MODEL)

    s.STRIPE_SECRET_KEY = os.getenv("STRIPE_SECRET_KEY")
    s.STRIPE_PUBLISHABLE_KEY = os.getenv("STRIPE_PUBLISHABLE_KEY")
    s.STRIPE_WEBHOOK_SECRET = os.getenv("STRIPE_WEBHOOK_SECRET")
    price = os.getenv("STRIPE_PRICE_PER_LEAD")
    if price:
        s.STRIPE_PRICE_PER_LEAD = int(price)
    s.STRIPE_CURRENCY = os.getenv("STRIPE_CURRENCY", s.STRIPE_CURRENCY)

    s.SENDGRID_API_KEY = os.getenv("SENDGRID_API_KEY")
    s.SENDGRID_FROM_EMAIL = os.getenv("SENDGRID_FROM_EMAIL", s.SENDGRID_FROM_EMAIL)
    s.SENDGRID_FROM_NAME = os.getenv("SENDGRID_FROM_NAME", s.SENDGRID_FROM_NAME)

    s.CLEARBIT_API_KEY = os.getenv("CLEARBIT_API_KEY")
    s.APOLLO_API_KEY = os.getenv("APOLLO_API_KEY")

    max_per_day = os.getenv("OUTREACH_MAX_PER_CLIENT_DAY")
    if max_per_day:
        s.OUTREACH_MAX_PER_CLIENT_DAY = int(max_per_day)
    cooldown = os.getenv("OUTREACH_COOLDOWN_HOURS")
    if cooldown:
        s.OUTREACH_COOLDOWN_HOURS = int(cooldown)
    s.OUTREACH_TRACK_OPENS = os.getenv("OUTREACH_TRACK_OPENS", str(s.OUTREACH_TRACK_OPENS)).lower() == "true"
    s.OUTREACH_TRACK_CLICKS = os.getenv("OUTREACH_TRACK_CLICKS", str(s.OUTREACH_TRACK_CLICKS)).lower() == "true"

    s.SCANNER_SOURCES = os.getenv("SCANNER_SOURCES", s.SCANNER_SOURCES)
    max_leads = os.getenv("SCANNER_MAX_LEADS_PER_RUN")
    if max_leads:
        s.SCANNER_MAX_LEADS_PER_RUN = int(max_leads)
    interval = os.getenv("SCANNER_INTERVAL_MINUTES")
    if interval:
        s.SCANNER_INTERVAL_MINUTES = int(interval)

    s.DASHBOARD_HOST = os.getenv("DASHBOARD_HOST", s.DASHBOARD_HOST)
    port = os.getenv("DASHBOARD_PORT")
    if port:
        s.DASHBOARD_PORT = int(port)
    s.DASHBOARD_USERNAME = os.getenv("DASHBOARD_USERNAME", s.DASHBOARD_USERNAME)
    s.DASHBOARD_PASSWORD = os.getenv("DASHBOARD_PASSWORD", s.DASHBOARD_PASSWORD)

    return s


@lru_cache()
def get_settings() -> Settings:
    """
    Load and cache the application settings.

    First loads .env file, then reads environment variables.
    Returns a cached Settings instance (reload on restart).
    """
    load_environment()
    return _build_settings_from_env()