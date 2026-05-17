from __future__ import annotations

import json
from typing import Any

from schemas.common import ErrorInfo, StandardResponse
from utils.errors import MCPServerError


def success_response(
    data: Any,
    metadata: dict[str, Any] | None = None,
) -> str:
    payload = StandardResponse(
        success=True,
        data=data,
        metadata=metadata or {},
        error=None,
    )
    return payload.model_dump_json()


def error_response(
    code: str,
    message: str,
    details: dict[str, Any] | None = None,
    metadata: dict[str, Any] | None = None,
) -> str:
    payload = StandardResponse(
        success=False,
        data=None,
        metadata=metadata or {},
        error=ErrorInfo(code=code, message=message, details=details or {}),
    )
    return payload.model_dump_json()


def from_exception(
    exc: Exception,
    metadata: dict[str, Any] | None = None,
) -> str:
    if isinstance(exc, MCPServerError):
        return error_response(
            code=exc.code,
            message=exc.message,
            details=exc.details,
            metadata=metadata,
        )
    return error_response(
        code="INTERNAL_ERROR",
        message=str(exc),
        details={},
        metadata=metadata,
    )


def parse_json_string(value: str) -> dict[str, Any]:
    return json.loads(value)

# Made with Bob
