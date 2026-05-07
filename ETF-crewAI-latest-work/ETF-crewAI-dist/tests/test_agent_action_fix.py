"""Tests for AgentAction validation error fixes.

Covers:
1. ToolCallParser - enhanced parsing with fuzzy matching
2. StepCallbackHandler - safe AgentAction attribute access
3. BaseAgentFactory - fallback agent creation
4. Pydantic V1/V2 compatibility handling
"""

import queue
import re
from unittest.mock import MagicMock, patch

import pytest

from agents.base_agent import BaseAgentFactory, ToolCallParser
from backend.core.crew_runner import StepCallbackHandler


# ── ToolCallParser Tests ──────────────────────────────────────────


class TestToolCallParser:
    """Test suite for the enhanced ToolCallParser."""

    def test_standard_react_format(self):
        text = "Thought: I need to search\nAction: hybrid_search\nAction Input: 513180 ETF"
        result = ToolCallParser.parse_tool_call(text)
        assert result is not None
        assert result["tool"] == "hybrid_search"
        assert result["input"] == "513180 ETF"
        assert result["thought"] == "I need to search"

    def test_chinese_thought_format(self):
        text = "思考：需要搜索\nAction: hybrid_search\nAction Input: 513180"
        result = ToolCallParser.parse_tool_call(text)
        assert result is not None
        assert result["tool"] == "hybrid_search"
        assert result["input"] == "513180"

    def test_action_without_input_returns_tool(self):
        text = "Thought: search\nAction: hybrid_search"
        result = ToolCallParser.parse_tool_call(text)
        assert result is not None
        assert result["tool"] == "hybrid_search"
        assert result["input"] == ""

    def test_no_action_falls_back_to_fuzzy(self):
        text = "I will use the macro_data tool to get CPI data"
        result = ToolCallParser.parse_tool_call(text)
        assert result is not None
        assert result["tool"] == "macro_data"

    def test_fuzzy_match_etf_data(self):
        text = "Let me call etf_data for 513180"
        result = ToolCallParser.parse_tool_call(text)
        assert result is not None
        assert result["tool"] == "etf_data"

    def test_fuzzy_match_super_search(self):
        text = "Using super_search to find information"
        result = ToolCallParser.parse_tool_call(text)
        assert result is not None
        assert result["tool"] == "super_search"

    def test_no_match_returns_none(self):
        text = "I think the market is going up."
        result = ToolCallParser.parse_tool_call(text)
        assert result is None

    def test_numbered_action_format(self):
        text = "Action 1: hybrid_search\nAction Input 1: 513180"
        result = ToolCallParser.parse_tool_call(text)
        assert result is not None
        assert result["tool"] == "hybrid_search"

    def test_quoted_tool_name(self):
        text = 'Action: "hybrid_search"\nAction Input: "513180"'
        result = ToolCallParser.parse_tool_call(text)
        assert result is not None
        assert result["tool"] == "hybrid_search"
        assert result["input"] == "513180"

    def test_validate_tool_call_valid(self):
        mock_tool = MagicMock()
        mock_tool.name = "hybrid_search"
        tool_call = {"tool": "hybrid_search", "input": "513180"}
        assert ToolCallParser.validate_tool_call(tool_call, [mock_tool]) is True

    def test_validate_tool_call_invalid(self):
        mock_tool = MagicMock()
        mock_tool.name = "hybrid_search"
        tool_call = {"tool": "unknown_tool", "input": "513180"}
        assert ToolCallParser.validate_tool_call(tool_call, [mock_tool]) is False

    def test_validate_tool_call_missing_keys(self):
        mock_tool = MagicMock()
        mock_tool.name = "hybrid_search"
        assert ToolCallParser.validate_tool_call({}, [mock_tool]) is False
        assert ToolCallParser.validate_tool_call(None, [mock_tool]) is False

    def test_fix_tool_call_with_parsed_result(self):
        text = "Thought: search\nAction: hybrid_search\nAction Input: 513180"
        mock_tool = MagicMock()
        mock_tool.name = "hybrid_search"
        result = ToolCallParser.fix_tool_call(text, [mock_tool])
        assert "Action: hybrid_search" in result
        assert "Action Input: 513180" in result

    def test_fix_tool_call_fuzzy_match(self):
        text = "I will use hybrid_search to find 513180"
        mock_tool = MagicMock()
        mock_tool.name = "hybrid_search"
        result = ToolCallParser.fix_tool_call(text, [mock_tool])
        assert "Action: hybrid_search" in result

    def test_fix_tool_call_no_match(self):
        text = "The market is bullish."
        mock_tool = MagicMock()
        mock_tool.name = "hybrid_search"
        result = ToolCallParser.fix_tool_call(text, [mock_tool])
        assert result == text

    def test_fuzzy_match_with_parenthesized_input(self):
        text = "Call etf_data(513180) for data"
        result = ToolCallParser.parse_tool_call(text)
        assert result is not None
        assert result["tool"] == "etf_data"
        assert "513180" in result["input"]

    def test_empty_string_returns_none(self):
        result = ToolCallParser.parse_tool_call("")
        assert result is None


