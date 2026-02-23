"""Conditional edge functions for the LangGraph graph."""

from agent.config import settings
from agent.graph.state import OrchestratorState
from agent.logging_config import get_logger

logger = get_logger(__name__)


def route_by_intent(state: OrchestratorState) -> str:
    """Route after the router node based on classified intent.

    Returns:
        "simple_response" for simple/off_topic intents.
        "orchestrator" for restaurant_search intent.
    """
    intent = state.get("intent", "simple")

    if intent == "restaurant_search":
        logger.debug("routing_to_orchestrator")
        return "orchestrator"

    logger.debug("routing_to_simple", intent=intent)
    return "simple_response"


def should_continue(state: OrchestratorState) -> str:
    """Decide whether the orchestrator should continue with tools or finish.

    Returns:
        "tool_executor" if the last message has tool calls and within limit.
        "memory_hook" if done (no tool calls or limit reached).
    """
    messages = state.get("messages", [])
    if not messages:
        return "memory_hook"

    last_message = messages[-1]
    tool_call_count = state.get("tool_call_count", 0)
    max_calls = settings.max_tool_calls

    has_tool_calls = hasattr(last_message, "tool_calls") and last_message.tool_calls

    if has_tool_calls and tool_call_count < max_calls:
        logger.debug("continuing_tool_loop", count=tool_call_count)
        return "tool_executor"

    if tool_call_count >= max_calls:
        logger.warning("tool_call_limit_reached", count=tool_call_count)

    return "memory_hook"
