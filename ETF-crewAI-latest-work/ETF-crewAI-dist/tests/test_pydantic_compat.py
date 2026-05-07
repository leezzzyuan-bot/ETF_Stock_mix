"""
Tests for the Pydantic V1/V2 compatibility layer (compat.pydantic_compat).
"""

from __future__ import annotations

import pytest

from compat.pydantic_compat import (
    safe_get_attr,
    safe_model_dict,
    is_agent_finish,
    is_agent_action,
    extract_action_fields,
    wrap_step_callback,
)


class _FakeAction:
    def __init__(self, tool="hybrid_search", tool_input="test query", log="log text"):
        self.tool = tool
        self.tool_input = tool_input
        self.log = log


class _FakeFinish:
    def __init__(self, return_values=None):
        self.return_values = return_values or {"output": "done"}


class _BrokenModel:
    """Simulates a Pydantic V1 model that raises on getattr."""

    def __getattr__(self, name):
        raise RuntimeError("Pydantic validation error")

    @property
    def __dict__(self):
        raise RuntimeError("No dict either")


class TestSafeGetAttr:
    def test_normal_attribute(self):
        obj = _FakeAction()
        assert safe_get_attr(obj, "tool") == "hybrid_search"

    def test_missing_attribute_returns_default(self):
        obj = _FakeAction()
        assert safe_get_attr(obj, "nonexistent", "fallback") == "fallback"

    def test_broken_model_falls_back_to_dict(self):
        obj = _BrokenModel()
        assert safe_get_attr(obj, "anything", "default") == "default"

    def test_none_attribute_returns_default(self):
        class Obj:
            tool = None
        assert safe_get_attr(Obj(), "tool", "missing") == "missing"


class TestSafeModelDict:
    def test_normal_dict(self):
        obj = _FakeAction()
        d = safe_model_dict(obj)
        assert isinstance(d, dict)
        assert "tool" in d

    def test_broken_model_returns_empty(self):
        obj = _BrokenModel()
        d = safe_model_dict(obj)
        assert d == {}


class TestIsAgentFinish:
    def test_finish_object(self):
        assert is_agent_finish(_FakeFinish()) is True

    def test_action_object(self):
        assert is_agent_finish(_FakeAction()) is False

    def test_broken_model(self):
        assert is_agent_finish(_BrokenModel()) is False

    def test_type_name_match(self):
        class AgentFinish:
            pass
        assert is_agent_finish(AgentFinish()) is True


class TestIsAgentAction:
    def test_action_object(self):
        assert is_agent_action(_FakeAction()) is True

    def test_finish_object(self):
        assert is_agent_action(_FakeFinish()) is False

    def test_type_name_match(self):
        class AgentAction:
            pass
        assert is_agent_action(AgentAction()) is True


class TestExtractActionFields:
    def test_normal_action(self):
        action = _FakeAction(tool="macro_data", tool_input="cpi", log="calling macro")
        fields = extract_action_fields(action)
        assert fields["tool"] == "macro_data"
        assert fields["tool_input"] == "cpi"
        assert fields["log"] == "calling macro"

    def test_broken_action_falls_back_to_regex(self):
        class BrokenAction:
            def __getattr__(self, name):
                raise RuntimeError("broken")

            def __str__(self):
                return "tool='search' tool_input='gdp data'"

        fields = extract_action_fields(BrokenAction())
        assert fields["tool"] == "search"
        assert fields["tool_input"] == "gdp data"


class TestWrapStepCallback:
    def test_callback_success(self):
        results = []
        cb = wrap_step_callback(lambda x: results.append(x))
        cb("hello")
        assert results == ["hello"]

    def test_callback_exception_suppressed(self):
        def bad_cb(x):
            raise ValueError("boom")

        safe_cb = wrap_step_callback(bad_cb)
        result = safe_cb("test")
        assert result is None
