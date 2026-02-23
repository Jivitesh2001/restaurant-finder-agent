"""Tests for search tool JSON format and error handling."""

import json
from unittest.mock import MagicMock, patch

import pytest


class TestRestaurantDataTool:
    """Test restaurant_data_tool output format."""

    @patch("agent.tools.search.DDGS")
    def test_successful_search_returns_json(self, mock_ddgs_cls):
        """Search results should be valid JSON with required keys."""
        mock_ddgs = MagicMock()
        mock_ddgs.__enter__ = MagicMock(return_value=mock_ddgs)
        mock_ddgs.__exit__ = MagicMock(return_value=False)
        mock_ddgs.text.return_value = [
            {"title": "Pizza Place", "body": "Great pizza", "href": "https://example.com"},
        ]
        mock_ddgs_cls.return_value = mock_ddgs

        from agent.tools.search import restaurant_data_tool

        result = restaurant_data_tool.invoke({"query": "pizza", "location": "Delhi"})
        data = json.loads(result)

        assert data["status"] == "success"
        assert data["count"] == 1
        assert "restaurants" in data
        assert data["restaurants"][0]["title"] == "Pizza Place"

    @patch("agent.tools.search.DDGS")
    def test_no_results(self, mock_ddgs_cls):
        """Empty results should return no_results status."""
        mock_ddgs = MagicMock()
        mock_ddgs.__enter__ = MagicMock(return_value=mock_ddgs)
        mock_ddgs.__exit__ = MagicMock(return_value=False)
        mock_ddgs.text.return_value = []
        mock_ddgs_cls.return_value = mock_ddgs

        from agent.tools.search import restaurant_data_tool

        result = restaurant_data_tool.invoke({"query": "xyz123", "location": "nowhere"})
        data = json.loads(result)

        assert data["status"] == "no_results"
        assert data["count"] == 0

    @patch("agent.tools.search.DDGS")
    def test_error_returns_json(self, mock_ddgs_cls):
        """Errors should still return valid JSON."""
        mock_ddgs_cls.side_effect = RuntimeError("Network error")

        from agent.tools.search import restaurant_data_tool

        result = restaurant_data_tool.invoke({"query": "pizza", "location": "Delhi"})
        data = json.loads(result)

        assert data["status"] == "error"
        assert "message" in data
