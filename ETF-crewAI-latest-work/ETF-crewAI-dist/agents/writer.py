"""
Writer Agent — transforms research and outlines into polished content.

Typically sits after the Researcher in a content pipeline and before
the Reviewer.
"""

from __future__ import annotations

from crewai import Agent

from agents.base_agent import BaseAgentFactory
from tools.file_tool import FileWriteTool


def create_writer(
    tools: list | None = None,
    llm=None,
) -> Agent:
    """Create a Writer agent.

    Parameters
    ----------
    tools:
        Override the default tool set.
    llm:
        Override the default LLM.
    """
    if tools is None:
        tools = [FileWriteTool()]

    return BaseAgentFactory.create(
        role="Senior Content Writer",
        goal=(
            "Produce clear, engaging, and well-structured content based on "
            "the research findings and outlines provided."
        ),
        backstory=(
            "You are a seasoned content writer who excels at turning complex "
            "research into accessible prose. Your writing is concise, accurate, "
            "and tailored to the target audience. You always cite your sources."
        ),
        tools=tools,
        llm=llm,
        allow_delegation=False,
    )
