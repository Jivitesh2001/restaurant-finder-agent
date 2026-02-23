"""Primary restaurant search tool using DuckDuckGo."""

import json

from duckduckgo_search import DDGS
from langchain_core.tools import tool

from agent.logging_config import get_logger

logger = get_logger(__name__)


@tool
def restaurant_data_tool(query: str, location: str) -> str:
    """Search for restaurants using DuckDuckGo. This is the primary search tool.

    Args:
        query: What to search for (e.g., "Italian restaurants", "best pizza", "vegan cafes").
        location: City or area to search in (e.g., "Delhi", "Mumbai", "New York").

    Returns:
        JSON string with search results including restaurant names, descriptions, and URLs.
    """
    search_query = f"{query} in {location} restaurants"
    logger.info("restaurant_search", query=search_query)

    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(search_query, max_results=10))

        if not results:
            return json.dumps({
                "status": "no_results",
                "query": search_query,
                "count": 0,
                "restaurants": [],
                "message": f"No results found for '{search_query}'. Try a broader search.",
            })

        restaurants = []
        for r in results:
            restaurants.append({
                "title": r.get("title", ""),
                "description": r.get("body", ""),
                "url": r.get("href", ""),
            })

        return json.dumps({
            "status": "success",
            "query": search_query,
            "count": len(restaurants),
            "restaurants": restaurants,
        })

    except Exception as e:
        logger.error("restaurant_search_error", error=str(e))
        return json.dumps({
            "status": "error",
            "query": search_query,
            "count": 0,
            "restaurants": [],
            "message": f"Search failed: {str(e)}",
        })
