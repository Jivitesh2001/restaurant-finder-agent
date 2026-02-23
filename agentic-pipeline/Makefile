.PHONY: dev prod up down logs health check-models test eval clean

# ── Development (with hot reload) ──
dev:
	docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build -d

# ── Production ──
prod:
	docker compose up --build -d

# ── Basic up/down ──
up:
	docker compose up -d

down:
	docker compose down

# ── Infrastructure only (no LLMs) ──
infra:
	docker compose up -d postgres qdrant langfuse

# ── Logs ──
logs:
	docker compose logs -f

logs-agent:
	docker compose logs -f agent

logs-vllm:
	docker compose logs -f vllm-gpu vllm-cpu

# ── Health checks ──
health:
	@echo "=== Service Health ==="
	@curl -sf http://localhost:8080/health 2>/dev/null && echo " Agent: OK" || echo " Agent: DOWN"
	@curl -sf http://localhost:6333/healthz 2>/dev/null && echo " Qdrant: OK" || echo " Qdrant: DOWN"
	@curl -sf http://localhost:3000/api/public/health 2>/dev/null && echo " Langfuse: OK" || echo " Langfuse: DOWN"
	@curl -sf http://localhost:8001/health 2>/dev/null && echo " vLLM GPU: OK" || echo " vLLM GPU: DOWN"
	@curl -sf http://localhost:8002/health 2>/dev/null && echo " vLLM CPU: OK" || echo " vLLM CPU: DOWN"
	@curl -sf http://localhost:8003/health 2>/dev/null && echo " Browser: OK" || echo " Browser: DOWN"

check-models:
	@echo "=== vLLM GPU Models ==="
	@curl -sf http://localhost:8001/v1/models -H "Authorization: Bearer vllm-secret-key" 2>/dev/null | python -m json.tool || echo " vLLM GPU unreachable"
	@echo ""
	@echo "=== vLLM CPU Models ==="
	@curl -sf http://localhost:8002/v1/models -H "Authorization: Bearer vllm-secret-key" 2>/dev/null | python -m json.tool || echo " vLLM CPU unreachable"

# ── Tests ──
test:
	cd agent && python -m pytest tests/ -v

eval:
	cd eval && python evaluator.py

# ── E2E smoke test ──
e2e:
	bash scripts/e2e_test.sh

# ── Clean everything ──
clean:
	docker compose down -v --remove-orphans
	docker system prune -f
