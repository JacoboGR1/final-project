from __future__ import annotations

from services.report_service import ReportService
from utils.json_response import from_exception, success_response


def register_report_tools(mcp) -> None:
    service = ReportService()

    @mcp.tool()
    async def get_report_full_data(tipo_ticket: str | None = None) -> str:
        """
        Generate structured aggregate data for management or executive reports.
        Returns comprehensive statistics including executive summary, distributions by status,
        ticket type, module, category, and top responsible persons.
        
        This tool prepares clean structured data for report generators or agents.
        It does not call an LLM - only aggregates data from Supabase.
        """
        try:
            data = await service.get_report_full_data(tipo_ticket=tipo_ticket)
            return success_response(data=data, metadata={"tool": "get_report_full_data"})
        except Exception as exc:
            return from_exception(exc, metadata={"tool": "get_report_full_data"})

# Made with Bob
