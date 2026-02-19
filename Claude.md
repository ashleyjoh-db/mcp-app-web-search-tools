# CLAUDE.md - Tavily Search MCP Server

Context for AI assistants working on this codebase.

## What This Is

A custom MCP server that exposes Tavily web search as tools for Databricks AI agents. Built on the `mcp-server-hello-world` Databricks App template with `server/tools.py` replaced for Tavily.

## Project Structure

```
server/
├── app.py          # FastAPI + FastMCP setup, middleware (DO NOT MODIFY middleware)
├── main.py         # Entry point (uvicorn on 0.0.0.0:8000)
├── tools.py        # Tavily MCP tool definitions (ADD NEW TOOLS HERE)
└── utils.py        # Databricks auth helpers (workspace client factory)
app.yaml            # Databricks Apps config (command + env vars)
pyproject.toml      # Dependencies, build config, CLI entry point
tests/              # Integration tests
scripts/dev/        # OAuth token gen, remote testing utilities
```

## Current Tools (in `server/tools.py`)

- `web_search` — General web search via Tavily API. Params: query, search_depth, max_results, include_answer, topic.
- `web_search_news` — News search with recency filter. Params: query, days, max_results.

Both are async, use `httpx.AsyncClient`, and return dicts with `answer`, `sources`/`articles`, and `query`.

## Key Rules

1. **Add tools in `server/tools.py`** inside `load_tools(mcp_server)` — don't create new tool files
2. **Never modify `server/app.py` middleware** — `header_store` context is critical for user auth
3. **Type hints are mandatory** — FastMCP uses them for validation
4. **Docstrings are critical** — AI agents read them to decide when to call tools
5. **Return structured data** — dicts or Pydantic models, not plain strings
6. **Wrap external API calls in try-except** — return error dicts on failure
7. **Run `uv run pytest tests/ -v` after changes**
8. **Don't commit secrets** — `.databrickscfg`, `.env`, API keys

## Adding a Tool

```python
@mcp_server.tool
async def your_tool(param: str) -> dict:
    """Clear description — the AI reads this to know when to call it."""
    try:
        # implementation
        return {"result": "value"}
    except Exception as e:
        return {"error": str(e)}
```

## Auth Patterns

- **Local**: `TAVILY_API_KEY` env var set manually. Databricks SDK uses `~/.databrickscfg`.
- **Deployed**: `TAVILY_API_KEY` injected from Databricks secret scope via `app.yaml`. Databricks SDK auth is automatic (service principal or user token via middleware).

```python
from server import utils
app_client = utils.get_workspace_client()            # Service principal auth
user_client = utils.get_user_authenticated_workspace_client()  # End-user auth
```

## Dev Workflow

```bash
# Local development
export TAVILY_API_KEY="tvly-..."
uv run custom-mcp-server              # http://localhost:8000, MCP at /mcp

# Tests
uv run pytest tests/ -v

# Deploy
databricks sync . "/Workspace/Users/<email>/mcp-tavily-search"
databricks apps deploy mcp-tavily-search \
  --source-code-path "/Workspace/Users/<email>/mcp-tavily-search"
```

## Dependencies

Core: `fastmcp`, `fastapi`, `uvicorn`, `httpx`, `databricks-sdk`, `pydantic`
Dev: `ruff`, `pytest`, `databricks-mcp`, `requests`
