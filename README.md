# Restaurant Finder - Agentic AI Pipeline

A production-grade AI restaurant finder powered by LangGraph, local LLMs via Ollama, and a full observability stack. Ask for restaurant recommendations in natural language and get real search results with links.

## Features

- **Natural language restaurant search** — "Find the best sushi places in Mumbai"
- **Intent-based routing** — Small LLM classifies intent, large LLM handles complex queries
- **Real search results** — DuckDuckGo integration with Playwright browser fallback
- **Conversation memory** — Short-term (PostgreSQL) and long-term (QdrantDB) memory
- **User preference learning** — Remembers dietary preferences, favorite cuisines across sessions
- **Input/output guardrails** — Prompt injection detection, PII redaction, topic restriction
- **Full observability** — Langfuse tracing for every conversation turn
- **Chat UI** — Chainlit web interface at http://localhost:8000

## Architecture

```
┌─────────────┐     ┌──────────────────┐     ┌─────────────────────────────────────┐
│ Chainlit UI │────▶│  FastAPI Agent    │────▶│         LangGraph StateGraph        │
│  :8000      │     │  :8080           │     │                                     │
└─────────────┘     └──────────────────┘     │  router_node (qwen2.5:0.5b)        │
                                              │    ├─ simple → simple_response      │
                                              │    └─ search → orchestrator_node    │
                                              │                  (qwen2.5:3b + GPU) │
                                              │                  ↕ tool_executor    │
                                              │                  └─ memory_hook     │
                                              └─────────────────────────────────────┘
                                                        │           │          │
                                              ┌─────────┘     ┌─────┘    ┌─────┘
                                              ▼               ▼          ▼
                                        ┌──────────┐  ┌──────────┐  ┌────────┐
                                        │ Ollama   │  │ Postgres │  │ Qdrant │
                                        │ :11434   │  │ :5432    │  │ :6333  │
                                        └──────────┘  └──────────┘  └────────┘
```

## Services

| Service | Port | Purpose |
|---|---|---|
| **Chainlit UI** | 8000 | Chat web interface |
| **FastAPI Agent** | 8080 | Agent backend with /health and /chat endpoints |
| **Ollama** | 11434 | Local LLM serving (qwen2.5:3b GPU + qwen2.5:0.5b CPU) |
| **PostgreSQL** | 5432 | Conversation checkpointer + Langfuse database |
| **QdrantDB** | 6333 | Vector database for long-term memory |
| **Langfuse** | 3000 | Observability and tracing dashboard |
| **Browser** | 8003 | Headless Chromium (Playwright) for web scraping |

## Prerequisites

- **Docker Desktop** with Docker Compose v2
- **NVIDIA GPU** with 4GB+ VRAM and [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/install-guide.html)
- **8GB+ RAM** recommended
- **~5GB disk space** for images and model weights

## Quick Start

### 1. Clone and configure

```bash
cd agentic-pipeline
cp .env.example .env   # Edit if needed, defaults work out of the box
```

### 2. Start infrastructure

```bash
docker compose up -d postgres qdrant ollama langfuse
```

### 3. Pull LLM models (first time only)

```bash
docker compose exec ollama ollama pull qwen2.5:3b
docker compose exec ollama ollama pull qwen2.5:0.5b
```

### 4. Start the agent and UI

```bash
docker compose up -d --build agent browser ui
```

### 5. Open the app

- **Chat UI**: http://localhost:8000
- **Agent API**: http://localhost:8080/health
- **Langfuse**: http://localhost:3000 (sign up on first visit)

## Usage

### Via the Chat UI

Open http://localhost:8000 and type:
- "Hello!" — Gets a friendly greeting
- "Find Italian restaurants in Delhi" — Returns real restaurant results with links
- "I'm vegetarian" — Stores preference for future sessions

### Via the API

```bash
# Health check
curl http://localhost:8080/health

# Simple greeting
curl -X POST http://localhost:8080/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello!"}'

# Restaurant search
curl -X POST http://localhost:8080/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Find sushi restaurants in Mumbai"}'

# With session persistence
curl -X POST http://localhost:8080/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Find pizza in Bangalore", "session_id": "my-session-1"}'
```

