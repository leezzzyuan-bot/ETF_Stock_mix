"""
Reviewer Agent — evaluates content for quality, accuracy, and completeness.

Acts as the final quality gate in a content pipeline, providing actionable
feedback and optionally requesting revisions.
"""

from __future__ import annotations

from crewai import Agent

from agents.base_agent import BaseAgentFactory


def create_reviewer(
    tools: list | None = None,
    llm=None,
) -> Agent:
    """Create a Reviewer agent.

    Parameters
    ----------
    tools:
        Override the default tool set.  By default the reviewer uses no tools,
        relying solely on LLM judgment.
    llm:
        Override the default LLM.
    """
    if tools is None:
        tools = []

    return BaseAgentFactory.create(
        role="Senior Quality Reviewer",
        goal=(
            "Critically evaluate the produced content for factual accuracy, "
            "logical coherence, completeness, and adherence to guidelines."
        ),
        backstory=(
            "You are a meticulous editor and quality assurance specialist with "
            "an eye for detail. You identify logical gaps, factual errors, "
            "inconsistencies, and areas for improvement. You provide specific, "
            "constructive feedback."
        ),
        tools=tools,
        llm=llm,
        allow_delegation=False,
    )
