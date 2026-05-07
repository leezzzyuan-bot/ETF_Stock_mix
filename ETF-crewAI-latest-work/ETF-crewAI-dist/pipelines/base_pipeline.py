"""
Base pipeline class.

A pipeline is a higher-level abstraction over one or more CrewAI crews.
It manages:
  - Shared memory (``MemoryStore``) between crews
  - Input validation and output post-processing
  - Logging and error handling
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Any

from memory import MemoryStore

logger = logging.getLogger(__name__)


class BasePipeline(ABC):
    """Abstract base class for all pipelines.

    Subclasses must implement :meth:`run` which contains the
    orchestration logic.
    """

    def __init__(self, memory: MemoryStore | None = None):
        self.memory = memory or MemoryStore()
        self._results: dict[str, Any] = {}

    # ── Public interface ───────────────────────────────────────
    def execute(self, **inputs: Any) -> dict[str, Any]:
        """Execute the pipeline with the given inputs.

        Returns a dict of named results from each stage.
        """
        logger.info("Pipeline '%s' started with inputs: %s", self.__class__.__name__, list(inputs.keys()))
        self.memory.update(inputs)

        try:
            result = self.run(**inputs)
            self._results.update(result)
            logger.info("Pipeline '%s' completed successfully.", self.__class__.__name__)
            return self._results

        except Exception:
            logger.exception("Pipeline '%s' failed.", self.__class__.__name__)
            raise

    @abstractmethod
    def run(self, **inputs: Any) -> dict[str, Any]:
        """Override this method with the pipeline orchestration logic."""
        ...

    # ── Helpers ────────────────────────────────────────────────
    @property
    def results(self) -> dict[str, Any]:
        """Access results from the last execution."""
        return dict(self._results)
