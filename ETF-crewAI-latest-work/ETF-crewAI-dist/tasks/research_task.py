"""
Research task — gathers information on a given topic.

This is typically the first task in a content pipeline.  Its output
is consumed by downstream tasks (writing, reviewing).
"""

from __future__ import annotations

from crewai import Task

from tasks.base_task import BaseTaskFactory


def create_research_task(
    topic: str,
    agent=None,
    context: list[Task] | None = None,
) -> Task:
    """Create a research task.

    Parameters
    ----------
    topic:
        The subject to research.
    agent:
        The agent (e.g. Researcher) that will execute this task.
    context:
        Upstream tasks whose output provides context.
    """
    return BaseTaskFactory.create(
        description=(
            f"Conduct comprehensive research on the following topic:\n\n"
            f"**{topic}**\n\n"
            "Your research should cover:\n"
            "1. Key concepts and definitions\n"
            "2. Current state of the art / latest developments\n"
            "3. Main arguments or perspectives from different sources\n"
            "4. Data points, statistics, or notable examples\n"
            "5. Identified gaps or open questions\n\n"
            "Use the web search tool to find up-to-date information. "
            "Organise your findings in a structured format with clear sections."
        ),
        expected_output=(
            "A structured research report with clearly labeled sections covering "
            "key concepts, current developments, perspectives, supporting data, "
            "and open questions. Include source references for all claims."
        ),
        agent=agent,
        output_file="research_output.md",
        context=context,
    )
