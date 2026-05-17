from __future__ import annotations

from typing import Any

from services.vector_context_service import VectorContextService
from utils.json_response import from_exception, success_response


def register_vector_tools(mcp) -> None:
    service = VectorContextService()

    @mcp.tool()
    async def get_defects_context_by_id(
        defect_ids: list[str],
        max_chunks_per_id: int = 40,
    ) -> str:
        """
        Retrieve vectorized technical context from Astra DB for one or more defect/ticket IDs.
        Returns chunks grouped by defect ID, sorted by chunk_order.
        """
        try:
            data = await service.get_context_by_ids(
                defect_ids=defect_ids,
                max_chunks_per_id=max_chunks_per_id,
            )
            return success_response(data=data, metadata={"tool": "get_defects_context_by_id"})
        except Exception as exc:
            return from_exception(exc, metadata={"tool": "get_defects_context_by_id"})

    @mcp.tool()
    async def search_defects_context(
        query: str,
        limit: int = 5,
        filters: dict[str, Any] | None = None,
    ) -> str:
        """
        Search technical evidence in Astra DB using vector search.
        Supports optional filters like source_id, estado, modulo, or tipo_ticket.
        """
        try:
            data = await service.search_context(
                query=query,
                limit=limit,
                filters=filters,
            )
            return success_response(data=data, metadata={"tool": "search_defects_context"})
        except Exception as exc:
            return from_exception(exc, metadata={"tool": "search_defects_context"})

# Made with Bob
