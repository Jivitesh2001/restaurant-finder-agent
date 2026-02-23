"""FastAPI entrypoint: /health and /chat endpoints."""

import uuid
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from langchain_core.messages import HumanMessage
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from pydantic import BaseModel

from agent.config import settings
from agent.graph.builder import build_graph
from agent.guardrails.validators import validate_input, validate_output
from agent.logging_config import get_logger, setup_logging
from agent.observability.langfuse_setup import get_langfuse_handler
from agent.tools import get_all_tools

logger = get_logger(__name__)

# Module-level graph reference set during lifespan
_graph = None
_checkpointer = None


async def _check_ollama() -> dict:
    """Check if the Ollama service is reachable and has models loaded."""
    url = f"http://ollama:11434/api/tags"
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            resp = await client.get(url)
            if resp.status_code == 200:
                models = [m["name"] for m in resp.json().get("models", [])]
                return {"name": "ollama", "status": "healthy", "models": models}
            return {"name": "ollama", "status": "unhealthy"}
    except Exception:
        return {"name": "ollama", "status": "unreachable"}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: init checkpointer, verify Ollama, build graph."""
    global _graph, _checkpointer

    setup_logging()
    logger.info("starting_agent", env=settings.environment)

    # Init PostgreSQL checkpointer (async context manager)
    _checkpointer_cm = None
    try:
        _checkpointer_cm = AsyncPostgresSaver.from_conn_string(settings.sync_database_url)
        _checkpointer = await _checkpointer_cm.__aenter__()
        await _checkpointer.setup()
        logger.info("checkpointer_initialized")
    except Exception as e:
        logger.error("checkpointer_init_failed", error=str(e))
        _checkpointer = None
        _checkpointer_cm = None

    # Check Ollama endpoint (log warning, don't crash)
    ollama_status = await _check_ollama()
    if ollama_status["status"] != "healthy":
        logger.warning("ollama_not_ready", **ollama_status)
    else:
        logger.info("ollama_ready", **ollama_status)

    # Build graph with tools
    tools = get_all_tools()
    _graph = build_graph(checkpointer=_checkpointer, tools=tools)
    logger.info("graph_ready")

    yield

    logger.info("shutting_down")
    # Cleanup checkpointer connection
    if _checkpointer_cm is not None:
        try:
            await _checkpointer_cm.__aexit__(None, None, None)
        except Exception:
            pass


app = FastAPI(title="Restaurant Finder Agent", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None
    user_id: str | None = None


class ChatResponse(BaseModel):
    response: str
    session_id: str
    intent: str | None = None


@app.get("/health")
async def health():
    """Health check with Ollama connectivity status."""
    ollama_status = await _check_ollama()

    return {
        "status": "healthy",
        "graph_ready": _graph is not None,
        "checkpointer": _checkpointer is not None,
        "ollama": ollama_status.get("status"),
        "models": ollama_status.get("models", []),
    }


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Main chat endpoint: guardrails → graph → guardrails."""
    # Input guardrail
    input_check = validate_input(request.message)
    if not input_check.passed:
        return ChatResponse(
            response=input_check.message,
            session_id=request.session_id or str(uuid.uuid4()),
            intent=None,
        )

    session_id = request.session_id or str(uuid.uuid4())
    user_id = request.user_id or "default"

    # Build invocation config
    config = {
        "configurable": {"thread_id": session_id},
    }

    # Add Langfuse callback if available
    langfuse_handler = get_langfuse_handler(session_id=session_id, user_id=user_id)
    if langfuse_handler:
        config["callbacks"] = [langfuse_handler]

    # Invoke the graph
    try:
        input_state = {
            "messages": [HumanMessage(content=request.message)],
            "customer_name": "",
            "intent": "simple",
            "tool_call_count": 0,
            "made_tool_calls": False,
            "session_id": session_id,
        }

        result = await _graph.ainvoke(input=input_state, config=config)

        # Extract response text from last AI message
        response_text = ""
        for msg in reversed(result.get("messages", [])):
            if hasattr(msg, "content") and msg.content and not hasattr(msg, "tool_call_id"):
                response_text = msg.content
                break

        if not response_text:
            response_text = "I couldn't generate a response. Please try again."

    except Exception as e:
        logger.error("graph_invocation_error", error=str(e))
        response_text = "I encountered an error processing your request. Please try again."

    # Output guardrail
    output_check = validate_output(response_text)
    if not output_check.passed:
        response_text = output_check.message
    elif output_check.message:
        # Redacted output
        response_text = output_check.message

    return ChatResponse(
        response=response_text,
        session_id=session_id,
        intent=result.get("intent") if "result" in dir() else None,
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("agent.main:app", host=settings.agent_host, port=settings.agent_port, reload=True)
