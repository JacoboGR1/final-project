from __future__ import annotations

from typing import Any

from clients.astra_client import AstraClient
from clients.watsonx_client import WatsonxEmbeddingClient
from settings import load_mappings
from utils.errors import BackendError


def get_nested_value(payload: dict[str, Any], dotted_path: str) -> Any:
    current: Any = payload
    for part in dotted_path.split("."):
        if not isinstance(current, dict):
            return None
        current = current.get(part)
    return current


class VectorContextService:
    def __init__(
        self,
        astra_client: AstraClient | None = None,
        embedding_client: WatsonxEmbeddingClient | None = None,
    ) -> None:
        self.astra_client = astra_client or AstraClient()
        self.embedding_client = embedding_client or WatsonxEmbeddingClient()
        self.mappings = load_mappings()
        self.collection = self.mappings["astra"]["collection"]
        self.fields = self.mappings["astra"]["fields"]

    def _field_path(self, logical_name: str, default: str) -> str:
        return self.fields.get(logical_name, default)

    def _source_filter_candidates(self) -> list[str]:
        source_field = self._field_path("source_id", "metadata.hallazgo")
        candidates = [source_field]
        if source_field.startswith("metadata."):
            candidates.append(source_field.removeprefix("metadata."))
        else:
            candidates.append(f"metadata.{source_field}")
        return list(dict.fromkeys(candidates))

    def _chunk_order(self, document: dict[str, Any]) -> tuple[Any, bool]:
        for logical_name in ("chunk_order", "chunk_order_fallback"):
            field_path = self.fields.get(logical_name)
            if not field_path:
                continue
            value = get_nested_value(document, field_path)
            if value is not None:
                return value, True
        return document.get("_id"), False

    def _sort_key(self, document: dict[str, Any]) -> tuple[int, float | str]:
        chunk_order, has_chunk_order = self._chunk_order(document)
        if has_chunk_order:
            try:
                return (0, float(chunk_order))
            except (TypeError, ValueError):
                return (0, str(chunk_order))
        return (1, str(document.get("_id", "")))

    def normalize_document(self, document: dict[str, Any]) -> dict[str, Any]:
        source_field = self._field_path("source_id", "metadata.hallazgo")
        content_field = self._field_path("content", "content")
        metadata_field = self._field_path("metadata", "metadata")

        metadata = get_nested_value(document, metadata_field)
        if not isinstance(metadata, dict):
            metadata = {}

        chunk_order, has_chunk_order = self._chunk_order(document)

        return {
            "source_id": get_nested_value(document, source_field),
            "chunk_order": chunk_order,
            "has_chunk_order": has_chunk_order,
            "content": get_nested_value(document, content_field),
            "metadata": metadata,
            "raw": document,
        }

    async def get_context_by_ids(
        self,
        defect_ids: list[str],
        max_chunks_per_id: int = 40,
    ) -> dict[str, Any]:
        result: dict[str, Any] = {}
        warnings: list[str] = []

        for defect_id in defect_ids:
            normalized_id = defect_id.strip().upper()
            docs: list[dict[str, Any]] = []
            filters_tried: list[str] = []
            for source_field in self._source_filter_candidates():
                filters_tried.append(source_field)
                docs = await self.astra_client.find(
                    collection=self.collection,
                    filter={source_field: normalized_id},
                    limit=max_chunks_per_id,
                )
                if docs:
                    break

            docs = sorted(docs, key=self._sort_key)
            normalized_docs = [self.normalize_document(doc) for doc in docs]

            if normalized_docs and any(not doc.get("has_chunk_order") for doc in normalized_docs):
                warnings.append(
                    f"Defect {normalized_id}: chunk order metadata missing in some chunks; fallback sort by _id was used."
                )

            result[normalized_id] = {
                "found": len(normalized_docs) > 0,
                "total_chunks": len(normalized_docs),
                "returned_chunks": len(normalized_docs),
                "context_chunks": normalized_docs,
                "filters_tried": filters_tried,
            }

        if warnings:
            result["_warnings"] = warnings

        return result

    async def get_context_for_single_id(
        self,
        defect_id: str,
        max_chunks: int = 40,
    ) -> list[dict[str, Any]]:
        grouped = await self.get_context_by_ids([defect_id], max_chunks_per_id=max_chunks)
        defect_data = grouped.get(defect_id.strip().upper(), {})
        return defect_data.get("context_chunks", [])

    async def search_context(
        self,
        query: str,
        limit: int = 5,
        filters: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        vector_config = self.mappings["astra"].get("vector_search", {})
        mode = vector_config.get("mode", "external_embeddings")

        if mode == "vectorize":
            sort = {vector_config.get("text_sort_key", "$vectorize"): query}
        elif mode == "external_embeddings":
            provider = vector_config.get("embedding_provider", "watsonx")
            if provider != "watsonx":
                raise BackendError(
                    code="VECTOR_SEARCH_PROVIDER_UNSUPPORTED",
                    message="Only watsonx external embeddings are currently supported.",
                    details={"embedding_provider": provider},
                )
            sort = {vector_config.get("vector_sort_key", "$vector"): self.embedding_client.embed_query(query)}
        else:
            raise BackendError(
                code="VECTOR_SEARCH_NOT_CONFIGURED",
                message="Vector search requires Astra Vectorize or a configured embedding provider.",
                details={"current_mode": mode},
            )

        docs = await self.astra_client.find(
            collection=self.collection,
            filter=self._build_search_filter(filters or {}),
            sort=sort,
            limit=limit,
            include_similarity=True,
        )

        results = []
        for doc in docs:
            normalized = self.normalize_document(doc)
            results.append(
                {
                    "source_id": normalized["source_id"],
                    "content": normalized["content"],
                    "metadata": normalized["metadata"],
                    "score": doc.get("$similarity"),
                }
            )

        return {
            "query": query,
            "total": len(results),
            "results": results,
        }

    def _build_search_filter(self, filters: dict[str, Any]) -> dict[str, Any]:
        logical_to_field = {
            "source_id": self._field_path("source_id", "metadata.hallazgo"),
            "hallazgo": self._field_path("source_id", "metadata.hallazgo"),
            "estado": self._field_path("estado", "metadata.estado"),
            "responsable": self._field_path("responsable", "metadata.responsable"),
            "modulo": self._field_path("modulo", "metadata.modulo"),
            "tipo_ticket": self._field_path("tipo_ticket", "metadata.tipo_ticket"),
        }

        mapped: dict[str, Any] = {}
        for key, value in filters.items():
            field = logical_to_field.get(key, key)
            if key in {"source_id", "hallazgo"} and isinstance(value, str):
                mapped[field] = value.strip().upper()
            else:
                mapped[field] = value
        return mapped
