from __future__ import annotations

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

    @classmethod
    def get_instance(cls) -> "EmbeddingService":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def initialize(self) -> None:
        if self.extractor is not None:
            return

        try:
            print("Loading embedding model...", file=sys.stderr)
            self.extractor = SentenceTransformer(self.model_name)
            print("Embedding model loaded successfully", file=sys.stderr)
        except Exception as error:  # noqa: BLE001
            print(f"Failed to load embedding model: {error}", file=sys.stderr)
            raise

    def generate_embedding(self, text: str) -> list[float]:
        if self.extractor is None:
            self.initialize()
        if self.extractor is None:
            raise RuntimeError("Embedding model failed to initialize")

        try:
            vector = self.extractor.encode(text, normalize_embeddings=True)
            return np.asarray(vector, dtype=np.float64).tolist()
        except Exception as error:  # noqa: BLE001
            print(f"Failed to generate embedding: {error}", file=sys.stderr)
            raise

    def cosine_similarity(self, a: list[float], b: list[float]) -> float:
        va = np.asarray(a)
        vb = np.asarray(b)
        norm_a = np.linalg.norm(va)
        norm_b = np.linalg.norm(vb)
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return float(np.dot(va, vb) / (norm_a * norm_b))

    def save_embedding(self, file_path: str, embedding_data: EmbeddingData) -> None:
        embedding_path = Path(file_path).with_suffix(".embedding")
        embedding_path.write_text(json.dumps(embedding_data, indent=2), "utf-8")

    def load_embedding(self, file_path: str) -> EmbeddingData | None:
        embedding_path = Path(file_path).with_suffix(".embedding")
        try:
            content = embedding_path.read_text("utf-8")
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
