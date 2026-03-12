from __future__ import annotations

import os
from pathlib import Path

from private_journal.paths import resolve_journal_path
from private_journal.paths import resolve_project_journal_path
from private_journal.paths import resolve_user_journal_path


def test_resolve_journal_path_uses_current_directory_when_reasonable(monkeypatch):
    mock_cwd = "/Users/test/projects/my-app"
    monkeypatch.setattr(os, "getcwd", lambda: mock_cwd)

    result = resolve_journal_path(".private-journal", True)
    assert result == str(Path(mock_cwd) / ".private-journal")


def test_resolve_journal_path_skips_system_directories(monkeypatch):
    system_paths = ["/", "C:\\", "/System", "/usr"]
    monkeypatch.setenv("HOME", "/Users/test")

    for system_path in system_paths:
        monkeypatch.setattr(os, "getcwd", lambda value=system_path: value)
        result = resolve_journal_path(".private-journal", True)
        assert result == "/Users/test/.private-journal"


def test_resolve_journal_path_falls_back_to_home(monkeypatch):
    monkeypatch.setenv("HOME", "/Users/test")
    monkeypatch.delenv("USERPROFILE", raising=False)

    result = resolve_journal_path(".private-journal", False)
    assert result == "/Users/test/.private-journal"


def test_resolve_journal_path_uses_userprofile(monkeypatch):
    monkeypatch.delenv("HOME", raising=False)
    monkeypatch.setenv("USERPROFILE", "C:\\Users\\test")

    result = resolve_journal_path(".private-journal", False)
    assert result == str(Path("C:\\Users\\test") / ".private-journal")


def test_resolve_journal_path_falls_back_to_tmp(monkeypatch):
    monkeypatch.delenv("HOME", raising=False)
    monkeypatch.delenv("USERPROFILE", raising=False)
    monkeypatch.delenv("TEMP", raising=False)
    monkeypatch.delenv("TMP", raising=False)

    result = resolve_journal_path(".private-journal", False)
    assert result == "/tmp/.private-journal"


def test_resolve_user_journal_path_excludes_current_directory(monkeypatch):
    mock_cwd = "/Users/test/projects/my-app"
    monkeypatch.setattr(os, "getcwd", lambda: mock_cwd)
    monkeypatch.setenv("HOME", "/Users/test")

    result = resolve_user_journal_path()
    assert result == "/Users/test/.private-journal"
    assert "projects/my-app" not in result


def test_resolve_project_journal_path_includes_current_directory(monkeypatch):
    mock_cwd = "/Users/test/projects/my-app"
    monkeypatch.setattr(os, "getcwd", lambda: mock_cwd)

    result = resolve_project_journal_path()
    assert result == str(Path(mock_cwd) / ".private-journal")


def test_user_and_project_paths_consistent_without_project_context(monkeypatch):
    monkeypatch.setattr(os, "getcwd", lambda: "/")
    monkeypatch.setenv("HOME", "/Users/test")

    user_path = resolve_user_journal_path()
    project_path = resolve_project_journal_path()

    assert user_path == "/Users/test/.private-journal"
    assert project_path == "/Users/test/.private-journal"
