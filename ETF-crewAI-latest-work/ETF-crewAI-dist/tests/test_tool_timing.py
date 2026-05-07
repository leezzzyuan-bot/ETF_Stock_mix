"""
Tests for the tool timing functionality in ProjectBaseTool.
"""

from __future__ import annotations

import logging
import time

import pytest

from tools.base_tool import ProjectBaseTool


class _FastTool(ProjectBaseTool):
    name: str = "fast_tool"
    description: str = "A fast test tool"

    def _run(self, query: str = "") -> str:
        return f"result: {query}"


class _SlowTool(ProjectBaseTool):
    name: str = "slow_tool"
    description: str = "A slow test tool"

    def _run(self, query: str = "") -> str:
        time.sleep(0.2)
        return f"slow result: {query}"


class _FailingTool(ProjectBaseTool):
    name: str = "failing_tool"
    description: str = "A tool that always fails"

    def _run(self, query: str = "") -> str:
        raise RuntimeError("tool failure")


class TestProjectBaseToolTiming:
    def test_fast_tool_logs_timing(self, caplog):
        tool = _FastTool()
        with caplog.at_level(logging.INFO, logger="tools.base_tool"):
            result = tool.run("test")
        assert result == "result: test"
        assert any("ToolTiming" in r.message for r in caplog.records)
        assert any("[fast_tool]" in r.message for r in caplog.records)

    def test_slow_tool_logs_timing(self, caplog):
        tool = _SlowTool()
        with caplog.at_level(logging.INFO, logger="tools.base_tool"):
            result = tool.run("test")
        assert result == "slow result: test"
        assert any("ToolTiming" in r.message for r in caplog.records)
        assert any("[slow_tool]" in r.message for r in caplog.records)

    def test_failing_tool_logs_error(self, caplog):
        tool = _FailingTool()
        with caplog.at_level(logging.ERROR, logger="tools.base_tool"):
            with pytest.raises(RuntimeError, match="tool failure"):
                tool.run("test")
        assert any("FAILED" in r.message for r in caplog.records)