# ── StepCallbackHandler Tests ──────────────────────────────────────


class TestStepCallbackHandler:
    """Test suite for the enhanced StepCallbackHandler with Pydantic V1/V2 safety."""

    def setup_method(self):
        self.output_queue = queue.Queue()
        self.handler = StepCallbackHandler(self.output_queue, "test_task_001")

    def test_callback_with_none(self):
        self.handler(None)
        assert self.handler.step_count == 1

    def test_callback_with_empty_list(self):
        self.handler([])
        assert self.handler.step_count == 1

    def test_callback_with_agent_action_tuple(self):
        from langchain_core.agents import AgentAction

        action = AgentAction(
            tool="hybrid_search",
            tool_input="513180",
            log="Action: hybrid_search\nAction Input: 513180",
        )
        observation = "搜索结果..."
        self.handler([(action, observation)])
        assert self.handler.step_count == 1
        assert not self.output_queue.empty()

    def test_callback_with_agent_finish(self):
        from langchain_core.agents import AgentFinish

        finish = AgentFinish(
            return_values={"output": "最终答案"}, log="Final Answer: xxx"
        )
        self.handler(finish)
        assert self.handler.step_count == 1

    def test_safe_get_attr_normal(self):
        from compat.pydantic_compat import safe_get_attr

        class Obj:
            tool = "hybrid_search"

        result = safe_get_attr(Obj(), "tool")
        assert result == "hybrid_search"

    def test_safe_get_attr_missing(self):
        from compat.pydantic_compat import safe_get_attr

        class Obj:
            pass

        result = safe_get_attr(Obj(), "tool", "default")
        assert result == "default"

    def test_safe_get_attr_exception_fallback(self):
        from compat.pydantic_compat import safe_get_attr

        class BadObj:
            @property
            def tool(self):
                raise RuntimeError("Pydantic V1/V2 error")

        bad = BadObj()
        bad.__dict__["tool"] = "fallback"
        result = safe_get_attr(bad, "tool", "")
        assert result == "fallback"

    def test_is_agent_finish_true(self):
        from compat.pydantic_compat import is_agent_finish
        from langchain_core.agents import AgentFinish

        finish = AgentFinish(return_values={"output": "x"}, log="x")
        assert is_agent_finish(finish) is True

    def test_is_agent_finish_false(self):
        from compat.pydantic_compat import is_agent_finish
        from langchain_core.agents import AgentAction

        action = AgentAction(tool="t", tool_input="i", log="l")
        assert is_agent_finish(action) is False

    def test_is_agent_finish_list(self):
        from compat.pydantic_compat import is_agent_finish

        assert is_agent_finish([]) is False

    def test_extract_action_info_with_tool_and_input(self):
        from langchain_core.agents import AgentAction

        action = AgentAction(
            tool="hybrid_search", tool_input="513180", log="test"
        )
        result = self.handler._extract_action_info(action)
        assert "hybrid_search" in result
        assert "513180" in result

    def test_extract_action_info_with_only_tool(self):
        from langchain_core.agents import AgentAction

        action = AgentAction(tool="hybrid_search", tool_input="", log="test")
        result = self.handler._extract_action_info(action)
        assert "hybrid_search" in result

    def test_extract_action_info_from_log(self):
        from langchain_core.agents import AgentAction

        action = AgentAction(
            tool="",
            tool_input="",
            log="Thought: analyzing\nAction: macro_data\nAction Input: cpi",
        )
        result = self.handler._extract_action_info(action)
        assert "macro_data" in result

    def test_extract_action_info_truncates_long_input(self):
        from langchain_core.agents import AgentAction

        long_input = "x" * 100
        action = AgentAction(tool="test_tool", tool_input=long_input, log="test")
        result = self.handler._extract_action_info(action)
        assert "..." in result

    def test_safe_extract_step_info_none(self):
        result = self.handler._safe_extract_step_info(None)
        assert "执行步骤" in result

    def test_safe_extract_step_info_list_of_tuples(self):
        from langchain_core.agents import AgentAction

        action = AgentAction(
            tool="etf_data", tool_input="513180", log="test"
        )
        result = self.handler._safe_extract_step_info([(action, "obs")])
        assert "etf_data" in result

    def test_safe_extract_agent_role_from_list(self):
        from langchain_core.agents import AgentAction

        action = AgentAction(
            tool="test", tool_input="test", log="test"
        )
        result = self.handler._safe_extract_agent_role([(action, "obs")])
        assert result == "Agent"

    def test_callback_does_not_crash_on_bad_object(self):
        class BadStepInfo:
            def __str__(self):
                raise RuntimeError("Cannot stringify")

            def __getattr__(self, name):
                raise RuntimeError("Pydantic V1/V2 validation error")

        self.handler(BadStepInfo())
        assert self.handler.step_count == 1


