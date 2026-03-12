from __future__ import annotations

import asyncio
import sys
from datetime import datetime, timedelta

from mcp.server.fastmcp import FastMCP

from private_journal.journal import JournalManager
from private_journal.search import SearchService


class PrivateJournalServer:
    def __init__(self, journal_path: str) -> None:
        self.journal_manager = JournalManager(journal_path)
        self.search_service = SearchService(journal_path)
        self.server = FastMCP(name="private-journal-mcp")
        self._setup_tool_handlers()

    def _setup_tool_handlers(self) -> None:
        @self.server.tool(
            name="process_thoughts",
            description=(
                "Your PRIVATE JOURNAL for learning and reflection. Write to any combination of these completely "
                "private spaces. Nobody but you will ever see this. Use it to clarify your thoughts and feelings "
                "and to record observations."
            ),
        )
        async def process_thoughts(
            feelings: str | None = None,
            project_notes: str | None = None,
            user_context: str | None = None,
            technical_insights: str | None = None,
            world_knowledge: str | None = None,
        ) -> str:
            thoughts = {
                "feelings": feelings,
                "project_notes": project_notes,
                "user_context": user_context,
                "technical_insights": technical_insights,
                "world_knowledge": world_knowledge,
            }

            if not any(value is not None for value in thoughts.values()):
                raise ValueError("At least one thought category must be provided")

            await self.journal_manager.write_thoughts(thoughts)
            return "Thoughts recorded successfully."

        @self.server.tool(
            name="search_journal",
            description=(
                "Search through your private journal entries using natural language queries. "
                "Returns semantically similar entries ranked by relevance."
            ),
        )
        async def search_journal(
            query: str,
            limit: int = 10,
            type: str = "both",
            sections: list[str] | None = None,
        ) -> str:
            options = {
                "limit": limit,
                "type": type,
                "sections": sections,
            }
            results = await self.search_service.search(query, options)

            if len(results) == 0:
                return "No relevant entries found."

            lines = [f"Found {len(results)} relevant entries:", ""]
            for i, result in enumerate(results, start=1):
                lines.append(
                    f"{i}. [Score: {result.score:.3f}] "
                    f"{datetime.fromtimestamp(result.timestamp / 1000).date()} ({result.type})"
                )
                lines.append(f"   Sections: {', '.join(result.sections)}")
                lines.append(f"   Path: {result.path}")
                lines.append(f"   Excerpt: {result.excerpt}")
                lines.append("")

            return "\n".join(lines).rstrip()

        @self.server.tool(
            name="read_journal_entry",
            description="Read the full content of a specific journal entry by file path.",
        )
        async def read_journal_entry(path: str) -> str:
            content = await self.search_service.read_entry(path)
            if content is None:
                raise ValueError("Entry not found")
            return content

        @self.server.tool(
            name="list_recent_entries",
            description="Get recent journal entries in chronological order.",
        )
        async def list_recent_entries(
            limit: int = 10,
            type: str = "both",
            days: int = 30,
        ) -> str:
            start_date = datetime.now() - timedelta(days=days)
            options = {
                "limit": limit,
                "type": type,
                "dateRange": {"start": start_date},
            }
            results = await self.search_service.list_recent(options)

            if len(results) == 0:
                return f"No entries found in the last {days} days."

            lines = [f"Recent entries (last {days} days):", ""]
            for i, result in enumerate(results, start=1):
                lines.append(
                    f"{i}. {datetime.fromtimestamp(result.timestamp / 1000).date()} ({result.type})"
                )
                lines.append(f"   Sections: {', '.join(result.sections)}")
                lines.append(f"   Path: {result.path}")
                lines.append(f"   Excerpt: {result.excerpt}")
                lines.append("")

            return "\n".join(lines).rstrip()

    def run(self) -> None:
        try:
            print("Checking for missing embeddings...", file=sys.stderr)
            count = asyncio.run(self.journal_manager.generate_missing_embeddings())
            if count > 0:
                print(
                    f"Generated embeddings for {count} existing journal entries.",
                    file=sys.stderr,
                )
        except Exception as error:  # noqa: BLE001
            print(
                f"Failed to generate missing embeddings on startup: {error}",
                file=sys.stderr,
            )

        self.server.run(transport="stdio")
