from __future__ import annotations

import asyncio
import shutil
import tempfile
from datetime import datetime
from pathlib import Path

import pytest

from private_journal.embeddings import EmbeddingService
from private_journal.journal import JournalManager
from private_journal.search import SearchService


@pytest.fixture
def setup_services(monkeypatch):
    project_dir = Path(tempfile.mkdtemp(prefix="journal-project-test-"))
    user_dir = Path(tempfile.mkdtemp(prefix="journal-user-test-"))

    monkeypatch.setenv("HOME", str(user_dir))

    journal_manager = JournalManager(str(project_dir))
    search_service = SearchService(str(project_dir), str(user_dir / ".private-journal"))
    yield project_dir, user_dir, journal_manager, search_service

    shutil.rmtree(project_dir, ignore_errors=True)
    shutil.rmtree(user_dir, ignore_errors=True)


@pytest.mark.asyncio
async def test_embedding_service_initializes_and_generates_embeddings():
    service = EmbeddingService.get_instance()
    embedding = await service.generate_embedding(
        "This is a test journal entry about TypeScript programming."
    )

    assert embedding is not None
    assert isinstance(embedding, list)
    assert len(embedding) > 0
    assert isinstance(embedding[0], float)


@pytest.mark.asyncio
async def test_embedding_service_extracts_searchable_text_from_markdown():
    service = EmbeddingService.get_instance()

    markdown = (
        "---\n"
        'title: "Test Entry"\n'
        "date: 2025-05-31T12:00:00.000Z\n"
        "timestamp: 1717056000000\n"
        "---\n\n"
        "## Feelings\n\n"
        "I feel great about this feature implementation.\n\n"
        "## Technical Insights\n\n"
        "TypeScript interfaces are really powerful for maintaining code quality."
    )

    text, sections = service.extract_searchable_text(markdown)
    assert "I feel great about this feature implementation" in text
    assert "TypeScript interfaces are really powerful" in text
    assert 'title: "Test Entry"' not in text
    assert sections == ["Feelings", "Technical Insights"]


@pytest.mark.asyncio
async def test_cosine_similarity_calculation_works_correctly():
    service = EmbeddingService.get_instance()
    similarity1 = service.cosine_similarity([1, 0, 0], [1, 0, 0])
    similarity2 = service.cosine_similarity([1, 0, 0], [0, 1, 0])

    assert similarity1 == pytest.approx(1.0, 1e-5)
    assert similarity2 == pytest.approx(0.0, 1e-5)


@pytest.mark.asyncio
async def test_journal_manager_generates_embeddings_when_writing_thoughts(
    setup_services,
):
    _, user_dir, journal_manager, _ = setup_services
    await journal_manager.write_thoughts(
        {
            "feelings": "I feel excited about implementing this search feature",
            "technical_insights": "Vector embeddings provide semantic understanding of text",
        }
    )

    today = datetime.now()
    date_string = f"{today.year:04d}-{today.month:02d}-{today.day:02d}"
    user_day_dir = user_dir / ".private-journal" / date_string
    user_files = list(user_day_dir.iterdir())

    user_embedding_file = next(
        (f for f in user_files if f.suffix == ".embedding"), None
    )
    assert user_embedding_file is not None

    content = user_embedding_file.read_text("utf-8")
    assert "embedding" in content
    assert "Feelings" in content
    assert "Technical Insights" in content


@pytest.mark.asyncio
async def test_search_service_finds_semantically_similar_entries(setup_services):
    _, _, journal_manager, search_service = setup_services
    await journal_manager.write_thoughts(
        {"feelings": "I feel frustrated with debugging TypeScript errors"}
    )
    await journal_manager.write_thoughts(
        {"technical_insights": "JavaScript async patterns can be tricky"}
    )
    await journal_manager.write_thoughts(
        {"project_notes": "The React component architecture is working well"}
    )

    await asyncio.sleep(0.05)
    results = await search_service.search("feeling upset about TypeScript problems")

    assert len(results) > 0
    assert all(result.score > 0 for result in results)
    assert any("frustrated" in result.text for result in results)


@pytest.mark.asyncio
async def test_search_service_can_filter_by_entry_type(setup_services):
    _, _, journal_manager, search_service = setup_services
    await journal_manager.write_thoughts(
        {"project_notes": "This project uses React and TypeScript"}
    )
    await journal_manager.write_thoughts(
        {"feelings": "I enjoy working with modern JavaScript frameworks"}
    )

    await asyncio.sleep(0.05)

    project_results = await search_service.search(
        "React TypeScript", {"type": "project"}
    )
    user_results = await search_service.search("React TypeScript", {"type": "user"})

    assert len(project_results) > 0
    assert project_results[0].type == "project"
    if user_results:
        assert user_results[0].type == "user"


@pytest.mark.asyncio
async def test_read_entry_rejects_paths_outside_journal_directories(setup_services):
    _, _, _, search_service = setup_services
    result = await search_service.read_entry("/etc/passwd")
    assert result is None


@pytest.mark.asyncio
async def test_read_entry_rejects_path_traversal_attempts(setup_services):
    project_dir, _, _, search_service = setup_services
    traversal_path = project_dir / ".." / ".." / "etc" / "passwd"
    result = await search_service.read_entry(str(traversal_path))
    assert result is None


@pytest.mark.asyncio
async def test_read_entry_allows_paths_within_journal_directories(setup_services):
    project_dir, _, journal_manager, search_service = setup_services
    await journal_manager.write_thoughts(
        {"project_notes": "Test entry for read validation"}
    )

    today = datetime.now()
    date_string = f"{today.year:04d}-{today.month:02d}-{today.day:02d}"
    day_dir = project_dir / date_string
    md_file = next(f for f in day_dir.iterdir() if f.suffix == ".md")

    result = await search_service.read_entry(str(md_file))
    assert result is not None
    assert "Test entry for read validation" in result
