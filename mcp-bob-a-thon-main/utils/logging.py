from __future__ import annotations

import logging

SENSITIVE_KEYS = {
    "apikey",
    "authorization",
    "token",
    "supabase_service_role_key",
    "supabase_anon_key",
    "astra_db_application_token",
}


def mask_secret(value: str, visible: int = 4) -> str:
    if not value:
        return ""
    if len(value) <= visible:
        return "*" * len(value)
    return f"{value[:visible]}***"


def sanitize_mapping(data: dict) -> dict:
    sanitized = {}
    for key, value in data.items():
        lowered = str(key).lower()
        if lowered in SENSITIVE_KEYS and isinstance(value, str):
            sanitized[key] = mask_secret(value)
        elif isinstance(value, dict):
            sanitized[key] = sanitize_mapping(value)
        else:
            sanitized[key] = value
    return sanitized


def configure_logging(level: str = "INFO") -> None:
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)

# Made with Bob
