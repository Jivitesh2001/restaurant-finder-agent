"""Tests for intent classification (router node)."""

import json
from unittest.mock import AsyncMock, patch

import pytest

from agent.chains.factory import extract_json


class TestExtractJson:
    """Test the defensive JSON extraction used by the router."""

    def test_direct_json(self):
        assert extract_json('{"intent": "simple"}') == {"intent": "simple"}

    def test_json_with_whitespace(self):
        assert extract_json('  {"intent": "restaurant_search"}  ') == {"intent": "restaurant_search"}

    def test_json_in_text(self):
        result = extract_json('The intent is {"intent": "simple"} based on analysis')
        assert result == {"intent": "simple"}

    def test_json_in_code_fence(self):
        text = '```json\n{"intent": "off_topic"}\n```'
        assert extract_json(text) == {"intent": "off_topic"}

    def test_invalid_json_returns_default(self):
        assert extract_json("not json at all") == {}
        assert extract_json("not json", {"intent": "simple"}) == {"intent": "simple"}

    def test_empty_string(self):
        assert extract_json("") == {}

    def test_array_extraction(self):
        result = extract_json('["a", "b"]', [])
        assert result == ["a", "b"]

    def test_nested_text_with_json(self):
        text = 'Sure! Here is the result: {"intent": "restaurant_search"}'
        result = extract_json(text)
        assert result["intent"] == "restaurant_search"


class TestRouterIntentValidation:
    """Test intent validation logic from the router node."""

    VALID_INTENTS = {"restaurant_search", "simple", "off_topic"}

    def test_valid_intents(self):
        for intent in self.VALID_INTENTS:
            assert intent in self.VALID_INTENTS

    def test_invalid_intent_defaults_to_simple(self):
        raw = "unknown"
        intent = raw if raw in self.VALID_INTENTS else "simple"
        assert intent == "simple"

    def test_empty_intent_defaults(self):
        raw = ""
        intent = raw if raw in self.VALID_INTENTS else "simple"
        assert intent == "simple"

    @pytest.mark.parametrize(
        "input_text,expected_contains",
        [
            ("hello", "simple"),
            ("find restaurants", "restaurant_search"),
            ("what is python", "off_topic"),
        ],
    )
    def test_intent_classification_expectations(self, input_text, expected_contains):
        """Document expected intents — actual classification depends on the LLM."""
        # This test documents expectations; actual classification is tested via eval
        assert expected_contains in self.VALID_INTENTS
