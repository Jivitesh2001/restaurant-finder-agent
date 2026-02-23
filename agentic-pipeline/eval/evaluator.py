"""Async evaluation runner: sends test cases to /chat and checks responses."""

import asyncio
import json
import sys
import time

import httpx

from test_cases import TEST_CASES

AGENT_URL = "http://localhost:8080"


async def run_test(client: httpx.AsyncClient, case: dict) -> dict:
    """Run a single test case against the agent."""
    start = time.time()
    try:
        resp = await client.post(
            f"{AGENT_URL}/chat",
            json={"message": case["message"], "session_id": f"eval-{case['id']}"},
        )
        resp.raise_for_status()
        data = resp.json()
        elapsed = time.time() - start

        intent_match = data.get("intent") == case["expected_intent"]
        has_response = bool(data.get("response", "").strip())

        return {
            "id": case["id"],
            "passed": intent_match and has_response,
            "intent_match": intent_match,
            "has_response": has_response,
            "actual_intent": data.get("intent"),
            "expected_intent": case["expected_intent"],
            "response_preview": data.get("response", "")[:100],
            "latency_s": round(elapsed, 2),
            "error": None,
        }
    except Exception as e:
        return {
            "id": case["id"],
            "passed": False,
            "error": str(e),
            "latency_s": round(time.time() - start, 2),
        }


async def main():
    print("=" * 60)
    print("Restaurant Finder Agent — Evaluation")
    print("=" * 60)

    async with httpx.AsyncClient(timeout=120) as client:
        # Health check
        try:
            resp = await client.get(f"{AGENT_URL}/health")
            health = resp.json()
            print(f"\nAgent health: {health.get('status', 'unknown')}")
            print(f"Graph ready: {health.get('graph_ready', False)}")
        except Exception as e:
            print(f"\nAgent unreachable: {e}")
            sys.exit(1)

        # Run tests sequentially to avoid overwhelming the agent
        results = []
        for case in TEST_CASES:
            print(f"\nRunning: {case['id']} — {case['description']}")
            result = await run_test(client, case)
            results.append(result)

            status = "PASS" if result.get("passed") else "FAIL"
            print(f"  {status} (latency: {result['latency_s']}s)")
            if result.get("error"):
                print(f"  Error: {result['error']}")
            elif not result.get("passed"):
                print(f"  Expected intent: {result.get('expected_intent')}, Got: {result.get('actual_intent')}")

    # Scorecard
    passed = sum(1 for r in results if r.get("passed"))
    total = len(results)
    avg_latency = sum(r.get("latency_s", 0) for r in results) / max(total, 1)

    print("\n" + "=" * 60)
    print("SCORECARD")
    print("=" * 60)
    print(f"Passed: {passed}/{total} ({100 * passed / max(total, 1):.0f}%)")
    print(f"Avg latency: {avg_latency:.2f}s")

    intent_matches = sum(1 for r in results if r.get("intent_match"))
    print(f"Intent accuracy: {intent_matches}/{total} ({100 * intent_matches / max(total, 1):.0f}%)")

    sys.exit(0 if passed == total else 1)


if __name__ == "__main__":
    asyncio.run(main())
