"""Tool aggregator — collects all tools for the orchestrator."""

from agent.logging_config import get_logger
from agent.tools.memory import memory_retrieval_tool
from agent.tools.search import restaurant_data_tool

logger = get_logger(__name__)


def get_all_tools() -> list:
    """Return all available tools, gracefully handling import failures."""
    tools = [restaurant_data_tool, memory_retrieval_tool]

    try:
        from agent.tools.browser import restaurant_explorer_tool, restaurant_research_tool

        tools.extend([restaurant_explorer_tool, restaurant_research_tool])
    except Exception as e:
        logger.warning("browser_tools_unavailable", error=str(e))

    logger.info("tools_loaded", count=len(tools), names=[t.name for t in tools])
    return tools
