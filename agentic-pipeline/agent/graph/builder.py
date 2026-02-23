"""Build and compile the LangGraph agent graph."""

from langgraph.graph import END, StateGraph

from agent.chains.factory import get_orchestrator_chain
from agent.graph.edges import route_by_intent, should_continue
from agent.graph.nodes import (
    memory_hook_node,
    orchestrator_node,
    router_node,
    set_orchestrator_tools,
    simple_response_node,
    tool_executor_node,
)
from agent.graph.state import OrchestratorState
from agent.logging_config import get_logger

logger = get_logger(__name__)


def build_graph(checkpointer=None, tools: list | None = None):
    """Construct and compile the agent graph.

    Graph wiring:
        START → router → conditional(route_by_intent)
          ├── "simple_response" → simple_response → memory_hook → END
          └── "orchestrator" → orchestrator → conditional(should_continue)
                                                ├── "tool_executor" → tool_executor → orchestrator
                                                └── "memory_hook" → memory_hook → END

    Args:
        checkpointer: Optional AsyncPostgresSaver for short-term memory.
        tools: List of LangChain tools to bind to the orchestrator.

    Returns:
        Compiled LangGraph graph.
    """
    if tools is None:
        tools = []

    # Set up orchestrator with tools
    if tools:
        model_with_tools, prompt = get_orchestrator_chain(tools)
        tools_by_name = {tool.name: tool for tool in tools}
        set_orchestrator_tools(model_with_tools, prompt, tools_by_name)
    else:
        logger.warning("no_tools_provided", msg="Orchestrator will have no tools")

    # Build the graph
    graph = StateGraph(OrchestratorState)

    # Add nodes
    graph.add_node("router", router_node)
    graph.add_node("simple_response", simple_response_node)
    graph.add_node("orchestrator", orchestrator_node)
    graph.add_node("tool_executor", tool_executor_node)
    graph.add_node("memory_hook", memory_hook_node)

    # Entry point
    graph.set_entry_point("router")

    # Router → conditional routing
    graph.add_conditional_edges(
        "router",
        route_by_intent,
        {
            "simple_response": "simple_response",
            "orchestrator": "orchestrator",
        },
    )

    # Simple response → memory hook → END
    graph.add_edge("simple_response", "memory_hook")
    graph.add_edge("memory_hook", END)

    # Orchestrator → conditional (tool loop or finish)
    graph.add_conditional_edges(
        "orchestrator",
        should_continue,
        {
            "tool_executor": "tool_executor",
            "memory_hook": "memory_hook",
        },
    )

    # Tool executor → back to orchestrator (ReAct loop)
    graph.add_edge("tool_executor", "orchestrator")

    # Compile
    compiled = graph.compile(checkpointer=checkpointer)
    logger.info("graph_compiled", nodes=5, has_checkpointer=checkpointer is not None)
    return compiled
