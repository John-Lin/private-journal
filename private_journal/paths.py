from __future__ import annotations

import os
from pathlib import Path


def resolve_journal_path(
    subdirectory: str = ".private-journal", include_current_directory: bool = True
) -> str:
    possible_paths: list[str] = []

    if include_current_directory:
        try:
            cwd = os.getcwd()
            if cwd not in {"/", "C:\\", "/System", "/usr"}:
                possible_paths.append(str(Path(cwd) / subdirectory))
        except OSError:
            pass

    home = os.environ.get("HOME")
    if home:
        possible_paths.append(str(Path(home) / subdirectory))

    userprofile = os.environ.get("USERPROFILE")
    if userprofile:
        possible_paths.append(str(Path(userprofile) / subdirectory))

    possible_paths.append(str(Path("/tmp") / subdirectory))

    temp = os.environ.get("TEMP")
    if temp:
        possible_paths.append(str(Path(temp) / subdirectory))

    tmp = os.environ.get("TMP")
    if tmp:
        possible_paths.append(str(Path(tmp) / subdirectory))

    valid_paths = [candidate for candidate in possible_paths if candidate]
    if valid_paths:
        return valid_paths[0]
    return str(Path("/tmp") / subdirectory)


def resolve_user_journal_path() -> str:
    return resolve_journal_path(".private-journal", include_current_directory=False)


def resolve_project_journal_path() -> str:
    return resolve_journal_path(".private-journal", include_current_directory=True)