# ── Pydantic V1/V2 Compatibility Tests ────────────────────────────


class TestPydanticCompat:
    """Test suite for Pydantic V1/V2 compatibility handling."""

    def test_agent_action_creation(self):
        from langchain_core.agents import AgentAction

        action = AgentAction(
            tool="hybrid_search", tool_input="513180", log="test"
        )
        assert action.tool == "hybrid_search"
        assert action.tool_input == "513180"

    def test_agent_action_dict_serialization(self):
        from langchain_core.agents import AgentAction

        action = AgentAction(
            tool="hybrid_search", tool_input="513180", log="test"
        )
        d = action.dict()
        assert d["tool"] == "hybrid_search"
        assert d["tool_input"] == "513180"

    def test_agent_action_rebuild_from_dict(self):
        from langchain_core.agents import AgentAction

        action = AgentAction(
            tool="hybrid_search", tool_input="513180", log="test"
        )
        d = action.dict()
        rebuilt = AgentAction(**d)
        assert rebuilt.tool == "hybrid_search"

    def test_agent_finish_creation(self):
        from langchain_core.agents import AgentFinish

        finish = AgentFinish(
            return_values={"output": "result"}, log="Final Answer: result"
        )
        assert finish.return_values["output"] == "result"

    def test_agent_step_creation(self):
        from langchain_core.agents import AgentAction, AgentStep

        action = AgentAction(
            tool="hybrid_search", tool_input="513180", log="test"
        )
        step = AgentStep(action=action, observation="result")
        assert step.action.tool == "hybrid_search"
        assert step.observation == "result"

    def test_v1_v2_mixing_in_pydantic_v2_model_works(self):
        """CrewAI 0.203.2+ with Pydantic V2 handles AgentAction in BaseModel natively."""
        from langchain_core.agents import AgentAction
        from pydantic import BaseModel

        action = AgentAction(
            tool="hybrid_search", tool_input="513180", log="test"
        )

        class Container(BaseModel):
            action: AgentAction

        container = Container(action=action)
        assert container.action.tool == "hybrid_search"
