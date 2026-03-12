from __future__ import annotations

import argparse
import os
import platform
import sys
from pathlib import Path

from private_journal.paths import resolve_project_journal_path
from private_journal.server import PrivateJournalServer


def parse_arguments() -> str:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--journal-path", type=str)
    args, _ = parser.parse_known_args()

    if args.journal_path:
        return str(Path(args.journal_path).resolve())

    return resolve_project_journal_path()


def main() -> None:
    try:
        print("=== Private Journal MCP Server Debug Info ===", file=sys.stderr)
        print(f"Python version: {platform.python_version()}", file=sys.stderr)
        print(f"Platform: {platform.system().lower()}", file=sys.stderr)
        print(f"Architecture: {platform.machine()}", file=sys.stderr)

        try:
            print(f"Current working directory: {os.getcwd()}", file=sys.stderr)
        except OSError as error:
            print(f"Failed to get current working directory: {error}", file=sys.stderr)

        print("Environment variables:", file=sys.stderr)
        print(f"  HOME: {os.environ.get('HOME', 'undefined')}", file=sys.stderr)
        print(
            f"  USERPROFILE: {os.environ.get('USERPROFILE', 'undefined')}",
            file=sys.stderr,
        )
        print(f"  TEMP: {os.environ.get('TEMP', 'undefined')}", file=sys.stderr)
        print(f"  TMP: {os.environ.get('TMP', 'undefined')}", file=sys.stderr)
        print(f"  USER: {os.environ.get('USER', 'undefined')}", file=sys.stderr)
        print(f"  USERNAME: {os.environ.get('USERNAME', 'undefined')}", file=sys.stderr)

        journal_path = parse_arguments()
        print(f"Selected journal path: {journal_path}", file=sys.stderr)
        print("===============================================", file=sys.stderr)

        server = PrivateJournalServer(journal_path)
        server.run()
    except Exception as error:  # noqa: BLE001
        print(f"Failed to start private journal MCP server: {error}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
