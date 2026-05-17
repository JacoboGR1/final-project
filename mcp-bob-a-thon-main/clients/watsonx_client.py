from __future__ import annotations

from functools import cached_property

from settings import get_settings
from utils.errors import ConfigurationError


class WatsonxEmbeddingClient:
    def __init__(self) -> None:
        self.settings = get_settings()

    def _validate_config(self) -> None:
        missing = [
            name
            for name, value in {
                "WATSONX_API_KEY": self.settings.WATSONX_API_KEY,
                "WATSONX_PROJECT_ID": self.settings.WATSONX_PROJECT_ID,
                "WATSONX_URL": self.settings.WATSONX_URL,
                "WATSONX_EMBEDDING_MODEL": self.settings.WATSONX_EMBEDDING_MODEL,
            }.items()
            if not value
        ]
        if missing:
            raise ConfigurationError(
                code="WATSONX_CONFIG_MISSING",
                message="watsonx embedding configuration is missing.",
                details={"missing": missing},
            )

    @cached_property
    def embeddings(self):
        self._validate_config()
        try:
            from langchain_ibm import WatsonxEmbeddings
        except ImportError as exc:
            raise ConfigurationError(
                code="WATSONX_DEPENDENCY_MISSING",
                message="langchain-ibm is required for watsonx embeddings.",
                details={"package": "langchain-ibm"},
            ) from exc

        return WatsonxEmbeddings(
            model_id=self.settings.WATSONX_EMBEDDING_MODEL,
            url=self.settings.WATSONX_URL,
            project_id=self.settings.WATSONX_PROJECT_ID,
            apikey=self.settings.WATSONX_API_KEY,
        )

    def embed_query(self, query: str) -> list[float]:
        vector = self.embeddings.embed_query(query)
        if not vector:
            raise ConfigurationError(
                code="WATSONX_EMPTY_EMBEDDING",
                message="watsonx returned an empty embedding vector.",
                details={"model": self.settings.WATSONX_EMBEDDING_MODEL},
            )
        return [float(value) for value in vector]
