"""Application settings loaded from environment variables."""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent
load_dotenv(ROOT_DIR / ".env")


class Settings:
    # Supabase
    SUPABASE_URL: str = os.getenv("SUPABASE_URL", "").rstrip("/")
    SUPABASE_KEY: str = os.getenv("SUPABASE_SERVICE_ROLE_KEY") or os.getenv("SUPABASE_ANON_KEY") or ""
    SUPABASE_TICKETS_TABLE: str = os.getenv("SUPABASE_TICKETS_TABLE", "tickets_historial")

    # Watson Orchestrate
    WXO_SERVICE_INSTANCE_URL: str = os.getenv(
        "WXO_SERVICE_INSTANCE_URL",
        "https://api.au-syd.watson-orchestrate.cloud.ibm.com/instances/15bf7963-7a94-43d7-972f-8fec930f5875",
    ).rstrip("/")
    WXO_API_KEY: str = os.getenv("WXO_API_KEY", "")
    WXO_CONSULTANT_AGENT_ID: str = os.getenv(
        "WXO_CONSULTANT_AGENT_ID",
        os.getenv("WXO_AGENT_ID", "f560d62d-9285-46bd-8c65-3330f5523174"),
    )
    WXO_EXECUTIVE_AGENT_ID: str = os.getenv("WXO_EXECUTIVE_AGENT_ID", "")
    WXO_CHATBOT_AGENT_ID: str = os.getenv("WXO_CHATBOT_AGENT_ID", "")

    # App
    APP_SECRET_KEY: str = os.getenv("APP_SECRET_KEY", "dev-secret-change-me")
    APP_PASSWORD: str = os.getenv("APP_PASSWORD", "123")
    APP_ADMIN_USERS: list[str] = [
        u.strip().lower()
        for u in os.getenv("APP_ADMIN_USERS", "admin,gerencia").split(",")
        if u.strip()
    ]
    APP_USE_LOCAL_FALLBACK: bool = os.getenv("APP_USE_LOCAL_FALLBACK", "true").lower() == "true"

    # Paths
    ROOT_DIR: Path = ROOT_DIR
    LOCAL_EXCEL_PATH: Path = ROOT_DIR / "data" / "Historial_de_Tickets.xlsx"

    @property
    def supabase_configured(self) -> bool:
        return bool(self.SUPABASE_URL and self.SUPABASE_KEY)

    @property
    def watson_configured(self) -> bool:
        return bool(self.WXO_API_KEY and self.WXO_CONSULTANT_AGENT_ID)

    @property
    def executive_agent_id(self) -> str:
        return self.WXO_EXECUTIVE_AGENT_ID or self.WXO_CONSULTANT_AGENT_ID


@lru_cache
def get_settings() -> Settings:
    return Settings()

# Made with Bob