## How It Works

### Intent Routing

Every message is first classified by a small LLM (`qwen2.5:0.5b`) into one of three intents:

| Intent | Route | Example |
|---|---|---|
| `restaurant_search` | Orchestrator (3B model + tools) | "Find Thai food near me" |
| `simple` | Simple response (0.5B model) | "Hello", "Thanks" |
| `off_topic` | Simple response (0.5B model) | "What's the weather?" |

### ReAct Tool Loop

For restaurant searches, the orchestrator (`qwen2.5:3b`) enters a ReAct loop:

1. **Reason** about what tools to call
2. **Act** by calling `restaurant_data_tool` (DuckDuckGo search)
3. **Observe** the results and format a response
4. If needed, call browser tools for deeper research (up to 8 tool calls max)

### Memory System

- **Short-term**: PostgreSQL checkpointer preserves conversation within a session
- **Long-term**: After each response, preferences and facts are extracted and stored in QdrantDB as embeddings (`all-MiniLM-L6-v2`), recalled in future sessions

### Guardrails

- **Input**: Blocks prompt injection attempts, enforces message length limits
- **Output**: Redacts PII (emails, phones), detects internal data leaks

## Development

### Rebuild after code changes

```bash
# Agent
docker compose stop agent && docker compose rm -f agent && docker compose build agent && docker compose up -d agent

# All custom services
docker compose up -d --build agent browser ui
```

### View logs

```bash
docker compose logs -f agent       # Agent logs (structlog JSON)
docker compose logs -f ollama      # LLM request logs
docker compose logs -f             # All services
```

### Run tests

```bash
# Unit tests
docker compose exec agent pytest agent/tests/ -v

# End-to-end smoke test
bash scripts/e2e_test.sh
```

### Dev mode (with hot reload)

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d agent
```

## Project Structure

```
agentic-pipeline/
├── docker-compose.yml          # All 7 services
├── .env                        # Environment configuration
├── agent/                      # FastAPI agent (Python)
│   ├── main.py                 # /health and /chat endpoints
│   ├── config.py               # Pydantic Settings
│   ├── graph/                  # LangGraph state, nodes, edges, builder
│   ├── chains/                 # LLM model factory + chain constructors
│   ├── tools/                  # DuckDuckGo, browser, memory tools
│   ├── memory/                 # QdrantDB long-term memory
│   ├── guardrails/             # Input/output validation
│   ├── prompts/                # YAML prompt templates
│   └── tests/                  # Unit tests
├── browser/                    # Playwright microservice
├── ui/                         # Chainlit chat frontend
├── eval/                       # Evaluation pipeline
├── scripts/                    # DB init + smoke tests
└── nginx/                      # Reverse proxy config
```

## Configuration

Key environment variables in `.env`:

| Variable | Default | Description |
|---|---|---|
| `VLLM_GPU_MODEL` | `qwen2.5:3b` | Orchestrator model (GPU) |
| `VLLM_CPU_MODEL` | `qwen2.5:0.5b` | Router/extraction model (CPU) |
| `AGENT_PORT` | `8080` | Agent API port |
| `CHAINLIT_PORT` | `8000` | UI port |
| `POSTGRES_PASSWORD` | `agent-secret` | Database password |
| `MAX_TOOL_CALLS` | `8` | Max tool calls per request |
| `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | Sentence embedding model |

## Troubleshooting

**Ollama models not loading**: Run `docker compose exec ollama ollama list` to verify models. Pull again if missing.

**Agent checkpointer false**: Check that PostgreSQL is healthy and the `DATABASE_URL` in `.env` uses `postgresql://` (not `postgresql+asyncpg://`).

**Browser service crashing**: Ensure `shm_size: 2gb` is set in docker-compose.yml. Playwright needs shared memory for Chromium.

**Langfuse unhealthy**: The `langfuse` database must exist in PostgreSQL. Create it manually: `docker compose exec postgres psql -U agent -c "CREATE DATABASE langfuse;"`

**GPU not detected by Ollama**: Ensure NVIDIA Container Toolkit is installed and Docker Desktop has GPU support enabled.

## License

This project is for educational and research purposes.
