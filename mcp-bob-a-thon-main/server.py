from __future__ import annotations

from fastmcp import FastMCP
from starlette.requests import Request
from starlette.responses import JSONResponse

from settings import get_settings
from services.health_service import HealthService
from tools.defects_tools import register_defect_tools
from tools.discovery_tools import register_discovery_tools
from tools.report_tools import register_report_tools
from tools.vector_tools import register_vector_tools
from utils.logging import configure_logging, get_logger

settings = get_settings()
configure_logging(settings.LOG_LEVEL)
logger = get_logger(__name__)

mcp = FastMCP(settings.MCP_SERVICE_NAME)
health_service = HealthService()


@mcp.custom_route("/health", methods=["GET"])
async def health_check(request: Request) -> JSONResponse:
    return JSONResponse(await health_service.get_health())


if settings.MCP_ENABLE_DISCOVERY_TOOLS:
    register_discovery_tools(mcp)

if settings.MCP_ENABLE_DEFECT_TOOLS:
    register_defect_tools(mcp)

if settings.MCP_ENABLE_REPORT_TOOLS:
    register_report_tools(mcp)

if settings.MCP_ENABLE_VECTOR_TOOLS:
    register_vector_tools(mcp)


if __name__ == "__main__":
    logger.info(
        "Starting MCP server on %s:%s%s",
        settings.MCP_HOST,
        settings.MCP_PORT,
        settings.MCP_PATH,
    )
    mcp.run(
        transport="http",
        show_banner=False,
        host=settings.MCP_HOST,
        port=settings.MCP_PORT,
        path=settings.MCP_PATH,
    )

# Made with Bob
