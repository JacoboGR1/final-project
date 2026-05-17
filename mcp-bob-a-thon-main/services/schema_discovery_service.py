from __future__ import annotations

from typing import Any

from clients.astra_client import AstraClient
from clients.supabase_client import SupabaseClient
from settings import load_mappings


def get_nested_value(payload: dict[str, Any], dotted_path: str) -> Any:
    current: Any = payload
    for part in dotted_path.split("."):
        if not isinstance(current, dict):
            return None
        current = current.get(part)
    return current


class SchemaDiscoveryService:
    def __init__(
        self,
        supabase_client: SupabaseClient | None = None,
        astra_client: AstraClient | None = None,
    ) -> None:
        self.supabase_client = supabase_client or SupabaseClient()
        self.astra_client = astra_client or AstraClient()
        self.mappings = load_mappings()

    async def discover_supabase_table(
        self,
        table_name: str | None = None,
        limit: int = 5,
    ) -> dict[str, Any]:
        table = table_name or self.mappings["supabase"]["defects_table"]
        result = await self.supabase_client.select_with_metadata(table=table, limit=limit)
        rows = result["rows"]
        visible_columns = sorted({key for row in rows for key in row.keys()})
        return {
            "table": table,
            "sample_rows": rows,
            "visible_columns": visible_columns,
            "row_count": result["row_count"],
            "content_range": result["content_range"],
        }

    async def discover_astra_collections(self) -> dict[str, Any]:
        collections = await self.astra_client.list_collections()
        return {"collections": collections, "count": len(collections)}

    async def discover_astra_collection_sample(
        self,
        collection_name: str | None = None,
        limit: int = 3,
    ) -> dict[str, Any]:
        collection = collection_name or self.mappings["astra"]["collection"]
        documents = await self.astra_client.find(collection=collection, limit=limit)
        top_level_keys = sorted({key for doc in documents for key in doc.keys()})
        metadata_path = self.mappings["astra"]["fields"].get("metadata", "metadata")
        metadata_keys = sorted(
            {
                metadata_key
                for doc in documents
                for metadata in [get_nested_value(doc, metadata_path)]
                if isinstance(metadata, dict)
                for metadata_key in metadata.keys()
            }
        )
        ordering_fields = [
            field
            for field in [
                "chunk_order",
                "metadata.ticket_chunk_index",
                "metadata.chunk_index",
                "metadata.document_order_key",
                "_id",
            ]
            if any(get_nested_value(doc, field) is not None for doc in documents)
        ]
        return {
            "collection": collection,
            "sample_documents": documents,
            "top_level_keys": top_level_keys,
            "metadata_keys": metadata_keys,
            "ordering_fields": ordering_fields,
        }

# Made with Bob
