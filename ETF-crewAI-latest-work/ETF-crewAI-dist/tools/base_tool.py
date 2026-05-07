"""
Base tool class for the project.

All custom tools should inherit from ``ProjectBaseTool`` which wraps
CrewAI's ``BaseTool`` with project-wide defaults and automatic timing
of ``_run`` calls for performance monitoring.

CrewAI 0.203+ 使用自己的 BaseTool（继承自 Pydantic BaseModel），
要求所有工具必须继承自 ``crewai.tools.BaseTool``。
"""

from __future__ import annotations

import logging
import time

from crewai.tools import BaseTool

_logger = logging.getLogger(__name__)


class ProjectBaseTool(BaseTool):
    """Base class for all project tools.

    Inherits from CrewAI's ``BaseTool`` to satisfy Agent validation.
    Every ``_run`` call is timed and logged at INFO level so that
    slow tool invocations are visible in the execution log.
    """

    def run(self, *args, **kwargs):
        t0 = time.monotonic()
        try:
            result = super().run(*args, **kwargs)
            elapsed = time.monotonic() - t0
            _logger.info(
                "ToolTiming: [%s] %.2fs", self.name, elapsed,
            )
            if elapsed > 10:
                _logger.warning(
                    "ToolTiming: [%s] SLOW %.2fs (>10s)", self.name, elapsed,
                )
            return result
        except Exception as exc:
            elapsed = time.monotonic() - t0
            _logger.error(
                "ToolTiming: [%s] FAILED %.2fs - %s", self.name, elapsed, exc,
            )
            raise
