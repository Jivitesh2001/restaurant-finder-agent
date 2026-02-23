"""Memory extraction strategies: extract preferences and facts from conversation."""

import json
import re

from langchain_core.messages import BaseMessage, HumanMessage

from agent.chains.factory import extract_json
from agent.chains.models import ModelType, get_model
from agent.logging_config import get_logger

logger = get_logger(__name__)

# Simple patterns that indicate preferences
PREFERENCE_PATTERNS = [
    r"i(?:'m| am) (vegetarian|vegan|pescatarian)",
    r"i (?:like|love|prefer|enjoy) (.+?)(?:\.|$|,)",
    r"i (?:don'?t|do not) (?:like|eat|want) (.+?)(?:\.|$|,)",
    r"(?:allergic|allergy) to (.+?)(?:\.|$|,)",
    r"i (?:usually|always|often) (?:eat|go for|choose) (.+?)(?:\.|$|,)",
    r"(?:budget|price range).*?(\$+|cheap|moderate|expensive|luxury)",
]


def should_extract(messages: list[BaseMessage]) -> bool:
    """Gate: decide whether to run extraction.

    Skip for short conversations, greetings, or trivial messages.
    """
    human_messages = [m for m in messages if isinstance(m, HumanMessage)]

    if len(human_messages) < 2:
        return False

    last_msg = human_messages[-1].content.strip()
    if len(last_msg) < 5:
        return False

    trivial = {"hi", "hello", "hey", "thanks", "thank you", "bye", "ok", "okay", "yes", "no"}
    if last_msg.lower().strip("!. ") in trivial:
        return False

    return True


def extract_preferences_regex(text: str) -> list[str]:
    """Fast regex-based preference extraction (no LLM needed)."""
    found = []
    text_lower = text.lower()
    for pattern in PREFERENCE_PATTERNS:
        matches = re.findall(pattern, text_lower)
        found.extend(matches)
    return found


async def extract_preferences_llm(messages: list[BaseMessage]) -> list[str]:
    """Use the extraction model to find user preferences in conversation."""
    try:
        model = get_model(ModelType.EXTRACTION)

        conversation_text = "\n".join(
            f"{'User' if isinstance(m, HumanMessage) else 'Assistant'}: {m.content}"
            for m in messages[-6:]
            if hasattr(m, "content") and m.content
        )

        prompt = (
            "Extract food/restaurant preferences from this conversation. "
            "Return a JSON array of preference strings. "
            "Example: [\"vegetarian\", \"likes Italian food\", \"prefers budget-friendly\"]\n"
            "If no preferences found, return: []\n\n"
            f"Conversation:\n{conversation_text}\n\n"
            "Output ONLY the JSON array:"
        )

        result = await model.ainvoke([HumanMessage(content=prompt)])
        parsed = extract_json(result.content.strip(), [])

        if isinstance(parsed, list):
            return [str(p) for p in parsed if p]
        return []

    except Exception as e:
        logger.warning("preference_llm_extraction_error", error=str(e))
        return []


async def extract_facts_llm(messages: list[BaseMessage]) -> list[str]:
    """Use the extraction model to find factual user info in conversation."""
    try:
        model = get_model(ModelType.EXTRACTION)

        conversation_text = "\n".join(
            f"{'User' if isinstance(m, HumanMessage) else 'Assistant'}: {m.content}"
            for m in messages[-6:]
            if hasattr(m, "content") and m.content
        )

        prompt = (
            "Extract factual information about the user from this conversation. "
            "Examples: location, name, dietary needs, group size, occasion. "
            "Return a JSON array of fact strings. "
            "If no facts found, return: []\n\n"
            f"Conversation:\n{conversation_text}\n\n"
            "Output ONLY the JSON array:"
        )

        result = await model.ainvoke([HumanMessage(content=prompt)])
        parsed = extract_json(result.content.strip(), [])

        if isinstance(parsed, list):
            return [str(f) for f in parsed if f]
        return []

    except Exception as e:
        logger.warning("fact_llm_extraction_error", error=str(e))
        return []


async def extract_and_store(messages: list[BaseMessage], session_id: str, user_id: str = "default") -> None:
    """Main extraction pipeline: extract and store preferences + facts."""
    if not should_extract(messages):
        return

    from agent.memory.long_term import get_ltm

    ltm = get_ltm()

    # Fast regex pass on recent human messages
    for msg in messages[-4:]:
        if isinstance(msg, HumanMessage):
            regex_prefs = extract_preferences_regex(msg.content)
            for pref in regex_prefs:
                await ltm.store_preference(user_id, pref)

    # LLM-based extraction (slower, more comprehensive)
    try:
        prefs = await extract_preferences_llm(messages)
        for p in prefs:
            await ltm.store_preference(user_id, p)

        facts = await extract_facts_llm(messages)
        for f in facts:
            await ltm.store_fact(user_id, f)
    except Exception as e:
        logger.warning("llm_extraction_failed", error=str(e))
