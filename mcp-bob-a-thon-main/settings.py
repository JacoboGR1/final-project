from __future__ import annotations

from copy import deepcopy
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    MCP_HOST: str = "127.0.0.1"
    MCP_PORT: int = 8001
    MCP_PATH: str = "/mcp"
    MCP_SERVICE_NAME: str = "report-generator-mcp"

    SUPABASE_URL: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""
    SUPABASE_ANON_KEY: str = ""
    SUPABASE_SCHEMA: str = "public"
    SUPABASE_DEFECTS_TABLE: str = "tickets_historial"

    ASTRA_DB_API_ENDPOINT: str = ""
    ASTRA_DB_APPLICATION_TOKEN: str = ""
    ASTRA_DB_KEYSPACE: str = "default_keyspace"
    ASTRA_DB_COLLECTION: str = "tickets_knowledge"
    ASTRA_DB_TEST_COLLECTION: str = ""

    WATSONX_API_KEY: str = ""
    WATSONX_PROJECT_ID: str = ""
    WATSONX_URL: str = ""
    WATSONX_EMBEDDING_MODEL: str = ""

    MCP_ENABLE_DISCOVERY_TOOLS: bool = True
    MCP_ENABLE_DEFECT_TOOLS: bool = True
    MCP_ENABLE_REPORT_TOOLS: bool = True
    MCP_ENABLE_VECTOR_TOOLS: bool = True

    MCP_MAPPINGS_FILE: str = "config/mappings.example.yaml"
    HTTP_TIMEOUT_SECONDS: float = 20.0
    LOG_LEVEL: str = "INFO"

    def resolve_mappings_path(self) -> Path:
        base_dir = Path(__file__).resolve().parent
        candidate = Path(self.MCP_MAPPINGS_FILE)
        if candidate.is_absolute():
            return candidate
        return (base_dir / candidate).resolve()

    @property
    def supabase_key(self) -> str:
        return self.SUPABASE_SERVICE_ROLE_KEY or self.SUPABASE_ANON_KEY

    @property
    def supabase_key_source(self) -> str:
        if self.SUPABASE_SERVICE_ROLE_KEY:
            return "service_role"
        if self.SUPABASE_ANON_KEY:
            return "anon"
        return "missing"


DEFAULT_MAPPINGS: dict[str, Any] = {
    "supabase": {
        "defects_table": "tickets_historial",
        "fields": {
            "row_number": "n",
            "defect_id_source": "hallazgo",
            "title": "hallazgo",
            "responsible": "responsable",
            "ticket_type": "tipo_ticket",
            "status": "estado",
            "module": "modulo",
            "age_days": "antiguedad",
            "author": "autor",
            "category": "categoria",
            "comment": "comentario",
            "front": "frente",
        },
    },
    "astra": {
        "collection": "tickets_knowledge",
        "fields": {
            "source_id": "metadata.hallazgo",
            "content": "content",
            "metadata": "metadata",
            "chunk_order": "metadata.ticket_chunk_index",
            "chunk_order_fallback": "metadata.chunk_index",
            "file_name": "metadata.file_name",
            "page_label": "metadata.page_number",
            "estado": "metadata.estado",
            "responsable": "metadata.responsable",
            "modulo": "metadata.modulo",
            "tipo_ticket": "metadata.tipo_ticket",
            "vector": "$vector",
        },
        "vector_search": {
            "mode": "external_embeddings",
            "embedding_provider": "watsonx",
            "text_sort_key": "$vectorize",
            "vector_sort_key": "$vector",
        },
    },
}


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


@lru_cache(maxsize=1)
def load_mappings() -> dict[str, Any]:
    settings = get_settings()
    mappings_path = settings.resolve_mappings_path()

    base_mappings = deepcopy(DEFAULT_MAPPINGS)
    base_mappings["supabase"]["defects_table"] = settings.SUPABASE_DEFECTS_TABLE
    base_mappings["astra"]["collection"] = settings.ASTRA_DB_COLLECTION

    file_mappings: dict[str, Any] = {}
    if mappings_path.exists():
        file_mappings = yaml.safe_load(mappings_path.read_text(encoding="utf-8")) or {}

    merged = _deep_merge(base_mappings, file_mappings)

    merged.setdefault("supabase", {})
    merged["supabase"].setdefault("defects_table", settings.SUPABASE_DEFECTS_TABLE)
    merged["supabase"].setdefault("fields", {})

    merged.setdefault("astra", {})
    merged["astra"].setdefault("collection", settings.ASTRA_DB_COLLECTION)
    merged["astra"].setdefault("fields", {})
    merged["astra"].setdefault("vector_search", {})

    return merged

# Made with Bob
