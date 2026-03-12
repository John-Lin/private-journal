from __future__ import annotations

import asyncio
import json
import re
import sys
from pathlib import Path
from typing import TypedDict

import numpy as np
from sentence_transformers import SentenceTransformer


class EmbeddingData(TypedDict):
    embedding: list[float]
    text: str
    sections: list[str]
    timestamp: int
    path: str


class EmbeddingService:
    _instance: "EmbeddingService | None" = None

    def __init__(self) -> None:
        self.extractor: SentenceTransformer | None = None
        self.model_name = "sentence-transformers/all-MiniLM-L6-v2"
        self._init_task: asyncio.Task[None] | None = None

    @classmethod
    def get_instance(cls) -> "EmbeddingService":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    async def initialize(self) -> None:
        if self._init_task is not None:
            await self._init_task
            return

        self._init_task = asyncio.create_task(self._do_initialize())
        await self._init_task

    async def _do_initialize(self) -> None:
        try:
            print("Loading embedding model...", file=sys.stderr)
            self.extractor = await asyncio.to_thread(
                SentenceTransformer, self.model_name
            )
            print("Embedding model loaded successfully", file=sys.stderr)
        except Exception as error:  # noqa: BLE001
            print(f"Failed to load embedding model: {error}", file=sys.stderr)
            raise

    async def generate_embedding(self, text: str) -> list[float]:
        if self.extractor is None:
            await self.initialize()

        if self.extractor is None:
            raise RuntimeError("Embedding model not initialized")

        try:
            vector = await asyncio.to_thread(
                self.extractor.encode,
                text,
                normalize_embeddings=True,
            )
            return np.asarray(vector, dtype=float).tolist()
        except Exception as error:  # noqa: BLE001
            print(f"Failed to generate embedding: {error}", file=sys.stderr)
            raise

    def cosine_similarity(self, a: list[float], b: list[float]) -> float:
        if len(a) != len(b):
            raise ValueError("Vectors must have same length")

        dot_product = 0.0
        norm_a = 0.0
        norm_b = 0.0

        for i in range(len(a)):
            dot_product += a[i] * b[i]
            norm_a += a[i] * a[i]
            norm_b += b[i] * b[i]

        if norm_a == 0 or norm_b == 0:
            return 0.0

        return dot_product / ((norm_a**0.5) * (norm_b**0.5))

    async def save_embedding(
        self, file_path: str, embedding_data: EmbeddingData
    ) -> None:
        embedding_path = Path(file_path).with_suffix(".embedding")
        await asyncio.to_thread(
            embedding_path.write_text,
            json.dumps(embedding_data, indent=2),
            "utf-8",
        )

    async def load_embedding(self, file_path: str) -> EmbeddingData | None:
        embedding_path = Path(file_path).with_suffix(".embedding")
        try:
            content = await asyncio.to_thread(embedding_path.read_text, "utf-8")
            data = json.loads(content)
            return data
        except FileNotFoundError:
            return None

    def extract_searchable_text(self, markdown_content: str) -> tuple[str, list[str]]:
        without_frontmatter = re.sub(
            r"^---\n.*?\n---\n", "", markdown_content, flags=re.S
        )

        sections = re.findall(r"^## (.+)$", without_frontmatter, flags=re.M)

        clean_text = re.sub(r"^## .+$", "", without_frontmatter, flags=re.M)
        clean_text = re.sub(r"\n{3,}", "\n\n", clean_text)
        clean_text = clean_text.strip()

        return clean_text, sections
