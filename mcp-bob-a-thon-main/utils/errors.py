from __future__ import annotations

from typing import Any


class MCPServerError(Exception):
    def __init__(
        self,
        code: str,
        message: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details or {}

    def to_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "message": self.message,
            "details": self.details,
        }


class ConfigurationError(MCPServerError):
    pass


class BackendError(MCPServerError):
    pass


class NotFoundError(MCPServerError):
    pass

# Made with Bob
