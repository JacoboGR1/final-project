"""Data access to Supabase (PostgREST). Falls back to the local Excel
shipped under ./data when Supabase is not configured.

This keeps the hackathon demo robust: even with no network, you can run
the app against the bundled Excel.
"""
from __future__ import annotations

import logging
from collections import Counter
from typing import Any

import httpx
import pandas as pd

from settings import Settings, get_settings

logger = logging.getLogger(__name__)


class SupabaseService:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self._local_cache: list[dict[str, Any]] | None = None

    # -------- helpers --------

    def _headers(self) -> dict[str, str]:
        return {
            "apikey": self.settings.SUPABASE_KEY,
            "Authorization": f"Bearer {self.settings.SUPABASE_KEY}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

    def _rest_url(self) -> str:
        return f"{self.settings.SUPABASE_URL}/rest/v1/{self.settings.SUPABASE_TICKETS_TABLE}"

    async def _fetch(self, params: dict[str, str]) -> list[dict[str, Any]]:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                self._rest_url(), params=params, headers=self._headers()
            )
        if response.status_code >= 400:
            raise RuntimeError(
                f"Supabase error {response.status_code}: {response.text[:300]}"
            )
        return response.json()

    # -------- local fallback --------

    def _load_local(self) -> list[dict[str, Any]]:
        if self._local_cache is not None:
            return self._local_cache
        if not self.settings.LOCAL_EXCEL_PATH.exists():
            self._local_cache = []
            return self._local_cache

        df = pd.read_excel(self.settings.LOCAL_EXCEL_PATH)
        rename = {
            "N°": "n",
            "Tipo Ticket": "tipo_ticket",
            "Hallazgo": "hallazgo",
            "Modulo": "modulo",
            "Responsable": "responsable",
            "Autor": "autor",
            "Antiguedad": "antiguedad",
            "Categoria": "categoria",
            "Estado": "estado",
            "Fecha de creación": "fecha_creacion",
            "Fecha de modificación": "fecha_modificacion",
            "Propuesta de solución": "propuesta_solucion",
            "Comentario": "comentario",
        }
        df = df.rename(columns=rename)
        # normalize dates to iso strings, None for NaN
        for col in ("fecha_creacion", "fecha_modificacion"):
            if col in df.columns:
                df[col] = pd.to_datetime(df[col], errors="coerce").dt.date.astype("object")
                df[col] = df[col].where(df[col].notna(), None).map(
                    lambda v: v.isoformat() if v else None
                )
        records = df.where(df.notna(), None).to_dict(orient="records")
        self._local_cache = records
        return records

    # -------- public api --------

    async def list_tickets(self) -> list[dict[str, Any]]:
        if not self.settings.supabase_configured:
            return self._load_local()
        try:
            return await self._fetch({"select": "*", "order": "hallazgo.asc"})
        except (httpx.HTTPError, RuntimeError) as exc:
            if self.settings.APP_USE_LOCAL_FALLBACK:
                logger.warning("Supabase unavailable; using local ticket fallback: %s", exc)
                return self._load_local()
            raise

    async def list_tickets_by_responsable(self, responsable: str) -> list[dict[str, Any]]:
        if not self.settings.supabase_configured:
            return [
                t
                for t in self._load_local()
                if (t.get("responsable") or "").strip().lower() == responsable.strip().lower()
            ]
        try:
            return await self._fetch(
                {
                    "select": "*",
                    "responsable": f"eq.{responsable}",
                    "order": "hallazgo.asc",
                }
            )
        except (httpx.HTTPError, RuntimeError) as exc:
            if self.settings.APP_USE_LOCAL_FALLBACK:
                logger.warning("Supabase unavailable; using local responsable fallback: %s", exc)
                responsable_norm = responsable.strip().lower()
                return [
                    t
                    for t in self._load_local()
                    if (t.get("responsable") or "").strip().lower() == responsable_norm
                ]
            raise

    async def get_tickets_by_ids(self, ids: list[str]) -> list[dict[str, Any]]:
        if not ids:
            return []
        if not self.settings.supabase_configured:
            id_set = {i.strip() for i in ids}
            return [t for t in self._load_local() if t.get("hallazgo") in id_set]
        in_clause = "(" + ",".join(ids) + ")"
        try:
            return await self._fetch({"select": "*", "hallazgo": f"in.{in_clause}"})
        except (httpx.HTTPError, RuntimeError) as exc:
            if self.settings.APP_USE_LOCAL_FALLBACK:
                logger.warning("Supabase unavailable; using local id fallback: %s", exc)
                id_set = {i.strip() for i in ids}
                return [t for t in self._load_local() if t.get("hallazgo") in id_set]
            raise

    async def list_responsables(self) -> list[str]:
        tickets = await self.list_tickets()
        names = sorted({(t.get("responsable") or "").strip() for t in tickets if t.get("responsable")})
        return names

    async def find_user(self, name: str) -> str | None:
        """Return the canonical name (case-insensitive match) or None."""
        name_norm = name.strip().lower()
        if not name_norm:
            return None
        for n in await self.list_responsables():
            if n.strip().lower() == name_norm:
                return n
        return None

    # -------- aggregations for the executive dashboard --------

    @staticmethod
    def compute_stats(tickets: list[dict[str, Any]]) -> dict[str, Any]:
        total = len(tickets)
        by_status = Counter((t.get("estado") or "Sin estado") for t in tickets)
        by_type = Counter((t.get("tipo_ticket") or "Sin tipo") for t in tickets)
        by_category = Counter((t.get("categoria") or "Sin categoría") for t in tickets)
        by_module = Counter((t.get("modulo") or "Sin módulo") for t in tickets)
        by_responsable = Counter((t.get("responsable") or "Sin responsable") for t in tickets)

        return {
            "total": total,
            "by_status": dict(by_status),
            "by_type": dict(by_type),
            "by_category": dict(by_category.most_common()),
            "by_module": dict(by_module.most_common()),
            "by_responsable": dict(by_responsable.most_common()),
            "open_count": by_status.get("Abierto", 0),
            "resolved_count": by_status.get("Resuelto", 0),
        }

# Made with Bob
