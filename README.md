# Tavily Search MCP Server for Databricks

A custom MCP server that exposes [Tavily](https://tavily.com/) web search as tools for Databricks AI agents. Deploy as a Databricks App and connect it to a Supervisor Agent to give your agent real-time web search capabilities.

## Architecture

```
User → Supervisor Agent → MCP Server (Databricks App) → Tavily Search API
```

## Tools

| Tool | Description |
|------|-------------|
| `web_search` | General web search with configurable depth, max results, and topic |
| `web_search_news` | News-specific search with a recency filter (last N days) |

Both tools return an AI-generated answer summary plus a list of sources with titles, URLs, content snippets, and relevance scores.

## Prerequisites

- [Databricks CLI](https://docs.databricks.com/dev-tools/cli/install.html) installed and authenticated
- [uv](https://github.com/astral-sh/uv) installed
- A Tavily API key (free tier: 1,000 calls/month at https://app.tavily.com/home)

## Setup and Deploy

### 1. Clone this repo

```bash
git clone <repo-url>
cd mcp-tavily-app
```

### 2. Create the Databricks secret for your Tavily API key

```bash
databricks secrets create-scope tavily
databricks secrets put-secret tavily api-key --string-value "tvly-YOUR-KEY-HERE"
```

### 3. Create the app with the environment variable config

```bash
databricks apps create mcp-tavily-search --json '{
  "description": "Tavily Search MCP Server",
  "env": [
    {
      "name": "TAVILY_API_KEY",
      "value_from": {
        "secret_scope": "tavily",
        "secret_key": "api-key"
      }
    }
  ]
}'
```

After the app is created, grant the app's service principal access to the secret scope. Copy the `service_principal_client_id` from the create output and run:

```bash
databricks secrets put-acl tavily <service_principal_client_id> READ
```

### 4. Sync and deploy

Replace `<your-email>` with your Databricks workspace email:

```bash
databricks sync . "/Workspace/Users/<your-email>/mcp-tavily-search"
databricks apps deploy mcp-tavily-search \
  --source-code-path "/Workspace/Users/<your-email>/mcp-tavily-search"
```

### 5. Connect to a Supervisor Agent

1. In your Databricks workspace, go to **Agents > Supervisor Agent**
2. Click **Add sub-agent > MCP Server**
3. Select `mcp-tavily-search`
4. Save and test in AI Playground

## Local Development

```bash
# Set your Tavily API key
export TAVILY_API_KEY="tvly-YOUR-KEY-HERE"

# Start the server (runs on http://localhost:8000)
uv run custom-mcp-server
```

The MCP endpoint is available at `http://localhost:8000/mcp`.

### Run integration tests

```bash
uv run pytest tests/ -v
```

## Project Structure

```
server/
├── app.py          # FastAPI + FastMCP setup, middleware
├── main.py         # Entry point (uvicorn runner)
├── tools.py        # Tavily MCP tool definitions
└── utils.py        # Databricks auth helpers
app.yaml            # Databricks Apps deployment config
pyproject.toml      # Dependencies and build config
tests/              # Integration tests
scripts/dev/        # Developer utilities (local testing, OAuth token generation)
```

## Customization

### Swapping to Perplexity

The Tavily integration is a stand-in for Perplexity. To swap, make these changes:

**1. `server/tools.py`** — Replace the API URL, auth, payload, and response parsing:

```python
# Before (Tavily)
TAVILY_API_KEY = os.environ.get("TAVILY_API_KEY", "")
TAVILY_URL = "https://api.tavily.com/search"

# After (Perplexity)
PERPLEXITY_API_KEY = os.environ.get("PERPLEXITY_API_KEY", "")
PERPLEXITY_URL = "https://api.perplexity.ai/chat/completions"
```

In the tool function, replace the Tavily request/response with Perplexity's chat completions format:

```python
payload = {
    "model": "sonar",
    "messages": [{"role": "user", "content": query}],
}
headers = {
    "Authorization": f"Bearer {PERPLEXITY_API_KEY}",
    "Content-Type": "application/json",
}

async with httpx.AsyncClient(timeout=60.0) as client:
    resp = await client.post(PERPLEXITY_URL, json=payload, headers=headers)
    resp.raise_for_status()
    data = resp.json()

result = {
    "answer": data["choices"][0]["message"]["content"],
    "sources": [
        {"url": c.get("url", ""), "title": c.get("title", "")}
        for c in data.get("citations", [])
    ],
    "query": query,
}
```

**2. `app.yaml`** — Update the env var name:

```yaml
env:
  - name: "PERPLEXITY_API_KEY"
    value_from:
      secret_scope: "perplexity"
      secret_key: "api-key"
```

**3. Databricks secrets** — Create the new secret scope:

```bash
databricks secrets create-scope perplexity
databricks secrets put-secret perplexity api-key --string-value "pplx-YOUR-KEY"
databricks secrets put-acl perplexity <service_principal_client_id> READ
```

The MCP tool names (`web_search`, `web_search_news`) and return structure can stay the same so the Supervisor Agent doesn't need reconfiguration.

## Resources

- [Custom MCP Servers on Databricks Apps](https://docs.databricks.com/aws/en/generative-ai/mcp/custom-mcp)
- [Tavily API Documentation](https://docs.tavily.com/)
- [FastMCP Documentation](https://github.com/jlowin/fastmcp)
- [AI Playground - Prototype tool-calling agents](https://docs.databricks.com/aws/en/generative-ai/agent-framework/ai-playground-agent)
