"""Graph node functions: router, simple_response, orchestrator, tool_executor, memory_hook."""

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from agent.chains.factory import extract_json, get_router_chain, get_simple_chain
from agent.config import settings
from agent.graph.state import OrchestratorState
from agent.logging_config import get_logger

logger = get_logger(__name__)

# These are set by builder.py at graph construction time
_orchestrator_model = None
_orchestrator_prompt = None
_tools_by_name: dict = {}


def set_orchestrator_tools(model, prompt, tools_by_name: dict) -> None:
    """Called by builder to inject the orchestrator chain and tool map."""
    global _orchestrator_model, _orchestrator_prompt, _tools_by_name
    _orchestrator_model = model
    _orchestrator_prompt = prompt
    _tools_by_name = tools_by_name


async def router_node(state: OrchestratorState) -> dict:
    """Classify user intent using the small CPU model.

    Only looks at the last 3 messages for efficiency.
    Validates output against known intents, defaults to "simple".
    """
    model, prompt = get_router_chain()

    # Only send the last 3 messages for classification
    recent = state["messages"][-3:]
    chain = prompt | model

    try:
        result = await chain.ainvoke({"messages": recent})
        raw = result.content.strip().lower()
        logger.debug("router_raw_output", raw=raw)

        # Parse intent from JSON output
        parsed = extract_json(raw, {"intent": "simple"})
        intent = parsed.get("intent", "simple").strip().lower()

        # Validate
        valid_intents = {"restaurant_search", "simple", "off_topic"}
        if intent not in valid_intents:
            logger.warning("router_invalid_intent", raw_intent=intent)
            intent = "simple"

    except Exception as e:
        logger.error("router_node_error", error=str(e))
        intent = "simple"

    logger.info("router_classified", intent=intent)
    return {"intent": intent}


async def simple_response_node(state: OrchestratorState) -> dict:
    """Handle simple/off-topic messages with the small CPU model."""
    model, prompt = get_simple_chain()
    chain = prompt | model

    try:
        result = await chain.ainvoke({"messages": state["messages"][-5:]})
        return {"messages": [AIMessage(content=result.content)]}
    except Exception as e:
        logger.error("simple_response_error", error=str(e))
        return {"messages": [AIMessage(content="Hi! I'm here to help you find restaurants. What cuisine and city are you looking for?")]}


async def orchestrator_node(state: OrchestratorState) -> dict:
    """Run the orchestrator (GPU model with tool calling).

    Invokes the full message history through the orchestrator prompt + model.
    Increments tool_call_count if tool calls are made.
    """
    if _orchestrator_model is None:
        raise RuntimeError("Orchestrator not initialized. Call set_orchestrator_tools first.")

    chain = _orchestrator_prompt | _orchestrator_model

    try:
        result = await chain.ainvoke({"messages": state["messages"]})
    except Exception as e:
        logger.error("orchestrator_error", error=str(e))
        return {
            "messages": [AIMessage(content="I encountered an issue while searching. Could you try rephrasing your request?")],
        }

    # Track tool calls
    new_count = state.get("tool_call_count", 0)
    made = state.get("made_tool_calls", False)
    if hasattr(result, "tool_calls") and result.tool_calls:
        new_count += len(result.tool_calls)
        made = True

    return {
        "messages": [result],
        "tool_call_count": new_count,
        "made_tool_calls": made,
    }


async def tool_executor_node(state: OrchestratorState) -> dict:
    """Execute tool calls from the orchestrator's last message."""
    last_message = state["messages"][-1]
    tool_messages = []

    if not hasattr(last_message, "tool_calls") or not last_message.tool_calls:
        return {"messages": []}

    for tool_call in last_message.tool_calls:
        tool_name = tool_call["name"]
        tool_args = tool_call["args"]
        tool_id = tool_call["id"]

        logger.info("executing_tool", tool=tool_name, args=tool_args)

        tool = _tools_by_name.get(tool_name)
        if tool is None:
            tool_messages.append(
                ToolMessage(
                    content=f'{{"status": "error", "message": "Unknown tool: {tool_name}"}}',
                    tool_call_id=tool_id,
                )
            )
            continue

        try:
            result = await tool.ainvoke(tool_args)
            content = result if isinstance(result, str) else str(result)
        except Exception as e:
            logger.error("tool_execution_error", tool=tool_name, error=str(e))
            content = f'{{"status": "error", "message": "{str(e)}"}}'

        tool_messages.append(ToolMessage(content=content, tool_call_id=tool_id))

    return {"messages": tool_messages}


async def memory_hook_node(state: OrchestratorState) -> dict:
    """Post-response hook: extract and store user preferences in long-term memory.

    Wrapped in try/except — extraction failures must NEVER crash the main flow.
    """
    try:
        from agent.memory.strategies import extract_and_store

        messages = state["messages"]
        session_id = state.get("session_id", "")

        # Only extract if there are enough messages and non-trivial content
        human_messages = [m for m in messages if isinstance(m, HumanMessage)]
        if len(human_messages) < 2:
            return {}

        last_human = human_messages[-1].content
        if len(last_human.strip()) < 5:
            return {}

        await extract_and_store(messages, session_id)
    except Exception as e:
        logger.warning("memory_hook_error", error=str(e))

    return {}
