"""
Base crew factory.

Applies project-wide defaults when constructing a ``Crew`` instance.
Every concrete crew should use this factory to ensure consistent
configuration across the project.
"""

from __future__ import annotations

from typing import Any, Callable, Sequence, Union

from crewai import Agent, Crew, Process, Task

from config import get_settings


class BaseCrewFactory:
    """Factory that applies project defaults to every crew."""

    _settings = get_settings()

    @classmethod
    def create(
        cls,
        name: str,
        agents: Sequence[Agent],
        tasks: Sequence[Task],
        process: Process = Process.sequential,
        verbose: bool | None = None,
        max_rpm: int | None = None,
        memory: bool = True,
        full_output: bool = True,
        handle_parsing_errors: Union[bool, str, Callable] = "Check your output and make sure it conforms to the expected format. Use 'Action: tool_name' and 'Action Input: tool_input' format.",
        **kwargs,
    ) -> Crew:
        """Create a ``Crew`` with project defaults.

        Parameters
        ----------
        name:
            Human-readable crew name (used in logging and callbacks).
        agents:
            Ordered list of agents participating in this crew.
        tasks:
            Ordered list of tasks for the crew to execute.
        process:
            ``Process.sequential`` (default) or ``Process.hierarchical``.
        verbose:
            Override the project verbose setting.
        max_rpm:
            Global RPM limit for the crew.
        memory:
            Enable CrewAI's built-in memory (short-term + long-term).
        full_output:
            If True, ``crew.kickoff()`` returns a ``CrewOutput`` with
            token usage and raw outputs; otherwise returns the final
            result string.
        handle_parsing_errors:
            Handle parsing errors gracefully. When True, the agent will be
            asked to reformat its output if it fails to parse. When a string,
            it should be the error message to send back to the agent. When a
            callable, it should take an OutputParserException and return a string.
        **kwargs:
            Additional keyword arguments forwarded to ``Crew()``.
        """
        resolved_verbose = verbose if verbose is not None else cls._settings.verbose

        return Crew(
            name=name,
            agents=list(agents),
            tasks=list(tasks),
            process=process,
            verbose=resolved_verbose,
            max_rpm=max_rpm,
            memory=memory,
            full_output=full_output,
            handle_parsing_errors=handle_parsing_errors,
            output_log_file="crew_execution.log",  # 强制记录执行日志，用于复盘溯源
            **kwargs,
        )
