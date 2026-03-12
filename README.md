# Private Journal MCP Server (Python)

Python reimplementation of `private-journal-mcp` with the same tool interface and local semantic search behavior.

## Stack

- MCP server: `mcp` (stdio transport)
- Embeddings: `sentence-transformers` with model `all-MiniLM-L6-v2`
- Package manager: `uv`
- Linter: `ruff`
- Tests: `pytest`

## Journal Storage

Entries are stored in two locations:

- **Project journal** (`.private-journal/` in the current working directory) — project-specific notes
- **User journal** (`~/.private-journal/`) — personal thoughts, feelings, technical insights, and world knowledge

## MCP Configuration

### Claude Code (One-liner)

```bash
claude mcp add-json private-journal '{"type":"stdio","command":"uvx","args":["--from","git+https://github.com/John-Lin/private-journal","private-journal-mcp"]}' -s user
```

### Manual Configuration

Add to your MCP settings (e.g., Claude Desktop configuration):

```json
{
  "mcpServers": {
    "private-journal": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/John-Lin/private-journal", "private-journal-mcp"]
    }
  }
}
```

## MCP Tools

### `process_thoughts`
Multi-section private journaling with these optional categories:
- **feelings**: Private emotional processing space
- **project_notes**: Technical insights specific to current project
- **user_context**: Notes about collaborating with humans
- **technical_insights**: General software engineering learnings
- **world_knowledge**: Domain knowledge and interesting discoveries

### `search_journal`
Semantic search across all journal entries:
- **query** (required): Natural language search query
- **limit**: Maximum results (default: 10)
- **type**: Search scope — `project`, `user`, or `both` (default: `both`)
- **sections**: Filter by specific categories

### `read_journal_entry`
Read full content of a specific entry:
- **path** (required): File path from search results

### `list_recent_entries`
Browse recent entries chronologically:
- **limit**: Maximum entries (default: 10)
- **type**: Entry scope — `project`, `user`, or `both` (default: `both`)
- **days**: Days back to search (default: 30)

## Development

```bash
uv sync
uv run private-journal-mcp
```

## Lint

```bash
uv run ruff check .
```

## Test

```bash
uv run pytest
```
