from __future__ import annotations

from pydantic import BaseModel, Field


class ReportAggregate(BaseModel):
    total_defects: int = 0
    by_status: dict[str, int] = Field(default_factory=dict)
    by_ticket_type: dict[str, int] = Field(default_factory=dict)
    by_module: dict[str, int] = Field(default_factory=dict)
    top_responsible: list[dict[str, int | str]] = Field(default_factory=list)
    oldest_defects: list[dict[str, object]] = Field(default_factory=list)

# Made with Bob
