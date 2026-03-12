from __future__ import annotations

import asyncio
import random
import re
import sys
from datetime import datetime
from pathlib import Path

from private_journal.embeddings import EmbeddingData, EmbeddingService
from private_journal.paths import resolve_user_journal_path


class JournalManager:
    def __init__(
        self, project_journal_path: str, user_journal_path: str | None = None
    ) -> None:
        self.project_journal_path = project_journal_path
        self.user_journal_path = user_journal_path or resolve_user_journal_path()
        self.embedding_service = EmbeddingService.get_instance()

    async def write_entry(self, content: str) -> None:
        timestamp = datetime.now()
        date_string = self._format_date(timestamp)
        time_string = self._format_timestamp(timestamp)

        day_directory = Path(self.project_journal_path) / date_string
        file_path = day_directory / f"{time_string}.md"

        await self._ensure_directory_exists(day_directory)

        formatted_entry = self._format_entry(content, timestamp)
        await asyncio.to_thread(file_path.write_text, formatted_entry, "utf-8")

        await self._generate_embedding_for_entry(
            str(file_path), formatted_entry, timestamp
        )

    async def write_thoughts(
        self,
        thoughts: dict[str, str | None],
    ) -> None:
        timestamp = datetime.now()

        project_thoughts = {"project_notes": thoughts.get("project_notes")}
        user_thoughts = {
            "feelings": thoughts.get("feelings"),
            "user_context": thoughts.get("user_context"),
            "technical_insights": thoughts.get("technical_insights"),
            "world_knowledge": thoughts.get("world_knowledge"),
        }

        if project_thoughts["project_notes"]:
            await self._write_thoughts_to_location(
                project_thoughts, timestamp, self.project_journal_path
            )

        if any(value is not None for value in user_thoughts.values()):
            await self._write_thoughts_to_location(
                user_thoughts, timestamp, self.user_journal_path
            )

    def _format_date(self, date: datetime) -> str:
        return f"{date.year:04d}-{date.month:02d}-{date.day:02d}"

    def _format_timestamp(self, date: datetime) -> str:
        microseconds = (date.microsecond // 1000) * 1000 + random.randint(0, 999)
        return f"{date.hour:02d}-{date.minute:02d}-{date.second:02d}-{microseconds:06d}"

    def _format_entry(self, content: str, timestamp: datetime) -> str:
        time_display = timestamp.strftime("%I:%M:%S %p").lstrip("0")
        date_display = f"{timestamp.strftime('%B')} {timestamp.day}, {timestamp.year}"

        return (
            "---\n"
            f'title: "{time_display} - {date_display}"\n'
            f"date: {timestamp.isoformat()}\n"
            f"timestamp: {int(timestamp.timestamp() * 1000)}\n"
            "---\n\n"
            f"{content}\n"
        )

    async def _write_thoughts_to_location(
        self,
        thoughts: dict[str, str | None],
        timestamp: datetime,
        base_path: str,
    ) -> None:
        date_string = self._format_date(timestamp)
        time_string = self._format_timestamp(timestamp)

        day_directory = Path(base_path) / date_string
        file_path = day_directory / f"{time_string}.md"

        await self._ensure_directory_exists(day_directory)

        formatted_entry = self._format_thoughts(thoughts, timestamp)
        await asyncio.to_thread(file_path.write_text, formatted_entry, "utf-8")

        await self._generate_embedding_for_entry(
            str(file_path), formatted_entry, timestamp
        )

    def _format_thoughts(
        self, thoughts: dict[str, str | None], timestamp: datetime
    ) -> str:
        time_display = timestamp.strftime("%I:%M:%S %p").lstrip("0")
        date_display = f"{timestamp.strftime('%B')} {timestamp.day}, {timestamp.year}"

        sections: list[str] = []

        if thoughts.get("feelings"):
            sections.append(f"## Feelings\n\n{thoughts['feelings']}")
        if thoughts.get("project_notes"):
            sections.append(f"## Project Notes\n\n{thoughts['project_notes']}")
        if thoughts.get("user_context"):
            sections.append(f"## User Context\n\n{thoughts['user_context']}")
        if thoughts.get("technical_insights"):
            sections.append(
                f"## Technical Insights\n\n{thoughts['technical_insights']}"
            )
        if thoughts.get("world_knowledge"):
            sections.append(f"## World Knowledge\n\n{thoughts['world_knowledge']}")

        return (
            "---\n"
            f'title: "{time_display} - {date_display}"\n'
            f"date: {timestamp.isoformat()}\n"
            f"timestamp: {int(timestamp.timestamp() * 1000)}\n"
            "---\n\n"
            f"{'\n\n'.join(sections)}\n"
        )

    async def _generate_embedding_for_entry(
        self, file_path: str, content: str, timestamp: datetime
    ) -> None:
        try:
            text, sections = self.embedding_service.extract_searchable_text(content)
            if len(text.strip()) == 0:
                return

            embedding = await self.embedding_service.generate_embedding(text)

            embedding_data: EmbeddingData = {
                "embedding": embedding,
                "text": text,
                "sections": sections,
                "timestamp": int(timestamp.timestamp() * 1000),
                "path": file_path,
            }

            await self.embedding_service.save_embedding(file_path, embedding_data)
        except Exception as error:  # noqa: BLE001
            print(
                f"Failed to generate embedding for {file_path}: {error}",
                file=sys.stderr,
            )

    async def generate_missing_embeddings(self) -> int:
        count = 0
        paths = [self.project_journal_path, self.user_journal_path]

        for base_path in paths:
            base = Path(base_path)
            if not base.exists():
                continue

            try:
                for day_dir in await asyncio.to_thread(lambda: list(base.iterdir())):
                    if not day_dir.is_dir() or not re.match(
                        r"^\d{4}-\d{2}-\d{2}$", day_dir.name
                    ):
                        continue

                    for file_path in await asyncio.to_thread(
                        lambda: list(day_dir.iterdir())
                    ):
                        if file_path.suffix != ".md":
                            continue

                        embedding_path = file_path.with_suffix(".embedding")
                        if embedding_path.exists():
                            continue

                        print(
                            f"Generating missing embedding for {file_path}",
                            file=sys.stderr,
                        )
                        content = await asyncio.to_thread(file_path.read_text, "utf-8")
                        extracted = self._extract_timestamp_from_path(str(file_path))
                        timestamp = extracted or datetime.now()
                        await self._generate_embedding_for_entry(
                            str(file_path), content, timestamp
                        )
                        count += 1
            except Exception as error:  # noqa: BLE001
                print(
                    f"Failed to scan {base_path} for missing embeddings: {error}",
                    file=sys.stderr,
                )

        return count

    def _extract_timestamp_from_path(self, file_path: str) -> datetime | None:
        file_name = Path(file_path).stem
        match = re.match(r"^(\d{2})-(\d{2})-(\d{2})-\d{6}$", file_name)
        if not match:
            return None

        hours, minutes, seconds = match.groups()
        dir_name = Path(file_path).parent.name
        date_match = re.match(r"^(\d{4})-(\d{2})-(\d{2})$", dir_name)
        if not date_match:
            return None

        year, month, day = date_match.groups()
        return datetime(
            int(year),
            int(month),
            int(day),
            int(hours),
            int(minutes),
            int(seconds),
        )

    async def _ensure_directory_exists(self, directory: Path) -> None:
        try:
            await asyncio.to_thread(directory.mkdir, parents=True, exist_ok=True)
        except Exception as error:  # noqa: BLE001
            raise RuntimeError(
                f"Failed to create journal directory at {directory}: {error}"
            ) from error
