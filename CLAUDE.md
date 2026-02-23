# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

A production-grade Agentic AI Restaurant Finder built on open-source infrastructure. Uses LangGraph for agent orchestration (Router + ReAct pattern), Ollama for local LLM serving, and 7 Docker services for a fully self-contained pipeline.

## Architecture

### Core Pattern: Router + ReAct via LangGraph

```
User → Chainlit UI (port 8000) → FastAPI Agent (port 8080) → LangGraph StateGraph
                                                                  │
                                                           router_node (0.5B model)
                                                           ├── "simple"/"off_topic" → simple_response_node → memory_hook → END
                                                           └── "restaurant_search" → orchestrator_node (3B model, ReAct loop)
                                                                                       ↕ tool_executor_node
                                                                                       └── memory_hook → END
```

### OrchestratorState (LangGraph TypedDict)
```python
class OrchestratorState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    customer_name: str
    intent: Literal["restaurant_search", "simple", "off_topic"]
    tool_call_count: int
    made_tool_calls: bool
    session_id: str
```

### Services (Docker Compose)
| Service | Port | Image | Purpose |
|---|---|---|---|
| PostgreSQL | 5432 | postgres:16-alpine | LangGraph checkpointer + Langfuse DB |
| QdrantDB | 6333 | qdrant/qdrant:latest | Long-term memory (embeddings) |
| Ollama | 11434 | ollama/ollama:latest | LLM serving (GPU + CPU models) |
| Langfuse | 3000 | langfuse/langfuse:2 | Observability / tracing |
| Browser | 8003 | custom (Playwright) | Headless Chromium for web scraping |
| Agent | 8080 | custom (FastAPI) | Agent backend |
| Chainlit UI | 8000 | custom (Chainlit) | Chat frontend |

### Models (via Ollama, routed by ModelType enum)
- **ROUTER** (`qwen2.5:0.5b`): Intent classification, temp=0.0 — no tool calling
- **ORCHESTRATOR** (`qwen2.5:3b`): Tool calling + response generation, temp=0.7, GPU-accelerated
- **EXTRACTION** (`qwen2.5:0.5b`): HTML→JSON parsing, temp=0.1
- **SIMPLE** (`qwen2.5:0.5b`): Greeting/off-topic responses, temp=0.5

All models served via Ollama's OpenAI-compatible API at `http://ollama:11434/v1`, accessed using `langchain_openai.ChatOpenAI`.

### Tools (bound to orchestrator, in priority order)
1. `restaurant_data_tool` — DuckDuckGo search (primary)
2. `restaurant_explorer_tool` — Playwright browser fallback search
3. `restaurant_research_tool` — Deep research on a single restaurant URL
4. `memory_retrieval_tool` — Qdrant semantic search of user preferences/facts

## Project Structure

```
agentic-pipeline/
├── docker-compose.yml          # 7 services + network + volumes
├── docker-compose.dev.yml      # Dev overrides (hot reload, debug logging)
├── Makefile                    # dev, up, down, logs, health, test targets
├── .env                        # Environment variables
├── .env.example                # Template for .env
├── agent/
│   ├── Dockerfile              # Production image (python:3.11-slim)
│   ├── Dockerfile.dev          # Dev image (with hot reload)
│   ├── requirements.txt        # Pinned Python dependencies
│   ├── main.py                 # FastAPI: /health, /chat endpoints + lifespan
│   ├── config.py               # Pydantic Settings from env vars
│   ├── logging_config.py       # structlog JSON configuration
│   ├── graph/
│   │   ├── state.py            # OrchestratorState TypedDict
│   │   ├── nodes.py            # 5 async nodes (router, simple, orchestrator, tool_executor, memory_hook)
│   │   ├── edges.py            # route_by_intent, should_continue conditionals
│   │   └── builder.py          # StateGraph assembly + compilation
│   ├── chains/
│   │   ├── models.py           # ModelType enum + get_model() factory
│   │   └── factory.py          # Chain factories + _extract_json() defensive parser
│   ├── tools/
│   │   ├── __init__.py         # get_all_tools() aggregator
│   │   ├── search.py           # restaurant_data_tool (DuckDuckGo)
│   │   ├── browser.py          # restaurant_explorer_tool + restaurant_research_tool
│   │   └── memory.py           # memory_retrieval_tool (Qdrant)
│   ├── memory/
│   │   ├── long_term.py        # LongTermMemory: QdrantDB + SentenceTransformer
│   │   └── strategies.py       # extract_and_store: preferences, facts, summaries
│   ├── guardrails/
│   │   └── validators.py       # Input (injection detection) + Output (PII, leak) guards
│   ├── prompts/
│   │   ├── loader.py           # load_prompt(name) from YAML
│   │   ├── router.yaml         # Intent classification (7 few-shot examples)
│   │   ├── orchestrator.yaml   # ReAct agent prompt with tool usage rules
│   │   ├── simple.yaml         # Greeting/off-topic responses
│   │   └── extraction.yaml     # HTML→JSON structured extraction
│   ├── observability/
│   │   └── langfuse_setup.py   # get_langfuse_handler() factory
│   └── tests/
│       ├── test_router.py      # Intent classification tests
│       ├── test_tools.py       # Search tool format tests
│       └── test_guardrails.py  # Injection/leak detection tests
├── browser/
│   ├── Dockerfile              # python:3.11-slim + Playwright Chromium
│   ├── requirements.txt
│   └── server.py               # FastAPI: /health, /browse endpoints
├── ui/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── app.py                  # Chainlit: @on_chat_start, @on_message → agent API
│   ├── chainlit.md             # Welcome message
│   └── .chainlit/config.toml
├── eval/
│   ├── test_cases.py           # 7 test scenarios with expected intents
│   └── evaluator.py            # Async eval runner with scorecard
├── scripts/
│   ├── init-db.sql             # PostgreSQL session table
│   ├── init-langfuse-db.sh     # Creates langfuse database
│   └── e2e_test.sh             # Curl-based smoke test
└── nginx/
    └── nginx.conf              # Reverse proxy config
```

