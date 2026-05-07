"""
Pydantic V1/V2 Compatibility Layer

CrewAI 0.11.2 uses Pydantic V1 models internally, while langchain-core and
the rest of the project use Pydantic V2.  When V1 model instances (e.g.
AgentAction, AgentFinish) are accessed in a V2 context, attribute access can
raise ValidationError or TypeError.

This module provides safe wrappers that never raise on attribute access,
making it safe to pass V1 objects through V2 code paths.

Constraint: CrewAI cannot be upgraded because it requires Python <3.14,
and the runtime is Python 3.14.4.  This compatibility layer is the
practical workaround.
"""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)


def safe_get_attr(obj: Any, attr: str, default: str = "") -> str:
    """Safely retrieve an attribute from a Pydantic V1 model in a V2 context.

    Falls back to ``__dict__`` when direct ``getattr`` raises (e.g. due to
    Pydantic V1/V2 validation mismatch).

    Parameters
    ----------
    obj:
        The object to read from (typically an AgentAction / AgentFinish).
    attr:
        Attribute name (e.g. ``"tool"``, ``"tool_input"``, ``"log"``).
    default:
        Value returned when the attribute cannot be read.

    Returns
    -------
    str
        The attribute value as a string, or *default*.
    """
    try:
        val = getattr(obj, attr, default)
        return str(val) if val is not None else default
    except Exception:
        try:
            d = getattr(obj, "__dict__", {})
            val = d.get(attr, default)
            return str(val) if val is not None else default
        except Exception:
            return default


def safe_model_dict(obj: Any) -> dict:
    """Safely convert a Pydantic V1 model to a dict.

    Tries ``.dict()`` first, then ``.__dict__``, then returns an empty dict.
    """
    try:
        return obj.dict()
    except Exception:
        pass
    try:
        return dict(obj.__dict__)
    except Exception:
        return {}


def is_agent_finish(obj: Any) -> bool:
    """Check whether *obj* is an AgentFinish without importing the class.

    Avoids triggering Pydantic validation that ``isinstance`` might cause.
    """
    try:
        if type(obj).__name__ == "AgentFinish":
            return True
        if hasattr(obj, "return_values"):
            return True
    except Exception:
        pass
    return False


def is_agent_action(obj: Any) -> bool:
    """Check whether *obj* is an AgentAction without importing the class."""
    try:
        if type(obj).__name__ == "AgentAction":
            return True
        if hasattr(obj, "tool") and hasattr(obj, "tool_input"):
            return True
    except Exception:
        pass
    return False


def extract_action_fields(action: Any) -> dict[str, str]:
    """Extract tool, tool_input, and log from an AgentAction safely.

    Returns a dict with keys ``tool``, ``tool_input``, ``log``.
    Missing values default to empty strings.
    """
    tool = safe_get_attr(action, "tool")
    tool_input = safe_get_attr(action, "tool_input")
    log = safe_get_attr(action, "log")

    if not tool or not tool_input:
        try:
            text = str(action)
        except Exception:
            text = ""

        import re
        if not tool:
            m = re.search(r"tool=[\"']([^\"']+)[\"']", text)
            if m:
                tool = m.group(1)
        if not tool_input:
            m = re.search(r"tool_input=[\"']([^\"']+)[\"']", text)
            if m:
                tool_input = m.group(1)

    return {"tool": tool, "tool_input": tool_input, "log": log}


def wrap_step_callback(callback_handler: Any) -> Any:
    """Wrap a step callback so it never crashes on V1/V2 model access.

    The returned callable catches all exceptions and logs them, ensuring
    that callback failures never break the CrewAI execution loop.
    """
    original = callback_handler.__call__ if hasattr(callback_handler, "__call__") else callback_handler

    def safe_callback(*args, **kwargs):
        try:
            return original(*args, **kwargs)
        except Exception as exc:
            logger.error("Step callback suppressed error: %s", exc)
            return None

    return safe_callback
