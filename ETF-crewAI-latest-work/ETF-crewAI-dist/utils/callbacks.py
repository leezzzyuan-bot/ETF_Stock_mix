"""
Custom callbacks for CrewAI execution lifecycle hooks.

CrewAI fires callbacks at various stages (tool calls, task completions, etc.).
Define handlers here and wire them into your crew via the ``callbacks``
parameter.
"""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)


# ── Tool-call callback ─────────────────────────────────────────
def on_tool_call(tool_name: str, input_args: dict[str, Any], output: Any) -> None:
    """Log every tool invocation with its inputs and output summary."""
    output_preview = str(output)[:200] if output else "<empty>"
    logger.info(
        "TOOL_CALL | tool=%s | input=%s | output_preview=%s",
        tool_name,
        input_args,
        output_preview,
    )


# ── Task completion callback ───────────────────────────────────
def on_task_complete(task_name: str, agent_name: str, result: Any) -> None:
    """Log when an agent finishes a task."""
    logger.info(
        "TASK_COMPLETE | task=%s | agent=%s | result_preview=%s",
        task_name,
        agent_name,
        str(result)[:300],
    )


# ── Crew completion callback ───────────────────────────────────
def on_crew_complete(crew_name: str, result: Any) -> None:
    """Log when an entire crew finishes its run."""
    logger.info("CREW_COMPLETE | crew=%s | result_preview=%s", crew_name, str(result)[:500])
