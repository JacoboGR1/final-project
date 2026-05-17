from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class VectorChunk(BaseModel):
    defect_id: str | None = None
    content: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    raw: dict[str, Any] = Field(default_factory=dict)


class VectorContextGroup(BaseModel):
    defect_id: str
    chunks: list[VectorChunk] = Field(default_factory=list)

# Made with Bob