from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class NormalizedDefect(BaseModel):
    defect_id: str | None = None
    title: str | None = None
    responsible: str | None = None
    ticket_type: str | None = None
    status: str | None = None
    module: str | None = None
    age_days: int | float | str | None = None
    author: str | None = None
    category: str | None = None
    comment: str | None = None
    front: str | None = None
    row_number: int | str | None = None
    raw: dict[str, Any] = Field(default_factory=dict)


class DefectIdBundle(BaseModel):
    ids_only: list[str] = Field(default_factory=list)
    items_for_loop: list[dict[str, Any]] = Field(default_factory=list)


class FullDefectInfo(BaseModel):
    defect: NormalizedDefect | None = None
    context_chunks: list[dict[str, Any]] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)

# Made with Bob
