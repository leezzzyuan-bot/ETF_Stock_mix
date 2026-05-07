"""
Content Pipeline — end-to-end content production pipeline.

Wraps the ContentCrew and adds:
  - Input validation
  - Memory management between runs
  - Output extraction and formatting
"""

from __future__ import annotations

import logging
from typing import Any

from pipelines.base_pipeline import BasePipeline
from crews.content_crew import create_content_crew
from memory import MemoryStore

logger = logging.getLogger(__name__)


class ContentPipeline(BasePipeline):
    """Full content production pipeline: research → write → review."""

    def run(
        self,
        topic: str,
        content_format: str = "article",
        review_criteria: str | None = None,
        process_mode: str = "sequential",
        **_kwargs: Any,
    ) -> dict[str, Any]:
        """Execute the content pipeline.

        Parameters
        ----------
        topic:
            The subject to produce content about.
        content_format:
            Output format (``article``, ``report``, ``blog_post``, ``summary``).
        review_criteria:
            Optional additional review criteria.
        process_mode:
            ``"sequential"`` or ``"hierarchical"``.

        Returns
        -------
        dict
            Keys: ``"research"``, ``"content"``, ``"review"``, ``"final_result"``.
        """
        if not topic or not topic.strip():
            raise ValueError("'topic' is required and cannot be empty.")

        # ── Build crew ─────────────────────────────────────────
        crew = create_content_crew(
            topic=topic,
            content_format=content_format,
            review_criteria=review_criteria,
            process_mode=process_mode,
        )

        # ── Execute ────────────────────────────────────────────
        logger.info("Kicking off ContentCrew for topic: '%s'", topic)
        result = crew.kickoff()

        # CrewAI returns a CrewOutput object when full_output=True
        if hasattr(result, "tasks_output") and result.tasks_output:
            task_outputs = result.tasks_output
            outputs = {
                "research": str(task_outputs[0].raw) if task_outputs[0].raw else str(task_outputs[0]),
                "content": str(task_outputs[1].raw) if len(task_outputs) > 1 and task_outputs[1].raw else (
                    str(task_outputs[1]) if len(task_outputs) > 1 else ""
                ),
                "review": str(task_outputs[2].raw) if len(task_outputs) > 2 and task_outputs[2].raw else (
                    str(task_outputs[2]) if len(task_outputs) > 2 else ""
                ),
                "final_result": str(result),
            }
        else:
            outputs = {"final_result": str(result)}

        # ── Persist to memory ──────────────────────────────────
        self.memory.update(outputs)
        self._results.update(outputs)

        # ── Log token usage if available ───────────────────────
        if hasattr(result, "token_usage"):
            logger.info("Token usage: %s", result.token_usage)

        return outputs
