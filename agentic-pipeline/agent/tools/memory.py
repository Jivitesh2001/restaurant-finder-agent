"""Memory retrieval tool — semantic search over user preferences and facts in QdrantDB."""

import json

from langchain_core.tools import tool

from agent.logging_config import get_logger

logger = get_logger(__name__)


@tool
async def memory_retrieval_tool(query: str, user_id: str = "default") -> str:
    """Recall user preferences and past facts from long-term memory.

    Use this to check if the user has previously mentioned dietary restrictions,
    favorite cuisines, preferred price ranges, or other preferences.

    Args:
        query: What to search for (e.g., "dietary preferences", "favorite cuisine").
        user_id: The user's identifier.

    Returns:
        JSON string with recalled preferences and facts.
    """
    logger.info("memory_recall", query=query, user_id=user_id)

    try:
        from agent.memory.long_term import get_ltm

        ltm = get_ltm()

        preferences = await ltm.recall_preferences(user_id, query, limit=5)
        facts = await ltm.recall_facts(user_id, query, limit=5)

        all_memories = preferences + facts

        if not all_memories:
            return json.dumps({
                "status": "no_memories",
                "message": f"No stored preferences or facts found for query: {query}",
            })

        return json.dumps({
            "status": "success",
            "count": len(all_memories),
            "memories": all_memories,
        })

    except Exception as e:
        logger.warning("memory_recall_error", error=str(e))
        return json.dumps({
            "status": "error",
            "message": f"Memory recall failed: {str(e)}",
        })
