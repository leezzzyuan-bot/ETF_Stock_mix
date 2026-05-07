"""
Integration tests for search tool failover order.

Verifies that Serper is attempted first when an API key is available,
and DuckDuckGo is used as a fallback.
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from tools.search_tool import HybridSearchTool
from tools.super_search_tool import SuperSearchTool


class TestHybridSearchFailoverOrder:
    @patch.object(HybridSearchTool, "_try_serper")
    @patch.object(HybridSearchTool, "_try_duckduckgo")
    def test_serper_tried_first(self, mock_ddg, mock_serper):
        mock_serper.return_value = "serper result"
        tool = HybridSearchTool()
        result = tool._run("test query")
        assert "serper result" in result
        mock_serper.assert_called_once()
        mock_ddg.assert_not_called()

    @patch.object(HybridSearchTool, "_try_serper")
    @patch.object(HybridSearchTool, "_try_duckduckgo")
    def test_duckduckgo_fallback(self, mock_ddg, mock_serper):
        mock_serper.return_value = None
        mock_ddg.return_value = "ddg result"
        tool = HybridSearchTool()
        result = tool._run("test query")
        assert "ddg result" in result
        mock_serper.assert_called_once()
        mock_ddg.assert_called_once()

    @patch.object(HybridSearchTool, "_try_serper")
    @patch.object(HybridSearchTool, "_try_duckduckgo")
    def test_serper_retry_on_both_fail(self, mock_ddg, mock_serper):
        mock_serper.side_effect = [None, "serper retry result"]
        mock_ddg.return_value = None
        tool = HybridSearchTool()
        result = tool._run("test query")
        assert "serper retry result" in result
        assert mock_serper.call_count == 2


class TestSuperSearchFailoverOrder:
    @patch("tools.super_search_tool.get_cache_manager")
    @patch.object(SuperSearchTool, "_serper_search")
    @patch.object(SuperSearchTool, "_duckduckgo_search")
    def test_serper_tried_first(self, mock_ddg, mock_serper, mock_cache):
        mock_cache_inst = MagicMock()
        mock_cache_inst.get_search_cache.return_value = None
        mock_cache_inst.set_search_cache.return_value = True
        mock_cache.return_value = mock_cache_inst
        mock_serper.return_value = "serper result"
        tool = SuperSearchTool()
        result = tool._run("test query")
        assert "Serper" in result
        mock_serper.assert_called_once()
        mock_ddg.assert_not_called()

    @patch("tools.super_search_tool.get_cache_manager")
    @patch.object(SuperSearchTool, "_serper_search")
    @patch.object(SuperSearchTool, "_duckduckgo_search")
    def test_duckduckgo_fallback(self, mock_ddg, mock_serper, mock_cache):
        mock_cache_inst = MagicMock()
        mock_cache_inst.get_search_cache.return_value = None
        mock_cache_inst.set_search_cache.return_value = True
        mock_cache.return_value = mock_cache_inst
        mock_serper.return_value = None
        mock_ddg.return_value = "ddg result"
        tool = SuperSearchTool()
        result = tool._run("test query")
        assert "DuckDuckGo" in result
        mock_serper.assert_called_once()
        mock_ddg.assert_called_once()
