from __future__ import annotations

from typing import Any
from urllib.parse import quote

import httpx

from settings import get_settings
from utils.errors import BackendError, ConfigurationError, NotFoundError


class SupabaseClient:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.base_url = f"{self.settings.SUPABASE_URL.rstrip('/')}/rest/v1"
        self.timeout = self.settings.HTTP_TIMEOUT_SECONDS

    @property
    def headers(self) -> dict[str, str]:
        return self._build_headers()

    def _build_headers(self, accept: str = "application/json") -> dict[str, str]:
        api_key = self.settings.supabase_key
        if not self.settings.SUPABASE_URL or not api_key:
            raise ConfigurationError(
                code="SUPABASE_CONFIG_MISSING",
                message="Supabase URL or API key is missing.",
                details={"key_source": self.settings.supabase_key_source},
            )
        headers = {
            "apikey": api_key,
            "Authorization": f"Bearer {api_key}",
            "Accept": accept,
            "Content-Type": "application/json",
        }
        if self.settings.SUPABASE_SCHEMA:
            headers["Accept-Profile"] = self.settings.SUPABASE_SCHEMA
            headers["Content-Profile"] = self.settings.SUPABASE_SCHEMA
        return headers

    async def health(self) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.get(
                f"{self.base_url}/",
                headers=self._build_headers(accept="application/openapi+json"),
            )
        if response.status_code >= 400:
            raise BackendError(
                code="SUPABASE_HEALTH_FAILED",
                message="Supabase REST endpoint is not reachable.",
                details={"status_code": response.status_code, "body": response.text[:500]},
            )
        return {
            "status": "ok",
            "detail": "REST endpoint reachable",
            "key_source": self.settings.supabase_key_source,
        }

    async def list_tables_hint(self) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.get(
                f"{self.base_url}/{quote(self.settings.SUPABASE_DEFECTS_TABLE)}",
                headers={**self.headers, "Prefer": "count=exact"},
                params={"select": "*", "limit": 1},
            )
        if response.status_code == 404:
            raise NotFoundError(
                code="SUPABASE_TABLE_NOT_FOUND",
                message="Configured Supabase table was not found.",
                details={"table": self.settings.SUPABASE_DEFECTS_TABLE},
            )
        if response.status_code >= 400:
            raise BackendError(
                code="SUPABASE_TABLE_DISCOVERY_FAILED",
                message="Unable to query Supabase table hint.",
                details={"status_code": response.status_code, "body": response.text[:500]},
            )
        return {
            "configured_table": self.settings.SUPABASE_DEFECTS_TABLE,
            "content_range": response.headers.get("content-range", ""),
            "sample_count": len(response.json()),
        }

    async def select(
        self,
        table: str,
        select: str = "*",
        filters: dict[str, dict[str, Any]] | None = None,
        limit: int | None = None,
        order: str | None = None,
    ) -> list[dict[str, Any]]:
        params: dict[str, Any] = {"select": select}
        if filters:
            for field, config in filters.items():
                params[field] = f"{config['op']}.{config['value']}"
        if limit is not None:
            params["limit"] = limit
        if order:
            params["order"] = order

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.get(
                f"{self.base_url}/{quote(table)}",
                headers={**self.headers, "Prefer": "count=exact"},
                params=params,
            )

        if response.status_code == 404:
            raise NotFoundError(
                code="SUPABASE_TABLE_NOT_FOUND",
                message="Supabase table was not found.",
                details={"table": table},
            )
        if response.status_code >= 400:
            raise BackendError(
                code="SUPABASE_SELECT_FAILED",
                message="Supabase select failed.",
                details={
                    "table": table,
                    "status_code": response.status_code,
                    "body": response.text[:500],
                },
            )
        return response.json()

    async def select_with_metadata(
        self,
        table: str,
        select: str = "*",
        filters: dict[str, dict[str, Any]] | None = None,
        limit: int | None = None,
        order: str | None = None,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {"select": select}
        if filters:
            for field, config in filters.items():
                params[field] = f"{config['op']}.{config['value']}"
        if limit is not None:
            params["limit"] = limit
        if order:
            params["order"] = order

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.get(
                f"{self.base_url}/{quote(table)}",
                headers={**self.headers, "Prefer": "count=exact"},
                params=params,
            )

        if response.status_code == 404:
            raise NotFoundError(
                code="SUPABASE_TABLE_NOT_FOUND",
                message="Supabase table was not found.",
                details={"table": table},
            )
        if response.status_code >= 400:
            raise BackendError(
                code="SUPABASE_SELECT_FAILED",
                message="Supabase select failed.",
                details={
                    "table": table,
                    "status_code": response.status_code,
                    "body": response.text[:500],
                },
            )

        content_range = response.headers.get("content-range", "")
        row_count: int | None = None
        if "/" in content_range:
            total = content_range.rsplit("/", 1)[-1]
            if total.isdigit():
                row_count = int(total)
        return {
            "rows": response.json(),
            "content_range": content_range,
            "row_count": row_count,
        }

    async def insert(self, table: str, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.base_url}/{quote(table)}",
                headers={**self.headers, "Prefer": "return=representation"},
                json=rows,
            )
        if response.status_code == 404:
            raise NotFoundError(
                code="SUPABASE_TABLE_NOT_FOUND",
                message="Supabase table was not found.",
                details={"table": table},
            )
        if response.status_code >= 400:
            raise BackendError(
                code="SUPABASE_INSERT_FAILED",
                message="Supabase insert failed.",
                details={"table": table, "status_code": response.status_code, "body": response.text[:500]},
            )
        return response.json()

    async def update(
        self,
        table: str,
        filters: dict[str, dict[str, Any]],
        values: dict[str, Any],
    ) -> list[dict[str, Any]]:
        params = {field: f"{config['op']}.{config['value']}" for field, config in filters.items()}
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.patch(
                f"{self.base_url}/{quote(table)}",
                headers={**self.headers, "Prefer": "return=representation"},
                params=params,
                json=values,
            )
        if response.status_code == 404:
            raise NotFoundError(
                code="SUPABASE_TABLE_NOT_FOUND",
                message="Supabase table was not found.",
                details={"table": table},
            )
        if response.status_code >= 400:
            raise BackendError(
                code="SUPABASE_UPDATE_FAILED",
                message="Supabase update failed.",
                details={"table": table, "status_code": response.status_code, "body": response.text[:500]},
            )
        return response.json()

    async def delete(
        self,
        table: str,
        filters: dict[str, dict[str, Any]],
    ) -> list[dict[str, Any]]:
        params = {field: f"{config['op']}.{config['value']}" for field, config in filters.items()}
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.delete(
                f"{self.base_url}/{quote(table)}",
                headers={**self.headers, "Prefer": "return=representation"},
                params=params,
            )
        if response.status_code == 404:
            raise NotFoundError(
                code="SUPABASE_TABLE_NOT_FOUND",
                message="Supabase table was not found.",
                details={"table": table},
            )
        if response.status_code >= 400:
            raise BackendError(
                code="SUPABASE_DELETE_FAILED",
                message="Supabase delete failed.",
                details={"table": table, "status_code": response.status_code, "body": response.text[:500]},
            )
        return response.json()

# Made with Bob
