from __future__ import annotations

import asyncio
import json
import os
import re
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from private_journal.embeddings import EmbeddingData, EmbeddingService
from private_journal.paths import (
    resolve_project_journal_path,
    resolve_user_journal_path,
)


@dataclass
class SearchResult:
    path: str
    score: float
    text: str
    sections: list[str]
    timestamp: int
    excerpt: str
    type: str


class SearchService:
    def __init__(
        self, project_path: str | None = None, user_path: str | None = None
    ) -> None:
        self.embedding_service = EmbeddingService.get_instance()
        self.project_path = project_path or resolve_project_journal_path()
        self.user_path = user_path or resolve_user_journal_path()

    async def search(
        self, query: str, options: dict | None = None
    ) -> list[SearchResult]:
        options = options or {}
        limit = int(options.get("limit", 10))
        min_score = float(options.get("minScore", 0.1))
        sections = options.get("sections")
        date_range = options.get("dateRange")
        search_type = options.get("type", "both")

        query_embedding = await self.embedding_service.generate_embedding(query)

        all_embeddings: list[dict] = []

        if search_type in {"both", "project"}:
            project_embeddings = await self._load_embeddings_from_path(
                self.project_path, "project"
            )
            all_embeddings.extend(project_embeddings)

        if search_type in {"both", "user"}:
            user_embeddings = await self._load_embeddings_from_path(
                self.user_path, "user"
            )
            all_embeddings.extend(user_embeddings)

        filtered: list[dict] = []
        for entry in all_embeddings:
            if sections and len(sections) > 0:
                has_match = any(
                    any(
                        section.lower() in embedding_section.lower()
                        for embedding_section in entry["sections"]
                    )
                    for section in sections
                )
                if not has_match:
                    continue

            if date_range:
                entry_date = datetime.fromtimestamp(entry["timestamp"] / 1000)
                start = date_range.get("start")
                end = date_range.get("end")
                if start and entry_date < start:
                    continue
                if end and entry_date > end:
                    continue

            filtered.append(entry)

        results = [
            SearchResult(
                path=entry["path"],
                score=self.embedding_service.cosine_similarity(
                    query_embedding, entry["embedding"]
                ),
                text=entry["text"],
                sections=entry["sections"],
                timestamp=entry["timestamp"],
                excerpt=self._generate_excerpt(entry["text"], query),
                type=entry["type"],
            )
            for entry in filtered
        ]

        results = [result for result in results if result.score >= min_score]
        results.sort(key=lambda result: result.score, reverse=True)
        return results[:limit]

    async def list_recent(self, options: dict | None = None) -> list[SearchResult]:
        options = options or {}
        limit = int(options.get("limit", 10))
        search_type = options.get("type", "both")
        date_range = options.get("dateRange")

        all_embeddings: list[dict] = []

        if search_type in {"both", "project"}:
            all_embeddings.extend(
                await self._load_embeddings_from_path(self.project_path, "project")
            )
        if search_type in {"both", "user"}:
            all_embeddings.extend(
                await self._load_embeddings_from_path(self.user_path, "user")
            )

        if date_range:
            start = date_range.get("start")
            end = date_range.get("end")
            filtered = []
            for entry in all_embeddings:
                entry_date = datetime.fromtimestamp(entry["timestamp"] / 1000)
                if start and entry_date < start:
                    continue
                if end and entry_date > end:
                    continue
                filtered.append(entry)
        else:
            filtered = all_embeddings

        filtered.sort(key=lambda item: item["timestamp"], reverse=True)
        filtered = filtered[:limit]

        return [
            SearchResult(
                path=entry["path"],
                score=1.0,
                text=entry["text"],
                sections=entry["sections"],
                timestamp=entry["timestamp"],
                excerpt=self._generate_excerpt(entry["text"], "", 150),
                type=entry["type"],
            )
            for entry in filtered
        ]

    async def read_entry(self, file_path: str) -> str | None:
        resolved_path = Path(file_path).resolve()
        project_root = str(Path(self.project_path).resolve()) + os.sep
        user_root = str(Path(self.user_path).resolve()) + os.sep
        resolved = str(resolved_path)

        in_project = resolved.startswith(project_root)
        in_user = resolved.startswith(user_root)

        if not in_project and not in_user:
            return None

        try:
            return await asyncio.to_thread(resolved_path.read_text, "utf-8")
        except FileNotFoundError:
            return None

    async def _load_embeddings_from_path(
        self, base_path: str, entry_type: str
    ) -> list[dict]:
        embeddings: list[dict] = []
        base = Path(base_path)

        if not base.exists():
            return embeddings

        try:
            day_dirs = await asyncio.to_thread(lambda: list(base.iterdir()))
            for day_dir in day_dirs:
                if not day_dir.is_dir() or not re.match(
                    r"^\d{4}-\d{2}-\d{2}$", day_dir.name
                ):
                    continue

                files = await asyncio.to_thread(lambda: list(day_dir.iterdir()))
                embedding_files = [
                    file for file in files if file.suffix == ".embedding"
                ]

                for embedding_file in embedding_files:
                    try:
                        content = await asyncio.to_thread(
                            embedding_file.read_text, "utf-8"
                        )
                        embedding_data: EmbeddingData = json.loads(content)
                        embeddings.append({**embedding_data, "type": entry_type})
                    except Exception as error:  # noqa: BLE001
                        print(
                            f"Failed to load embedding {embedding_file.name}: {error}",
                            file=sys.stderr,
                        )
        except Exception as error:  # noqa: BLE001
            print(
                f"Failed to read embeddings from {base_path}: {error}", file=sys.stderr
            )

        return embeddings

    def _generate_excerpt(self, text: str, query: str, max_length: int = 200) -> str:
        if query.strip() == "":
            return text[:max_length] + ("..." if len(text) > max_length else "")

        query_words = query.lower().split()
        text_lower = text.lower()

        best_position = 0
        best_score = 0

        upper_bound = max(0, len(text) - max_length)
        for i in range(0, upper_bound + 1, 20):
            window = text_lower[i : i + max_length]
            score = sum(1 for word in query_words if word in window)
            if score > best_score:
                best_score = score
                best_position = i

        excerpt = text[best_position : best_position + max_length]
        if best_position > 0:
            excerpt = "..." + excerpt
        if best_position + max_length < len(text):
            excerpt = excerpt + "..."
        return excerpt
