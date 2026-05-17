from __future__ import annotations

from typing import Any

from clients.astra_client import AstraClient
from clients.supabase_client import SupabaseClient
from settings import get_settings
from utils.errors import MCPServerError


class HealthService:
    def __init__(
        self,
        supabase_client: SupabaseClient | None = None,
        astra_client: AstraClient | None = None,
    ) -> None:
        self.settings = get_settings()
        self.supabase_client = supabase_client or SupabaseClient()
        self.astra_client = astra_client or AstraClient()

    async def get_health(self) -> dict[str, Any]:
        dependencies: dict[str, dict[str, Any]] = {}
        overall_status = "ok"

        for name, checker in {
            "supabase": self.supabase_client.health,
            "astra": self.astra_client.health,
        }.items():
            try:
                result = await checker()
                dependencies[name] = {
                    "status": "ok",
                    "detail": result.get("detail", "OK"),
                    "details": result,
                }
            except MCPServerError as exc:
                overall_status = "degraded"
                dependencies[name] = {
                    "status": "error",
                    "detail": exc.message,
                    "details": exc.details,
                }
            except Exception as exc:
                overall_status = "degraded"
                dependencies[name] = {
                    "status": "error",
                    "detail": str(exc),
                    "details": {},
                }

        return {
            "status": overall_status,
            "service": self.settings.MCP_SERVICE_NAME,
            "dependencies": dependencies,
        }

# Made with Bob
