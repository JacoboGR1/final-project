from __future__ import annotations

from services.defects_service import DefectsService
from utils.json_response import from_exception, success_response


def register_defect_tools(mcp) -> None:
    service = DefectsService()

    @mcp.tool()
    async def get_defects_by_person(
        person_name: str,
        tipo_ticket: str | None = None,
        limit: int = 100,
    ) -> str:
        """
        Retrieve all structured defects/tickets assigned to a responsible person.
        Returns defects with both raw and normalized data.
        """
        try:
            data = await service.get_defects_by_person(
                person_name=person_name,
                tipo_ticket=tipo_ticket,
                limit=limit,
            )
            return success_response(data=data, metadata={"tool": "get_defects_by_person"})
        except Exception as exc:
            return from_exception(exc, metadata={"tool": "get_defects_by_person"})

    @mcp.tool()
    async def get_defect_ids_by_person(
        person_name: str,
        tipo_ticket: str | None = None,
        limit: int = 100,
    ) -> str:
        """
        Return a lightweight list of defect IDs for a responsible person.
        Useful for loops, batch analysis, and calling vector context tools one defect at a time.
        """
        try:
            data = await service.get_defect_ids_by_person(
                person_name=person_name,
                tipo_ticket=tipo_ticket,
                limit=limit,
            )
            return success_response(
                data=data,
                metadata={"tool": "get_defect_ids_by_person"},
            )
        except Exception as exc:
            return from_exception(exc, metadata={"tool": "get_defect_ids_by_person"})

    @mcp.tool()
    async def get_full_defect_info(defect_id: str, max_chunks: int = 40) -> str:
        """
        Return complete information for a single defect/ticket by combining structured data
        from Supabase and technical context from Astra DB.
        """
        try:
            data = await service.get_full_defect_info(
                defect_id=defect_id,
                max_chunks=max_chunks,
            )
            return success_response(
                data=data,
                metadata={"tool": "get_full_defect_info"},
            )
        except Exception as exc:
            return from_exception(exc, metadata={"tool": "get_full_defect_info"})

# Made with Bob
