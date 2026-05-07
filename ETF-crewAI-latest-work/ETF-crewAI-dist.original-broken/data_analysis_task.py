"""
Data Analysis task — extracts key data insights from research output.

This task processes the research findings and extracts statistics,
trends, and analytical insights that will inform the writing phase.
Typically positioned after the research task and before the writing task.
"""

from __future__ import annotations

from crewai import Task

from tasks.base_task import BaseTaskFactory


def create_data_analysis_task(
    topic: str,
    agent=None,
    context: list[Task] | None = None,
) -> Task:
    """Create a data analysis task.

    Parameters
    ----------
    topic:
        The subject being researched.
    agent:
        The agent (e.g. DataAnalyst) that will execute this task.
    context:
        Upstream tasks (typically the research task) whose output provides context.
    """
    return BaseTaskFactory.create(
        description=(
            f"Analyse the research findings on the topic: **{topic}**\n\n"
            "Your task is to:\n"
            "1. Identify all numerical data, statistics, and quantitative claims\n"
            "2. Extract key trends, patterns, and correlations\n"
            "3. Highlight significant data points and notable figures\n"
            "4. Note any data limitations, confidence levels, or sources\n"
            "5. Summarise implications of the data for the topic\n\n"
            "Present your analysis in a structured format with clear sections:\n"
            "- Key Statistics & Figures\n"
            "- Trends & Patterns\n"
            "- Data Sources & Reliability\n"
            "- Analytical Insights & Implications"
        ),
        expected_output=(
            "A structured data analysis report containing key statistics, "
            "identified trends, data source quality assessment, and actionable "
            "analytical insights formatted for use in content creation."
        ),
        agent=agent,
        output_file="data_analysis_output.md",
        context=context,
    )