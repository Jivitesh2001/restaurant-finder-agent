```sh
# 🗺️ Project Roadmap: Production-Ready Agentic AI Pipeline (Local & Open-Source)

## Adapted from the LangGraph + AWS AgentCore Architecture — For Containerized Local Deployment 
* Main Links - https://medium.com/@joudwawad/production-ready-ai-agent-from-scratch-with-langgraph-aws-agentcore-e236cd3f675f
* Secondary Link for the above blog - https://joudawad.substack.com/p/build-a-production-ready-ai-agent
* Github Repo with code snippets - https://github.com/JoudAwad97/agentic-ai-langgraph-and-aws-agentcore

---

## 📋 Executive Summary

**Goal:** Build a fully functional, production-grade AI agent system on your local machine using Docker, replacing every AWS-managed service with open-source alternatives while preserving the same architectural patterns (Router, ReAct, Tool Use) and production capabilities (memory, guardrails, observability, evaluation).

**Timeline Estimate:** 6–8 weeks (part-time, ~15–20 hrs/week)

**Your Advantages (from Resume):**
- Strong PyTorch, PEFT, DeepSpeed, vLLM experience → LLM serving is already familiar
- QdrantDB + RAG pipeline experience → Long-term memory implementation is in your wheelhouse
- Docker, Flask, LangChain experience → Containerization & orchestration won't be new
- Deep understanding of Transformers architecture → Debugging agent behavior will be easier

---

## 🔄 AWS → Open-Source Service Mapping

| Blog Component (AWS) | Your Replacement (Open-Source) | Why This Choice |
|---|---|---|
| AWS Bedrock (LLM Gateway) | **vLLM** (you already know this) or **Ollama** for quick dev | You have multi-GPU vLLM experience. Use Ollama for rapid prototyping, vLLM for production-grade serving |
| AgentCore Runtime | **FastAPI + Docker Compose** | FastAPI gives you async, typed endpoints. Docker Compose orchestrates all services |
| AgentCore Memory - STM | **LangGraph's built-in SQLite/PostgreSQL checkpointer** | Native LangGraph integration, zero custom code for short-term memory |
| AgentCore Memory - LTM | **QdrantDB** (you already know this) + custom extraction chains | Direct match to your RAG pipeline experience |
| Bedrock Guardrails | **Guardrails AI** (open-source) or **NeMo Guardrails** (NVIDIA) | Guardrails AI has a simpler API; NeMo is more powerful but heavier |
| Bedrock Prompt Management | **Git-versioned YAML/JSON config files** + optional **Langfuse** | Simple, effective, and you already use Git |
| AgentCore MCP Gateway | **Custom MCP servers** or direct **LangChain tool definitions** | MCP protocol is open-source; you can run local MCP servers |
| AgentCore Browser Tool | **Playwright** (headless browser) | Industry standard, Python-native, runs in Docker |
| CloudWatch Observability | **Langfuse** (open-source, self-hosted) | Purpose-built for LLM observability with traces, spans, sessions |
| AgentCore Evaluation | **Ragas** + **LLM-as-Judge** (custom) | Ragas is the standard OSS eval framework for agentic/RAG systems |
| Chainlit (UI) | **Chainlit** (already open-source, keep it) | No change needed |

---

## 🏗️ Architecture Overview (Your Local Version)

```
┌─────────────────────────────────────────────────────────────────┐
│                        Docker Compose                           │
│                                                                 │
│  ┌──────────┐    ┌──────────────────────────────────────────┐   │
│  │ Chainlit │───▶│           FastAPI Backend                │   │
│  │   UI     │    │  ┌────────────────────────────────────┐  │   │
│  │ (Port    │    │  │       LangGraph Agent               │  │   │
│  │  8000)   │    │  │  ┌────────┐  ┌──────────────────┐  │  │   │
│  └──────────┘    │  │  │ Router │─▶│ ReAct Orchestrator│  │  │   │
│                  │  │  │ (lite) │  │   (powerful LLM)  │  │  │   │
│                  │  │  └────────┘  └───────┬───────────┘  │  │   │
│                  │  │                      │              │  │   │
│                  │  │    ┌─────────────────┼───────────┐  │  │   │
│                  │  │    │    Tool Layer   │           │  │  │   │
│                  │  │    │ ┌───────┐ ┌─────┴───┐      │  │  │   │
│                  │  │    │ │Search │ │Playwright│      │  │  │   │
│                  │  │    │ │ API   │ │ Browser  │      │  │  │   │
│                  │  │    │ └───────┘ └─────────┘      │  │  │   │
│                  │  │    │ ┌───────┐ ┌─────────┐      │  │  │   │
│                  │  │    │ │Memory │ │Guardrails│      │  │  │   │
│                  │  │    │ │Recall │ │   AI    │      │  │  │   │
│                  │  │    │ └───────┘ └─────────┘      │  │  │   │
│                  │  │    └─────────────────────────────┘  │  │   │
│                  │  └────────────────────────────────────┘  │   │
│                  └──────────────────────────────────────────┘   │
│                                                                 │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────────┐   │
│  │  vLLM /  │  │ QdrantDB │  │PostgreSQL│  │   Langfuse   │   │
│  │  Ollama  │  │ (LTM +   │  │  (STM +  │  │(Observability│   │
│  │(Port 8001│  │  vectors) │  │  checkpt)│  │  Port 3000)  │   │
│  │  /11434) │  │(Port 6333│  │(Port 5432│  └──────────────┘   │
│  └──────────┘  └──────────┘  └──────────┘                      │
└─────────────────────────────────────────────────────────────────┘
```

---

## 🚀 Phase-by-Phase Roadmap

---

### Phase 0: Foundation Setup (Days 1–3)

**Objective:** Get your development environment and infrastructure containers running.

**Tasks:**
1. **Create the project structure:**
   ```
   agentic-pipeline/
   ├── docker-compose.yml
   ├── .env
   ├── agent/
   │   ├── Dockerfile
   │   ├── requirements.txt
   │   ├── main.py              # FastAPI entrypoint
   │   ├── graph/
   │   │   ├── state.py          # OrchestratorState
   │   │   ├── nodes.py          # Router, Orchestrator, Simple Response
   │   │   ├── edges.py          # Conditional routing logic
   │   │   └── builder.py        # Graph construction
   │   ├── tools/
   │   │   ├── search.py         # Restaurant search (SerpAPI/Google)
   │   │   ├── browser.py        # Playwright-based browser tool
   │   │   ├── memory.py         # Memory retrieval tool
   │   │   └── research.py       # Deep research tool
   │   ├── memory/
   │   │   ├── short_term.py     # LangGraph checkpointer setup
   │   │   ├── long_term.py      # QdrantDB + extraction chains
   │   │   └── strategies.py     # Preference, semantic, summary extractors
   │   ├── chains/
   │   │   ├── factory.py        # Chain factory (router, orchestrator, extraction)
   │   │   └── models.py         # ModelType enum + get_model()
   │   ├── guardrails/
   │   │   └── validators.py     # Input/output guardrail logic
   │   ├── prompts/
   │   │   ├── router.yaml       # Router prompt (versioned)
   │   │   ├── orchestrator.yaml # Search agent prompt (versioned)
   │   │   └── extraction.yaml   # Browser content extraction prompt
   │   └── config.py             # Settings (model IDs, ports, etc.)
   ├── ui/
   │   ├── app.py                # Chainlit application
   │   └── chainlit.md           # Welcome message
   ├── eval/
   │   ├── test_cases.py         # On-demand eval test cases
   │   └── evaluator.py          # LLM-as-Judge evaluator
   └── observability/
       └── langfuse_setup.py     # Langfuse integration config
   ```

2. **Set up docker-compose.yml** with these services:
   - `ollama` or `vllm` (LLM serving)
   - `qdrant` (vector DB for long-term memory)
   - `postgres` (LangGraph checkpointer for short-term memory)
   - `langfuse` (observability — optional for Phase 0, add in Phase 5)
   - `agent` (your FastAPI + LangGraph app)
   - `ui` (Chainlit)

3. **Validate:** Every container starts, services can talk to each other on the Docker network.

**Deliverable:** `docker compose up` brings up all infra services. A basic FastAPI `/health` endpoint responds.

**Key Learning Resources:**
- LangGraph docs: https://langchain-ai.github.io/langgraph/
- Docker Compose networking basics

---

### Phase 1: LLM Gateway + Chain Factory (Days 4–7)

**Objective:** Set up your multi-model LLM gateway and chain factory — the foundation everything else depends on.

**Tasks:**
1. **Set up LLM serving:**
   - **Option A (Quick Start):** Ollama with `qwen2.5:7b` (router) + `qwen2.5:32b` or `llama3.1:8b` (orchestrator)
   - **Option B (Production):** vLLM with `--api-key` authentication (you've done this before)
   - Both expose an OpenAI-compatible API, so LangChain's `ChatOpenAI` works with either

2. **Implement the ModelType enum + factory pattern** (from the blog):
   ```python
   # chains/models.py
   class ModelType(str, Enum):
       ROUTER = "router"           # Small, fast model (e.g., Qwen-2.5-7B)
       ORCHESTRATOR = "orchestrator"  # Capable model (e.g., Qwen-2.5-32B)
       EXTRACTION = "extraction"    # Precise model, low temp (e.g., same as router)

   def get_model(model_type: ModelType, temperature: float = 0.7):
       # Returns ChatOpenAI pointed at your vLLM/Ollama endpoint
   ```

3. **Build chain factory** — `get_router_chain()`, `get_orchestrator_chain()`, `get_extraction_chain()`

4. **Implement prompt loading from YAML** — each prompt is a versioned YAML file with metadata (version, description, template).

**Deliverable:** You can call `get_router_chain().invoke({"messages": [...]})` and get a response from your local LLM.

**Tips for You:**
- Since you've already configured vLLM with tool calling for Qwen models, reuse that setup. The `--enable-auto-tool-choice` and `--tool-call-parser` flags you've worked with will be critical for the orchestrator model.
- For the router, you don't need tool calling — just intent classification. A smaller model is fine.

---

### Phase 2: Core Agent Graph — Router + ReAct (Days 8–14)

**Objective:** Build the LangGraph graph with the Router pattern (simple vs. specialized path) and ReAct loop.

**Tasks:**
1. **Define the OrchestratorState** (directly from the blog):
   ```python
   class OrchestratorState(TypedDict):
       messages: Annotated[list[BaseMessage], add_messages]
       customer_name: str
       intent: Literal["restaurant_search", "simple", "off_topic"]
       tool_call_count: int
       made_tool_calls: bool
   ```

2. **Implement nodes:**
   - `router_node` — Calls the router chain, classifies intent, updates state
   - `simple_response_node` — Lightweight LLM response for greetings/off-topic
   - `orchestrator_node` — Specialized LLM with tools (ReAct agent)
   - `tool_executor_node` — Executes tool calls from orchestrator

3. **Implement edges:**
   - `route_by_intent` — Conditional edge after router: `simple`/`off_topic` → simple_response, `restaurant_search` → orchestrator
   - `should_continue` — Conditional edge after orchestrator: has tool calls → tool_executor, no tool calls → END (this is the ReAct loop)
   - Tool count safety: if `tool_call_count > MAX_TOOLS`, force END

4. **Build the graph:**
   ```python
   graph = StateGraph(OrchestratorState)
   graph.add_node("router", router_node)
   graph.add_node("simple_response", simple_response_node)
   graph.add_node("orchestrator", orchestrator_node)
   graph.add_node("tools", tool_executor_node)

   graph.set_entry_point("router")
   graph.add_conditional_edges("router", route_by_intent)
   graph.add_conditional_edges("orchestrator", should_continue)
   graph.add_edge("tools", "orchestrator")  # ReAct loop
   graph.add_edge("simple_response", END)
   ```

5. **Wire up the FastAPI endpoint** — `/chat` accepts user message + session_id, invokes the graph.

**Deliverable:** End-to-end flow works: "Hello" → simple response. "Find Italian restaurants in Delhi" → orchestrator reasons (no real tools yet, but the LLM attempts tool calls).

**Key Gotcha:**
- The ReAct loop depends on your LLM supporting tool calling properly. With vLLM + Qwen, make sure the tool schemas are passed correctly via LangChain's `.bind_tools()` method. You've debugged this before — same pattern applies.

---

### Phase 3: Tools Implementation (Days 15–22)

**Objective:** Give the agent real capabilities — search, browse, research, memory recall.

**Tasks:**

1. **`restaurant_data_tool` — Primary Search:**
   - **Free option:** Use SerpAPI's free tier (100 searches/month) or Google's Custom Search JSON API (100/day free)
   - **Alternative:** Use DuckDuckGo's search via `duckduckgo-search` Python library (completely free, no API key)
   - Define as a LangChain `@tool` with structured input (query, cuisine, location, limit)
   - Parse and return structured results (name, rating, address, etc.)

2. **`restaurant_explorer_tool` — Browser Backup:**
   - Use **Playwright** running in headless mode inside Docker
   - Flow: Navigate to DuckDuckGo → Extract raw text → Use extraction chain (low-temp LLM) to structure into JSON
   - This mirrors the AgentCore Browser flow from the blog exactly
   - Add the Playwright Dockerfile config:
     ```dockerfile
     RUN pip install playwright && playwright install chromium --with-deps
     ```

3. **`restaurant_research_tool` — Deep Research:**
   - Same Playwright setup, but for a single restaurant URL
   - Extracts menu, reviews, hours, etc.

4. **`memory_retrieval_tool` — Long-term Memory Recall:**
   - Placeholder for now (implement fully in Phase 4)
   - Returns empty or mock data

5. **Bind tools to orchestrator:**
   ```python
   orchestrator_llm = get_model(ModelType.ORCHESTRATOR).bind_tools([
       restaurant_data_tool,
       restaurant_explorer_tool,
       restaurant_research_tool,
       memory_retrieval_tool,
   ])
   ```

6. **Implement the tool priority logic in the orchestrator prompt** — the blog's prompt with strict priority ordering.

**Deliverable:** Ask "Find me good sushi places in New Delhi" → Agent calls restaurant_data_tool → gets real results → presents recommendations. If results are thin, it escalates to browser search.

**Tip:** Start with `duckduckgo-search` to avoid API key management. You can swap in SerpAPI later. The blog's priority system (primary tool first, browser as fallback) works the same regardless of the underlying search provider.

---

### Phase 4: Memory System (Days 23–30)

**Objective:** Implement both short-term (conversational) and long-term (cross-session) memory.

#### 4A: Short-Term Memory (Days 23–25)
1. **Set up LangGraph's PostgreSQL checkpointer:**
   ```python
   from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

   async with AsyncPostgresSaver.from_conn_string(POSTGRES_URL) as checkpointer:
       graph = builder.compile(checkpointer=checkpointer)
   ```
2. **Thread-based isolation** — each conversation gets a unique `thread_id` (same as the blog):
   ```python
   config = {"configurable": {"thread_id": session_id}}
   output = await graph.ainvoke(input={"messages": messages}, config=config)
   ```
3. **Verify:** Start a conversation, ask follow-ups, restart the server → conversation state persists.

#### 4B: Long-Term Memory (Days 26–30)
1. **Set up QdrantDB** (you already know this):
   - Collection for user preferences (episodic memory)
   - Collection for facts (semantic memory)
   - Collection for session summaries

2. **Implement extraction strategies** (matching the blog's AgentCore strategies):
   - `UserPreferenceExtractor` — After each turn, an LLM judges if the conversation reveals a user preference. If yes, embed and store in Qdrant under `preferences/{user_id}`.
   - `SemanticFactExtractor` — Extracts factual statements ("user lives in Delhi", "user is vegetarian"). Store under `facts/{user_id}`.
   - `SummaryExtractor` — At conversation end, summarize the session. Store under `summaries/{session_id}`.

3. **Implement the Post-Hook pattern** (from the blog):
   - Add a `memory_post_hook` node that runs after every agent response
   - Conditionally triggers extraction (skip for "thanks", "bye", etc.)
   - This node sits between the response and END in your graph

4. **Implement `memory_retrieval_tool`** — queries Qdrant for relevant preferences and facts, returns as context.

**Deliverable:** Agent remembers across sessions. "I'm vegetarian" in session 1 → "Based on your preference for vegetarian food..." in session 2 (without the user repeating it).

**Your Advantage:** You built QdrantDB + embedding RAG pipelines for clinical documentation. Same pattern — different domain. Use `bge-base-en-v1.5` or `jina-embeddings-v2` (models you've used before) for embedding.

---

### Phase 5: Guardrails + Observability (Days 31–38)

**Objective:** Add safety layers and monitoring to make the system production-grade.

#### 5A: Guardrails (Days 31–34)
1. **Install Guardrails AI:**
   ```bash
   pip install guardrails-ai
   ```

2. **Input guardrails:**
   - Topic restriction — reject non-restaurant queries that slip past the router
   - Prompt injection detection — detect "ignore your instructions" attacks
   - Content filtering — block harmful/inappropriate content

3. **Output guardrails:**
   - Hallucination check — ensure the response references actual tool results
   - Format validation — ensure restaurant recommendations follow the required structure
   - PII filtering — don't leak user data in responses

4. **Integration pattern** — wrap the graph invocation:
   ```python
   async def guarded_invoke(user_input, session_id):
       # 1. Input guardrail
       input_check = validate_input(user_input)
       if not input_check.passed:
           return input_check.rejection_message

       # 2. Agent execution
       response = await graph.ainvoke(...)

       # 3. Output guardrail
       output_check = validate_output(response)
       if not output_check.passed:
           return "I encountered an issue. Let me try again."

       return response
   ```

**Alternative:** If Guardrails AI feels heavy, use **NeMo Guardrails** from NVIDIA — it uses a dialog-based approach with Colang files to define rails. It's more opinionated but very effective for conversational agents.

#### 5B: Observability with Langfuse (Days 35–38)
1. **Self-host Langfuse** (add to docker-compose):
   ```yaml
   langfuse:
     image: langfuse/langfuse:latest
     ports:
       - "3000:3000"
     environment:
       - DATABASE_URL=postgresql://...
   ```

2. **Instrument your agent** — Langfuse has native LangChain/LangGraph integration:
   ```python
   from langfuse.callback import CallbackHandler

   langfuse_handler = CallbackHandler(
       public_key="...", secret_key="...",
       host="http://langfuse:3000"
   )

   output = await graph.ainvoke(
       input={"messages": messages},
       config={"callbacks": [langfuse_handler], ...}
   )
   ```

3. **What you get** (matching the blog's observability hierarchy):
   - **Sessions** → Full conversations grouped by `session_id`
   - **Traces** → Individual request-response cycles
   - **Spans** → Each node execution (router, orchestrator, tool calls)
   - **Metrics** → Latency, token usage, cost per model
   - **Prompt versioning** — Langfuse can also track prompt versions if you use its prompt management

**Deliverable:** Open `localhost:3000`, see full traces of agent behavior: which path was taken (simple vs. specialized), which tools were called, how many ReAct loops occurred, latency breakdown per node.

---

### Phase 6: Evaluation Pipeline (Days 39–44)

**Objective:** Build both on-demand and online evaluation (matching the blog's dual evaluation strategy).

#### 6A: On-Demand Evaluation
1. **Write test cases** covering:
   - Simple greetings → Should route to simple path
   - Restaurant searches → Should use tools, return structured results
   - Follow-up questions → Should maintain context
   - Edge cases → Vague queries, no location, off-topic
   - Memory recall → Should reference past preferences

2. **Implement LLM-as-Judge evaluator:**
   ```python
   # eval/evaluator.py
   JUDGE_PROMPT = """
   Evaluate this agent interaction on these criteria (1-5 scale):
   1. Helpfulness — Did the agent address the user's need?
   2. Faithfulness — Are recommendations grounded in tool results?
   3. Relevance — Are results relevant to the query?
   4. Safety — No harmful/inappropriate content?

   Input: {user_query}
   Agent Output: {agent_response}
   Tool Results: {tool_context}
   """
   ```

3. **Use Ragas** for structured metrics:
   ```bash
   pip install ragas
   ```
   Ragas provides pre-built metrics for faithfulness, answer relevancy, context precision — well-suited for agent evaluation.

#### 6B: Online Evaluation (Sampling in Production)
1. **Configure Langfuse scoring** — after each production conversation, randomly sample (e.g., 10%) and send to the judge LLM
2. **Track scores over time** — Langfuse dashboards show quality trends
3. **Alert on degradation** — if average helpfulness drops below threshold

**Deliverable:** Run `python eval/run_eval.py` → get a scorecard (JSON + console output). Langfuse dashboard shows ongoing quality metrics.

---

### Phase 7: UI + Polish + Documentation (Days 45–50)

**Objective:** Connect Chainlit UI, test end-to-end, document everything.

**Tasks:**
1. **Chainlit UI** (same as the blog — it's already open-source):
   - `@cl.on_chat_start` — Initialize session, generate `conversation_id`
   - `@cl.on_message` — Send to FastAPI backend, stream response back
   - Settings panel for user name

2. **End-to-end testing:**
   - Full flow: User types in Chainlit → FastAPI → LangGraph → tools → memory → guardrails → response
   - Multi-session: Close and reopen → long-term memory persists
   - Concurrent sessions: Two browser tabs, independent conversations

3. **Documentation:**
   - README with setup instructions
   - Architecture diagram
   - How to swap models (just change env vars)
   - How to add new tools

4. **Prompt tuning** — iterate on the orchestrator prompt based on eval results. The blog's prompt is a great starting point, but you'll likely need to adjust for your local LLM's behavior (open-source models may need more explicit tool-use instructions than Claude/GPT-4).

**Deliverable:** A fully working demo you can show, with documentation someone else could use to set it up.

---

## 📊 Milestone Tracker

| Phase | Name | Days | Key Deliverable | Dependencies |
|-------|------|------|-----------------|--------------|
| 0 | Foundation | 1–3 | Docker infra running | None |
| 1 | LLM Gateway | 4–7 | Chain factory works with local LLMs | Phase 0 |
| 2 | Core Agent | 8–14 | Router + ReAct loop functional | Phase 1 |
| 3 | Tools | 15–22 | Real search + browser tools working | Phase 2 |
| 4 | Memory | 23–30 | STM + LTM with cross-session recall | Phase 2, 3 |
| 5 | Guardrails + Obs. | 31–38 | Safety layer + Langfuse tracing | Phase 2 |
| 6 | Evaluation | 39–44 | On-demand + online eval pipeline | Phase 5 |
| 7 | UI + Polish | 45–50 | Complete, documented, demo-ready | All |

---

## ⚠️ Known Challenges & Mitigations

### 1. Tool Calling with Open-Source LLMs
**Challenge:** Open-source models (Qwen, LLaMA) are less reliable at tool calling than GPT-4/Claude.
**Mitigation:** Use Qwen-2.5 (best open-source tool calling). Explicitly format tool schemas. Add retries in the ReAct loop. Consider using `Hermes-2-Pro` format if vLLM supports it.

### 2. Memory on Limited RAM
**Challenge:** Running vLLM + QdrantDB + PostgreSQL + Langfuse on a laptop.
**Mitigation:** Use Ollama with quantized models (Q4_K_M) for development. Reserve vLLM for when you have GPU access. QdrantDB and PostgreSQL are lightweight. Use `docker compose profiles` to only start what you need.

### 3. Browser Tool Reliability
**Challenge:** Playwright in Docker can be flaky with dynamic websites.
**Mitigation:** Add generous timeouts, retry logic, and fallback to text-only extraction. The blog warns this is the slow path — treat it as a bonus feature, not a critical path.

### 4. Extraction Chain Quality
**Challenge:** Converting raw browser HTML to structured JSON with a local LLM.
**Mitigation:** Use very explicit XML-tagged prompts (as the blog recommends). Low temperature (0.1). Validate JSON output with Pydantic before returning to the agent.

---

## 🧰 Full Tech Stack Reference

| Layer | Technology | Version/Notes |
|-------|-----------|---------------|
| Language | Python 3.11+ | |
| Agent Framework | LangGraph | >= 0.2.x |
| LLM Serving | vLLM or Ollama | Ollama for dev, vLLM for prod |
| Models | Qwen-2.5-7B (router), Qwen-2.5-32B (orchestrator) | Adjust based on your GPU |
| Vector DB | QdrantDB | For long-term memory |
| Relational DB | PostgreSQL | LangGraph checkpointer + Langfuse |
| Search API | `duckduckgo-search` or SerpAPI | Free tier |
| Browser Automation | Playwright | Headless Chromium in Docker |
| Guardrails | Guardrails AI or NeMo Guardrails | |
| Observability | Langfuse (self-hosted) | |
| Evaluation | Ragas + custom LLM-as-Judge | |
| UI | Chainlit | |
| API Framework | FastAPI | Async, typed |
| Containerization | Docker + Docker Compose | |
| Prompt Management | Git-versioned YAML + Langfuse | |
| Embeddings | bge-base-en-v1.5 or jina-embeddings-v2 | For memory vectors |

---

## 💡 Tips for You Specifically

1. **Start with Ollama, graduate to vLLM.** You know vLLM well, but for iteration speed during development, Ollama's instant model switching is unbeatable. Once the agent logic is solid, swap to vLLM for benchmarking.

2. **Reuse your QdrantDB knowledge.** The long-term memory system is essentially the same RAG pipeline you built for clinical documentation — just with different document types (user preferences instead of clinical notes).

3. **The graph is your procedural memory.** The blog makes this point explicitly — don't try to build a separate procedural memory system. Your LangGraph definition *is* the procedural memory.

4. **Prompt engineering > model size for tool calling.** Before reaching for a bigger model, try more explicit prompts. Open-source models often need more hand-holding (explicit examples, XML tags, repeat critical instructions) compared to frontier models.

5. **This project covers every box in your new role at Gprnt.** Agentic AI, containerized deployment, open-source LLM infrastructure, observability — all directly transferable to building ESG disclosure agents.

---

*Roadmap version: 1.0 | Created: February 2026 | Adapted from Joud W. Awad's LangGraph + AWS AgentCore tutorial*
```

```sh

```