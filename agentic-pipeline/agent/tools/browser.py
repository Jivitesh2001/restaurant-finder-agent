"""Browser-based tools: explorer (backup search) and research (deep dive).

These tools call the browser microservice over HTTP rather than running Playwright directly.
"""

import json

import httpx
from langchain_core.tools import tool

from agent.config import settings
from agent.logging_config import get_logger

logger = get_logger(__name__)


async def _browse(url: str, wait_selector: str | None = None) -> dict:
    """Call the browser microservice to fetch a page."""
    try:
        async with httpx.AsyncClient(timeout=settings.browser_timeout) as client:
            resp = await client.post(
                f"{settings.browser_service_url}/browse",
                json={
                    "url": url,
                    "wait_selector": wait_selector,
                    "timeout": settings.browser_timeout,
                },
            )
            resp.raise_for_status()
            return resp.json()
    except httpx.TimeoutException:
        return {"status": "error", "message": "Browser request timed out"}
    except Exception as e:
        return {"status": "error", "message": str(e)}


@tool
async def restaurant_explorer_tool(query: str, location: str) -> str:
    """Browse the web to find restaurants — use as a FALLBACK when the primary search returns poor results.

    Args:
        query: Restaurant search query (e.g., "best Italian restaurants").
        location: City or area (e.g., "Delhi").

    Returns:
        JSON string with extracted restaurant information from web pages.
    """
    search_url = f"https://www.google.com/search?q={query}+restaurants+in+{location}"
    logger.info("browser_explorer", url=search_url)

    result = await _browse(search_url)

    if result.get("status") == "error":
        return json.dumps({
            "status": "error",
            "message": result.get("message", "Browser exploration failed"),
        })

    text = result.get("text", "")
    if not text:
        return json.dumps({
            "status": "no_results",
            "message": "Page returned no text content",
        })

    # Pass through extraction chain for structured output
    try:
        from agent.chains.factory import get_extraction_chain
        from langchain_core.messages import HumanMessage

        model, prompt = get_extraction_chain()
        chain = prompt | model
        extraction = await chain.ainvoke({
            "messages": [HumanMessage(content=f"Extract restaurants from:\n\n{text[:3000]}")],
        })

        from agent.chains.factory import extract_json

        restaurants = extract_json(extraction.content, [])
        return json.dumps({
            "status": "success",
            "source": "browser",
            "count": len(restaurants) if isinstance(restaurants, list) else 0,
            "restaurants": restaurants,
        })
    except Exception as e:
        logger.error("extraction_error", error=str(e))
        return json.dumps({
            "status": "partial",
            "source": "browser",
            "raw_text": text[:2000],
            "message": "Extraction failed, raw text provided",
        })


@tool
async def restaurant_research_tool(url: str) -> str:
    """Get detailed information about a specific restaurant by visiting its URL.

    Args:
        url: The restaurant's website URL to research.

    Returns:
        JSON string with detailed restaurant information (menu highlights, hours, reviews).
    """
    logger.info("browser_research", url=url)

    result = await _browse(url)

    if result.get("status") == "error":
        return json.dumps({
            "status": "error",
            "url": url,
            "message": result.get("message", "Failed to load restaurant page"),
        })

    text = result.get("text", "")
    title = result.get("title", "")

    if not text:
        return json.dumps({
            "status": "no_content",
            "url": url,
            "message": "Page returned no readable content",
        })

    return json.dumps({
        "status": "success",
        "url": url,
        "title": title,
        "content": text[:3000],
    })
