from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ErrorInfo(BaseModel):
    code: str
    message: str
    details: dict[str, Any] = Field(default_factory=dict)


class StandardResponse(BaseModel):
    success: bool
    data: Any = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    error: ErrorInfo | None = None


class DependencyStatus(BaseModel):
    status: str
    detail: str
    details: dict[str, Any] = Field(default_factory=dict)


class HealthDependencies(BaseModel):
    supabase: DependencyStatus
    astra: DependencyStatus


class HealthResponse(BaseModel):
    status: str
    service: str
    dependencies: HealthDependencies

# Made with Bob
