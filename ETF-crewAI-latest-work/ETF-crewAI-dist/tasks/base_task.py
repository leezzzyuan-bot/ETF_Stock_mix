"""
Base task factory.

Provides a standardised way to create CrewAI ``Task`` instances with
project-wide output defaults (output file path, output format, etc.).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from crewai import Task
from config import OUTPUT_DIR


class BaseTaskFactory:
    """Factory that applies project defaults to every task."""

    @classmethod
    def create(
        cls,
        description: str,
        expected_output: str,
        agent: Any = None,
        tools: list[Any] | None = None,
        output_file: str | None = None,
        async_execution: bool = False,
        context: list[Task] | None = None,
        callback: Any = None,
        **kwargs,
    ) -> Task:
        """Create a ``Task`` with project defaults applied.

        Parameters
        ----------
        description:
            Detailed description of what the task should accomplish.
        expected_output:
            Description of the expected output format and content.
        agent:
            The agent responsible for this task.
        tools:
            Task-specific tool overrides (agent tools are used if None).
        output_file:
            Relative path under the output directory for saving results.
            If provided, CrewAI will write the task result to this file.
        async_execution:
            Whether this task should run asynchronously.
        context:
            List of upstream tasks whose output feeds into this task.
        callback:
            Optional callback function invoked on task completion.
        **kwargs:
            Additional keyword arguments forwarded to ``Task()``.
        """
        resolved_output_file = None
        if output_file:
            output_path = Path(output_file)
            if output_path.is_absolute():
                output_path = Path(output_path.name)
            resolved_output_file = str(Path("output") / output_path)

        return Task(
            description=description,
            expected_output=expected_output,
            agent=agent,
            tools=list(tools) if tools else [],
            output_file=resolved_output_file,
            async_execution=async_execution,
            context=context,
            callback=callback,
            **kwargs,
        )
