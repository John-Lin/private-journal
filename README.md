# Private Journal MCP Server (Python)

Python reimplementation of `private-journal-mcp` with the same tool interface and local semantic search behavior.

## Stack

- MCP server: `mcp` (stdio transport)
- Embeddings: `sentence-transformers` with model `all-MiniLM-L6-v2`
- Package manager: `uv`
- Tests: `pytest` + `pytest-asyncio`

## Install

```bash
uv sync
```

## Run

```bash
uv run private-journal-mcp
```

Optional explicit path:

```bash
uv run private-journal-mcp --journal-path /path/to/.private-journal
```

## MCP Tools (same names)

- `process_thoughts`
- `search_journal`
- `read_journal_entry`
- `list_recent_entries`

## Test

```bash
uv run pytest
```
