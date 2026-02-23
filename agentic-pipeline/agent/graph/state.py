"""LangGraph state definition."""

from typing import Annotated, Literal, TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class OrchestratorState(TypedDict):
    """State passed through the agent graph.

    Attributes:
        messages: Conversation history (append-only via add_messages reducer).
        customer_name: User's name if known.
        intent: Classified intent from the router node.
        tool_call_count: Running count of tool invocations in this turn.
        made_tool_calls: Whether any tool calls were made.
        session_id: Conversation session identifier.
    """

    messages: Annotated[list[BaseMessage], add_messages]
    customer_name: str
    intent: Literal["restaurant_search", "simple", "off_topic"]
    tool_call_count: int
    made_tool_calls: bool
    session_id: str
