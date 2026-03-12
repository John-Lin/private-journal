from __future__ import annotations

import shutil
import tempfile
from datetime import datetime
from pathlib import Path

import pytest

from private_journal.journal import JournalManager


def get_formatted_date(date: datetime) -> str:
    return f"{date.year:04d}-{date.month:02d}-{date.day:02d}"


@pytest.fixture
def setup_manager(monkeypatch):
    project_dir = Path(tempfile.mkdtemp(prefix="journal-project-test-"))
    user_dir = Path(tempfile.mkdtemp(prefix="journal-user-test-"))

    monkeypatch.setenv("HOME", str(user_dir))

    manager = JournalManager(str(project_dir))
    yield project_dir, user_dir, manager

    shutil.rmtree(project_dir, ignore_errors=True)
    shutil.rmtree(user_dir, ignore_errors=True)


@pytest.mark.asyncio
async def test_writes_journal_entry_to_correct_file_structure(setup_manager):
    project_temp_dir, _, journal_manager = setup_manager
    await journal_manager.write_entry("This is a test journal entry.")

    date_string = get_formatted_date(datetime.now())
    day_dir = project_temp_dir / date_string

    files = list(day_dir.iterdir())
    assert len(files) == 2

    md_file = next((f for f in files if f.suffix == ".md"), None)
    embedding_file = next((f for f in files if f.suffix == ".embedding"), None)

    assert md_file is not None
    assert embedding_file is not None
    assert md_file.name.endswith(".md")


@pytest.mark.asyncio
async def test_creates_directory_structure_automatically(setup_manager):
    project_temp_dir, _, journal_manager = setup_manager
    await journal_manager.write_entry("Test entry")

    date_string = get_formatted_date(datetime.now())
    day_dir = project_temp_dir / date_string
    assert day_dir.is_dir()


@pytest.mark.asyncio
async def test_formats_entry_content_correctly(setup_manager):
    project_temp_dir, _, journal_manager = setup_manager
    content = "This is my journal entry content."

    await journal_manager.write_entry(content)

    date_string = get_formatted_date(datetime.now())
    day_dir = project_temp_dir / date_string
    md_file = next(f for f in day_dir.iterdir() if f.suffix == ".md")
    file_content = md_file.read_text("utf-8")

    assert "---" in file_content
    assert 'title: "' in file_content
    assert "date: " in file_content
    assert "timestamp: " in file_content
    assert " - " in file_content
    assert content in file_content

    lines = file_content.split("\n")
    assert lines[0] == "---"
    assert lines[1].startswith('title: "')
    assert lines[2].startswith("date: ")
    assert lines[3].startswith("timestamp: ")
    assert lines[4] == "---"
    assert lines[5] == ""
    assert lines[6] == content


@pytest.mark.asyncio
async def test_handles_multiple_entries_on_same_day(setup_manager):
    project_temp_dir, _, journal_manager = setup_manager
    await journal_manager.write_entry("First entry")
    await journal_manager.write_entry("Second entry")

    date_string = get_formatted_date(datetime.now())
    day_dir = project_temp_dir / date_string
    files = list(day_dir.iterdir())

    assert len(files) == 4
    md_files = [f for f in files if f.suffix == ".md"]
    assert len(md_files) == 2
    assert md_files[0].name != md_files[1].name


@pytest.mark.asyncio
async def test_handles_empty_content(setup_manager):
    project_temp_dir, _, journal_manager = setup_manager
    await journal_manager.write_entry("")

    date_string = get_formatted_date(datetime.now())
    day_dir = project_temp_dir / date_string
    files = list(day_dir.iterdir())

    assert len(files) == 1
    file_content = files[0].read_text("utf-8")
    assert "---" in file_content


@pytest.mark.asyncio
async def test_writes_project_notes_to_project_directory(setup_manager):
    project_temp_dir, _, journal_manager = setup_manager

    await journal_manager.write_thoughts({"project_notes": "The architecture is solid"})

    date_string = get_formatted_date(datetime.now())
    project_day_dir = project_temp_dir / date_string
    project_files = list(project_day_dir.iterdir())
    assert len(project_files) == 2

    project_md_file = next(f for f in project_files if f.suffix == ".md")
    content = project_md_file.read_text("utf-8")
    assert "## Project Notes" in content
    assert "The architecture is solid" in content
    assert "## Feelings" not in content


@pytest.mark.asyncio
async def test_writes_user_thoughts_to_user_directory(setup_manager):
    _, user_temp_dir, journal_manager = setup_manager

    await journal_manager.write_thoughts(
        {
            "feelings": "I feel great about this feature",
            "technical_insights": "TypeScript interfaces are powerful",
        }
    )

    date_string = get_formatted_date(datetime.now())
    user_day_dir = user_temp_dir / ".private-journal" / date_string
    user_files = list(user_day_dir.iterdir())
    assert len(user_files) == 2

    user_md_file = next(f for f in user_files if f.suffix == ".md")
    content = user_md_file.read_text("utf-8")
    assert "## Feelings" in content
    assert "## Technical Insights" in content
    assert "## Project Notes" not in content


@pytest.mark.asyncio
async def test_handles_thoughts_with_only_user_sections(setup_manager):
    project_temp_dir, user_temp_dir, journal_manager = setup_manager
    await journal_manager.write_thoughts(
        {"world_knowledge": "Learned something interesting"}
    )

    date_string = get_formatted_date(datetime.now())
    user_day_dir = user_temp_dir / ".private-journal" / date_string
    user_files = list(user_day_dir.iterdir())
    assert len(user_files) == 2

    project_day_dir = project_temp_dir / date_string
    assert not project_day_dir.exists()


@pytest.mark.asyncio
async def test_handles_thoughts_with_only_project_sections(setup_manager):
    project_temp_dir, user_temp_dir, journal_manager = setup_manager
    await journal_manager.write_thoughts({"project_notes": "Pattern works well"})

    date_string = get_formatted_date(datetime.now())
    project_day_dir = project_temp_dir / date_string
    project_files = list(project_day_dir.iterdir())
    assert len(project_files) == 2

    user_day_dir = user_temp_dir / ".private-journal" / date_string
    assert not user_day_dir.exists()


@pytest.mark.asyncio
async def test_uses_explicit_user_journal_path_when_provided(setup_manager):
    project_temp_dir, _, _ = setup_manager
    custom_user_dir = Path(f"/tmp/custom-user-{datetime.now().timestamp()}")
    custom_user_dir.mkdir(parents=True, exist_ok=True)
    custom_manager = JournalManager(str(project_temp_dir), str(custom_user_dir))

    try:
        await custom_manager.write_thoughts({"feelings": "Testing custom path"})
        date_string = get_formatted_date(datetime.now())
        custom_day_dir = custom_user_dir / date_string
        custom_files = list(custom_day_dir.iterdir())
        assert len(custom_files) == 2
    finally:
        shutil.rmtree(custom_user_dir, ignore_errors=True)
