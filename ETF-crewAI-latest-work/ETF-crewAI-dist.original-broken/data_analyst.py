"""
Data Analyst Agent — extracts insights and statistics from research data.

This agent processes the research output and extracts key data points,
statistics, and analytical insights that can inform content creation.
Typically positioned after the Researcher in a content pipeline and
before the Writer.
"""

from __future__ import annotations

from crewai import Agent

from agents.base_agent import BaseAgentFactory
from tools.file_tool import FileReadTool


def create_data_analyst(
    tools: list | None = None,
    llm=None,
) -> Agent:
    """Create a Data Analyst agent.

    Parameters
    ----------
    tools:
        Override the default tool set. Defaults to ``[FileReadTool]``.
    llm:
        Override the default LLM.
    """
    if tools is None:
        tools = [FileReadTool()]

    return BaseAgentFactory.create(
        role="Senior Data Analyst",
        goal=(
            "Extract, interpret, and synthesise key data insights, statistics, "
            "and trends from research findings to provide a solid analytical "
            "foundation for content creation."
        ),
        backstory=(
            "You are a senior data analyst with strong quantitative reasoning "
            "skills and experience in transforming complex datasets into clear, "
            "actionable insights. You excel at identifying patterns, detecting "
            "outliers, and presenting data in ways that support decision-making. "
            "You always verify data sources and acknowledge limitations."
        ),
        tools=tools,
        llm=llm,
        allow_delegation=False,
    )