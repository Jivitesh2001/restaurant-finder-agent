"""Chain factories: build LLM chains for each role in the pipeline."""

import json
import re

from langchain_core.messages import SystemMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_openai import ChatOpenAI

from agent.chains.models import ModelType, get_model
from agent.prompts.loader import load_prompt


def _extract_json(text: str, default: dict | list | None = None) -> dict | list:
    """Defensively extract JSON from possibly messy 0.5B model output.

    Tries (in order):
    1. Direct json.loads
    2. Regex for first {...} block
    3. Markdown code fence extraction
    4. Fallback to default
    """
    if default is None:
        default = {}

    text = text.strip()

    # 1. Direct parse
    try:
        return json.loads(text)
    except (json.JSONDecodeError, TypeError):
        pass

    # 2. Regex: first JSON object
    match = re.search(r"\{[^{}]*\}", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group())
        except json.JSONDecodeError:
            pass

    # 3. Markdown code fence
    fence_match = re.search(r"```(?:json)?\s*\n?(.*?)\n?```", text, re.DOTALL)
    if fence_match:
        try:
            return json.loads(fence_match.group(1).strip())
        except json.JSONDecodeError:
            pass

    # 4. Try extracting JSON array
    arr_match = re.search(r"\[.*\]", text, re.DOTALL)
    if arr_match:
        try:
            return json.loads(arr_match.group())
        except json.JSONDecodeError:
            pass

    return default


def get_router_chain() -> tuple[ChatOpenAI, ChatPromptTemplate]:
    """Router chain: classifies user intent. Runs on CPU (0.5B model)."""
    model = get_model(ModelType.ROUTER)
    template = load_prompt("router")
    prompt = ChatPromptTemplate.from_messages([
        SystemMessage(content=template),
        MessagesPlaceholder(variable_name="messages"),
    ])
    return model, prompt


def get_simple_chain() -> tuple[ChatOpenAI, ChatPromptTemplate]:
    """Simple response chain: handles greetings/off-topic. Runs on CPU."""
    model = get_model(ModelType.SIMPLE)
    template = load_prompt("simple")
    prompt = ChatPromptTemplate.from_messages([
        SystemMessage(content=template),
        MessagesPlaceholder(variable_name="messages"),
    ])
    return model, prompt


def get_orchestrator_chain(tools: list) -> tuple[ChatOpenAI, ChatPromptTemplate]:
    """Orchestrator chain: ReAct agent with tools. Runs on GPU (3B model).

    Only this chain binds tools — the GPU model has tool calling enabled.
    """
    model = get_model(ModelType.ORCHESTRATOR)
    model_with_tools = model.bind_tools(tools)
    template = load_prompt("orchestrator")
    prompt = ChatPromptTemplate.from_messages([
        SystemMessage(content=template),
        MessagesPlaceholder(variable_name="messages"),
    ])
    return model_with_tools, prompt


def get_extraction_chain() -> tuple[ChatOpenAI, ChatPromptTemplate]:
    """Extraction chain: structured data extraction. Runs on CPU, temp=0.1."""
    model = get_model(ModelType.EXTRACTION)
    template = load_prompt("extraction")
    prompt = ChatPromptTemplate.from_messages([
        SystemMessage(content=template),
        MessagesPlaceholder(variable_name="messages"),
    ])
    return model, prompt


# Export the defensive parser for use by tools and memory
extract_json = _extract_json