## Development Commands

```bash
# Start all services
docker compose up -d

# Start infrastructure only (no agent/UI)
docker compose up -d postgres qdrant ollama langfuse

# Rebuild and restart agent after code changes
docker compose stop agent && docker compose rm -f agent && docker compose build agent && docker compose up -d agent

# View logs
docker compose logs -f agent        # Agent logs
docker compose logs -f ollama       # LLM serving logs

# Health checks
curl http://localhost:8080/health    # Agent (includes checkpointer + ollama status)
curl http://localhost:8003/health    # Browser service
curl http://localhost:3000/api/public/health  # Langfuse

# Test chat endpoint
curl -X POST http://localhost:8080/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Find Italian restaurants in Delhi"}'

# Run unit tests (inside agent container)
docker compose exec agent pytest agent/tests/

# Run e2e smoke test
bash scripts/e2e_test.sh

# Pull Ollama models (done automatically, but can be manual)
docker compose exec ollama ollama pull qwen2.5:3b
docker compose exec ollama ollama pull qwen2.5:0.5b

# Stop everything
docker compose down
```

## Key Implementation Details

### LLM Serving (Ollama)
- Single Ollama instance serves both models via OpenAI-compatible API at `/v1`
- `qwen2.5:3b` (~1.9GB Q4 quantized) runs on GPU for orchestration + tool calling
- `qwen2.5:0.5b` (~397MB) runs on CPU for routing/extraction/simple responses
- All accessed via `ChatOpenAI(base_url="http://ollama:11434/v1", api_key="ollama")`
- Model routing configured in `agent/chains/models.py` via `ModelType` enum

### Short-Term Memory (PostgreSQL Checkpointer)
```python
# In main.py lifespan — uses async context manager pattern
async with AsyncPostgresSaver.from_conn_string(db_url) as checkpointer:
    await checkpointer.setup()
    # Graph invocation uses thread_id for session persistence
    config = {"configurable": {"thread_id": session_id}}
    result = await graph.ainvoke(input=state, config=config)
```

### Long-Term Memory (QdrantDB)
- 3 collections: `user_preferences`, `user_facts`, `session_summaries`
- Embeddings: `all-MiniLM-L6-v2` (384 dimensions, cosine distance)
- Extraction runs in `memory_hook_node` after every response (skips trivial messages)
- `should_extract()` gates: skip for greetings, <5 chars, <2 messages

### Defensive JSON Parsing (for 0.5B model output)
The `_extract_json()` function in `chains/factory.py` has 4 fallback strategies:
1. Direct `json.loads()`
2. Regex `r'\{[^{}]*\}'` extraction
3. Markdown fence extraction
4. Default fallback value

### Guardrails
- **Input**: Prompt injection detection (pattern matching), length limits, topic restriction
- **Output**: Internal leak detection (API keys, URLs), PII redaction (emails, phones, SSNs)
- Flow: `validate_input() → graph.ainvoke() → validate_output()`

### Observability (Langfuse v2)
- Self-hosted at port 3000, requires sign-up on first use
- Callbacks injected via `config["callbacks"] = [langfuse_handler]`
- Tracks session_id and user_id per invocation

## Hardware Requirements

- **GPU**: NVIDIA GPU with 4GB+ VRAM (tested on RTX 3060 Laptop 6GB)
- **RAM**: 8GB+ recommended
- **Disk**: ~5GB for Docker images + model weights
- **Docker**: Docker Desktop with NVIDIA Container Toolkit (for GPU passthrough)

## Tech Stack

- **Python 3.11**, **LangGraph 0.2.x**, **FastAPI** (async)
- **Chainlit 2.x** for chat UI
- **QdrantDB** for vector/long-term memory
- **PostgreSQL 16** for LangGraph checkpointer + Langfuse
- **Ollama** for local LLM serving (OpenAI-compatible API)
- **Playwright** (headless Chromium) for browser tool
- **Langfuse v2** (self-hosted) for observability
- **SentenceTransformers** (all-MiniLM-L6-v2) for embeddings
- **DuckDuckGo Search** for restaurant data
- **structlog** for JSON logging
