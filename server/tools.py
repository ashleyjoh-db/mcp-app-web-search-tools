"""
Tavily Search tools for the MCP server.

Drop-in replacement for server/tools.py in the Databricks
mcp-server-hello-world app template. Exposes web search and
news search via the Tavily API.

Swap to Perplexity later by changing the URL, auth, and response
parsing — see README.md for the diff.
"""

import os
import logging
from typing import Optional

import httpx

logger = logging.getLogger(__name__)

TAVILY_API_KEY = os.environ.get("TAVILY_API_KEY", "")
TAVILY_URL = "https://api.tavily.com/search"


def load_tools(mcp_server):
    """Register all Tavily tools on the given FastMCP server instance."""

    @mcp_server.tool
    async def web_search(
        query: str,
        search_depth: Optional[str] = "basic",
        max_results: Optional[int] = 5,
        include_answer: Optional[bool] = True,
        topic: Optional[str] = "general",
    ) -> dict:
        """
        Search the web using Tavily and return results with sources.

        Args:
            query: The search query string.
            search_depth: 'basic' for fast results or 'advanced' for deeper
                          research with more comprehensive content.
            max_results: Number of results to return (1-10).
            include_answer: If True, includes a short AI-generated summary
                            of the search results.
            topic: Search category — 'general' or 'news'.

        Returns:
            A dict with an optional AI answer and a list of sources,
            each containing title, url, content snippet, and relevance score.
        """
        if not TAVILY_API_KEY:
            return {"error": "TAVILY_API_KEY environment variable is not set."}

        payload = {
            "api_key": TAVILY_API_KEY,
            "query": query,
            "search_depth": search_depth,
            "max_results": max_results,
            "include_answer": include_answer,
            "topic": topic,
        }

        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                resp = await client.post(TAVILY_URL, json=payload)
                resp.raise_for_status()
                data = resp.json()

            result = {}

            if include_answer and data.get("answer"):
                result["answer"] = data["answer"]

            result["sources"] = [
                {
                    "title": r.get("title", ""),
                    "url": r.get("url", ""),
                    "content": r.get("content", ""),
                    "score": r.get("score", 0),
                }
                for r in data.get("results", [])
            ]

            result["query"] = data.get("query", query)
            return result

        except httpx.HTTPStatusError as e:
            logger.error("Tavily API error: %s — %s", e.response.status_code, e.response.text)
            return {"error": f"Tavily API returned status {e.response.status_code}"}
        except Exception as e:
            logger.error("Unexpected error: %s", e)
            return {"error": str(e)}

    @mcp_server.tool
    async def web_search_news(
        query: str,
        days: Optional[int] = 3,
        max_results: Optional[int] = 5,
    ) -> dict:
        """
        Search recent news articles using Tavily.

        Args:
            query: The news search query.
            days: Only return articles from the last N days.
            max_results: Number of results to return (1-10).

        Returns:
            A dict with an optional AI answer and a list of news articles,
            each containing title, url, content, publication date, and score.
        """
        if not TAVILY_API_KEY:
            return {"error": "TAVILY_API_KEY environment variable is not set."}

        payload = {
            "api_key": TAVILY_API_KEY,
            "query": query,
            "search_depth": "basic",
            "max_results": max_results,
            "include_answer": True,
            "topic": "news",
            "days": days,
        }

        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                resp = await client.post(TAVILY_URL, json=payload)
                resp.raise_for_status()
                data = resp.json()

            result = {}
            if data.get("answer"):
                result["answer"] = data["answer"]

            result["articles"] = [
                {
                    "title": r.get("title", ""),
                    "url": r.get("url", ""),
                    "content": r.get("content", ""),
                    "published_date": r.get("published_date", ""),
                    "score": r.get("score", 0),
                }
                for r in data.get("results", [])
            ]

            result["query"] = data.get("query", query)
            return result

        except httpx.HTTPStatusError as e:
            logger.error("Tavily API error: %s — %s", e.response.status_code, e.response.text)
            return {"error": f"Tavily API returned status {e.response.status_code}"}
        except Exception as e:
            logger.error("Unexpected error: %s", e)
            return {"error": str(e)}
