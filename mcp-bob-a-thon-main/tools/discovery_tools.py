from __future__ import annotations

from services.schema_discovery_service import SchemaDiscoveryService
from utils.json_response import from_exception, success_response


def register_discovery_tools(mcp) -> None:
    service = SchemaDiscoveryService()

    @mcp.tool()
    async def discover_supabase_table(
        table_name: str | None = None,
        limit: int = 5,
    ) -> str:
        """
        Inspect a Supabase table and return sample rows, visible columns, and row count metadata.
        Uses the configured defects table when table_name is not provided.
        """
        try:
            data = await service.discover_supabase_table(table_name=table_name, limit=limit)
            return success_response(data=data, metadata={"tool": "discover_supabase_table"})
        except Exception as exc:
            return from_exception(exc, metadata={"tool": "discover_supabase_table"})

    @mcp.tool()
    async def discover_astra_collections() -> str:
        """
        List Astra DB collections available in the configured keyspace.
        Useful for validating the vector/document backend configuration.
        """
        try:
            data = await service.discover_astra_collections()
            return success_response(data=data, metadata={"tool": "discover_astra_collections"})
        except Exception as exc:
            return from_exception(exc, metadata={"tool": "discover_astra_collections"})

    @mcp.tool()
    async def discover_astra_collection_sample(
        collection_name: str | None = None,
        limit: int = 3,
    ) -> str:
        """
        Inspect an Astra DB collection and return sample documents, top-level keys,
        metadata keys, and detected ordering fields.
        """
        try:
            data = await service.discover_astra_collection_sample(
                collection_name=collection_name,
                limit=limit,
            )
            return success_response(data=data, metadata={"tool": "discover_astra_collection_sample"})
        except Exception as exc:
            return from_exception(exc, metadata={"tool": "discover_astra_collection_sample"})

# Made with Bob
