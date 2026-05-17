from __future__ import annotations

from typing import Any
from urllib.parse import quote

import httpx

from settings import get_settings
from utils.errors import BackendError, ConfigurationError, NotFoundError


class AstraClient:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.base_url = (
            f"{self.settings.ASTRA_DB_API_ENDPOINT.rstrip('/')}/api/json/v1/"
            f"{self.settings.ASTRA_DB_KEYSPACE}"
        )
        self.timeout = self.settings.HTTP_TIMEOUT_SECONDS

    @property
    def headers(self) -> dict[str, str]:
        if not self.settings.ASTRA_DB_API_ENDPOINT or not self.settings.ASTRA_DB_APPLICATION_TOKEN:
            raise ConfigurationError(
                code="ASTRA_CONFIG_MISSING",
                message="Astra DB endpoint or application token is missing.",
                details={},
            )
        return {
            "Token": self.settings.ASTRA_DB_APPLICATION_TOKEN,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    async def _post(self, url: str, payload: dict[str, Any]) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(url, headers=self.headers, json=payload)

        if response.status_code == 404:
            raise NotFoundError(
                code="ASTRA_RESOURCE_NOT_FOUND",
                message="Astra DB resource was not found.",
                details={"url": url},
            )
        if response.status_code >= 400:
            raise BackendError(
                code="ASTRA_REQUEST_FAILED",
                message="Astra DB request failed.",
                details={"status_code": response.status_code, "body": response.text[:500]},
            )
        payload = response.json()
        if payload.get("errors"):
            raise BackendError(
                code="ASTRA_COMMAND_FAILED",
                message="Astra DB command returned errors.",
                details={"errors": payload.get("errors")},
            )
        return payload

    async def health(self) -> dict[str, Any]:
        collections = await self.list_collections()
        return {
            "status": "ok",
            "detail": "Collection listing OK",
            "collections_count": len(collections),
        }

    async def list_collections(self) -> list[str]:
        response = await self._post(
            self.base_url,
            {"findCollections": {"options": {"explain": False}}},
        )
        status = response.get("status", {})
        collections = status.get("collections", [])
        if not isinstance(collections, list):
            return []
        normalized: list[str] = []
        for collection in collections:
            if isinstance(collection, str):
                normalized.append(collection)
            elif isinstance(collection, dict) and isinstance(collection.get("name"), str):
                normalized.append(collection["name"])
        return normalized

    async def find(
        self,
        collection: str,
        filter: dict[str, Any] | None = None,
        projection: dict[str, Any] | None = None,
        sort: dict[str, Any] | None = None,
        limit: int | None = None,
        include_similarity: bool = False,
    ) -> list[dict[str, Any]]:
        find_options: dict[str, Any] = {}
        command: dict[str, Any] = {"filter": filter or {}}
        if limit is not None:
            find_options["limit"] = limit
        if include_similarity:
            find_options["includeSimilarity"] = True
        if projection:
            command["projection"] = projection
        if sort:
            command["sort"] = sort
        if find_options:
            command["options"] = find_options

        payload: dict[str, Any] = {"find": command}
        response = await self._post(f"{self.base_url}/{quote(collection)}", payload)
        return response.get("data", {}).get("documents", [])

    async def find_one(self, collection: str, filter: dict[str, Any]) -> dict[str, Any] | None:
        documents = await self.find(collection=collection, filter=filter, limit=1)
        return documents[0] if documents else None

    async def insert_one(self, collection: str, document: dict[str, Any]) -> dict[str, Any]:
        response = await self._post(
            f"{self.base_url}/{quote(collection)}",
            {"insertOne": {"document": document}},
        )
        return response

    async def update_one(
        self,
        collection: str,
        filter: dict[str, Any],
        update: dict[str, Any],
    ) -> dict[str, Any]:
        response = await self._post(
            f"{self.base_url}/{quote(collection)}",
            {"updateOne": {"filter": filter, "update": update}},
        )
        return response

    async def delete_one(self, collection: str, filter: dict[str, Any]) -> dict[str, Any]:
        response = await self._post(
            f"{self.base_url}/{quote(collection)}",
            {"deleteOne": {"filter": filter}},
        )
        return response

# Made with Bob
