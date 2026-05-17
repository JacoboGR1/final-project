"""Async client for IBM Watson Orchestrate runs.

Wraps the same pattern used in test_orquestador.py but:
- async (httpx.AsyncClient) so it plays well with FastAPI
- caches the IAM token until it expires
- extracts the final assistant message robustly (deduplicating chunks
  that the streaming run sometimes returns concatenated)
"""
from __future__ import annotations

import asyncio
import json
import re
import time
from dataclasses import dataclass
from typing import Any

import httpx

from settings import Settings, get_settings


@dataclass
class WatsonRunResult:
    run_id: str
    status: str
    raw: dict[str, Any]
    text: str  # cleaned final report text (markdown)


class WatsonOrchestrateClient:
    """Thin async client over the Watson Orchestrate runs API."""

    IAM_URL = "https://iam.cloud.ibm.com/identity/token"

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self._token: str | None = None
        self._token_expires_at: float = 0.0
        self._token_lock = asyncio.Lock()

    # ---------- auth ----------

    async def _get_token(self) -> str:
        # Refresh ~60s before real expiration
        if self._token and time.time() < self._token_expires_at - 60:
            return self._token

        async with self._token_lock:
            if self._token and time.time() < self._token_expires_at - 60:
                return self._token

            if not self.settings.WXO_API_KEY:
                raise RuntimeError("WXO_API_KEY is not configured.")

            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    self.IAM_URL,
                    headers={
                        "Content-Type": "application/x-www-form-urlencoded",
                        "Accept": "application/json",
                    },
                    data={
                        "grant_type": "urn:ibm:params:oauth:grant-type:apikey",
                        "apikey": self.settings.WXO_API_KEY,
                    },
                )

            if response.status_code >= 400:
                raise RuntimeError(
                    f"IBM IAM token error {response.status_code}: {response.text}"
                )

            payload = response.json()
            self._token = payload["access_token"]
            self._token_expires_at = time.time() + int(payload.get("expires_in", 3600))
            return self._token

    # ---------- runs ----------

    async def start_run(
        self,
        agent_id: str,
        prompt: str,
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        token = await self._get_token()
        url = f"{self.settings.WXO_SERVICE_INSTANCE_URL}/v1/orchestrate/runs"

        payload = {
            "message": {"role": "user", "content": prompt},
            "agent_id": agent_id,
            "context": context or {},
            "additional_parameters": {},
        }

        async with httpx.AsyncClient(timeout=300.0) as client:
            response = await client.post(
                url,
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                },
                json=payload,
            )

        if response.status_code >= 400:
            raise RuntimeError(
                f"Watson start_run error {response.status_code}: {response.text}"
            )
        return response.json()

    async def get_run(self, run_id: str) -> dict[str, Any]:
        token = await self._get_token()
        url = f"{self.settings.WXO_SERVICE_INSTANCE_URL}/v1/orchestrate/runs/{run_id}"

        async with httpx.AsyncClient(timeout=300.0) as client:
            response = await client.get(
                url,
                headers={
                    "Authorization": f"Bearer {token}",
                    "Accept": "application/json",
                },
            )
        if response.status_code >= 400:
            raise RuntimeError(
                f"Watson get_run error {response.status_code}: {response.text}"
            )
        return response.json()

    async def wait_for_completion(
        self,
        run_id: str,
        poll_interval_sec: float = 3.0,
        max_attempts: int = 80,
    ) -> dict[str, Any]:
        for _ in range(max_attempts):
            run = await self.get_run(run_id)
            status = run.get("status")
            if status in ("completed", "failed", "cancelled", "expired"):
                return run
            await asyncio.sleep(poll_interval_sec)
        raise TimeoutError("Watson run did not complete in time.")

    async def run_agent(
        self,
        agent_id: str,
        prompt: str,
        context: dict[str, Any] | None = None,
    ) -> WatsonRunResult:
        """High-level: start run + wait + extract final text."""
        run = await self.start_run(agent_id=agent_id, prompt=prompt, context=context)
        run_id = run.get("run_id") or run.get("id")
        if not run_id:
            raise RuntimeError(f"Watson did not return a run_id. Raw: {run}")

        final_run = await self.wait_for_completion(run_id)
        text = extract_final_text(final_run)
        return WatsonRunResult(
            run_id=run_id,
            status=final_run.get("status", "unknown"),
            raw=final_run,
            text=text,
        )


# =========================================================
# Final text extraction
# =========================================================

_REPORT_HEADER_HINTS = (
    "Reporte Consolidado de Recomendaciones",
    "Reporte Consolidado",
    "Reporte Ejecutivo",
    "# Reporte",
    "## Reporte",
    "Diagnóstico Técnico",
    "Plan de Acción",
)


def _collect_strings(obj: Any) -> list[str]:
    """Walk a JSON tree and collect non-empty string leaves."""
    out: list[str] = []

    def walk(v: Any) -> None:
        if isinstance(v, dict):
            for x in v.values():
                walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)
        elif isinstance(v, str):
            stripped = v.strip()
            if stripped:
                out.append(stripped)

    walk(obj)
    return out


def _dedupe_repeated_blocks(text: str) -> str:
    """Watson Orchestrate sometimes returns the same paragraph concatenated
    several times because the streaming events get merged. We collapse
    consecutive duplicate blocks and trim repeated section headers.
    """
    if not text:
        return text

    # Split by blank lines (markdown paragraphs / sections).
    blocks = re.split(r"\n\s*\n", text)
    seen: set[str] = set()
    deduped: list[str] = []
    for block in blocks:
        key = re.sub(r"\s+", " ", block).strip()
        if not key:
            continue
        if key in seen:
            continue
        seen.add(key)
        deduped.append(block.strip())

    return "\n\n".join(deduped)


def extract_final_text(run: dict[str, Any]) -> str:
    """Return the cleaned final assistant text from a Watson Orchestrate run."""
    candidates: list[str] = []

    # Match the proven script behavior first: walk the completed run and pick
    # the longest string that looks like the final report, not the traces.
    all_strings = _collect_strings(run)
    report_like = [s for s in all_strings if any(h in s for h in _REPORT_HEADER_HINTS)]
    if report_like:
        return _dedupe_repeated_blocks(max(report_like, key=len))

    # Shape A: output.message.content (string)
    output = run.get("output")
    if isinstance(output, dict):
        message = output.get("message")
        if isinstance(message, dict):
            content = message.get("content")
            if isinstance(content, str) and content.strip():
                candidates.append(content.strip())
            elif isinstance(content, list):
                for part in content:
                    if isinstance(part, dict) and isinstance(part.get("text"), str):
                        candidates.append(part["text"].strip())

    # Shape B: messages[-1].content
    messages = run.get("messages")
    if isinstance(messages, list):
        for msg in reversed(messages):
            if isinstance(msg, dict) and msg.get("role") == "assistant":
                content = msg.get("content")
                if isinstance(content, str) and content.strip():
                    candidates.append(content.strip())
                    break
                if isinstance(content, list):
                    parts = [
                        p.get("text", "").strip()
                        for p in content
                        if isinstance(p, dict)
                    ]
                    joined = "\n".join(p for p in parts if p)
                    if joined:
                        candidates.append(joined)
                        break

    if all_strings:
        candidates.append(max(all_strings, key=len))

    # Pick the best candidate: prefer the longest, then dedupe
    if not candidates:
        return json.dumps(run, indent=2, ensure_ascii=False)

    best = max(candidates, key=len)
    return _dedupe_repeated_blocks(best)

# Made with Bob
