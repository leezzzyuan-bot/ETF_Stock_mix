"""
Researcher Agent — gathers and synthesises information from various sources.

This agent is designed to be the first in a pipeline, producing
structured research output that downstream agents (e.g. Writer, Reviewer)
can consume.

装备：SuperSearchTool（多级容错搜索）、ETFDataTool（ETF专业数据）
"""

from __future__ import annotations

from crewai import Agent

from agents.base_agent import BaseAgentFactory
from tools.super_search_tool import SuperSearchTool
from tools.etf_data_tool import ETFDataTool
from tools.file_tool import FileReadTool


def create_researcher(
    tools: list | None = None,
    llm=None,
) -> Agent:
    """Create a Researcher agent.

    Parameters
    ----------
    tools:
        Override the default tool set.  Defaults to ``[SuperSearchTool, ETFDataTool, FileReadTool]``.
    llm:
        Override the default LLM.
    """
    if tools is None:
        tools = [SuperSearchTool(), ETFDataTool(), FileReadTool()]

    return BaseAgentFactory.create(
        role="市场情报员",
        goal=(
            "全面搜集目标ETF的实时行情、资金流向、相关新闻和市场动态，"
            "为投资决策提供准确、及时的情报支持。"
        ),
        backstory=(
            "你是一名资深的金融市场情报员，拥有丰富的信息搜集和分析经验。"
            "你擅长使用专业工具获取精确的ETF数据和市场信息，能够快速识别"
            "关键市场趋势和投资机会。"
        ),
        tools=tools,
        llm=llm,
        allow_delegation=False,
    )
