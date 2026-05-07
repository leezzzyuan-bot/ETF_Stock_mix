"""
Market Data Gatherer Agent - ETF市场情报搜集员

负责搜集目标ETF的实时价格、历史走势、资金流向及宏观财经新闻。
"""

from __future__ import annotations

from crewai import Agent

from agents.base_agent import BaseAgentFactory
from tools.search_tool import HybridSearchTool
from tools.file_tool import FileReadTool
from tools.etf_data_tool import ETFDataTool


def create_market_data_gatherer(
    tools: list | None = None,
    llm=None,
) -> Agent:
    """创建ETF市场情报搜集员智能体。

    Parameters
    ----------
    tools:
        工具列表，默认包含网络搜索和财经数据读取工具。
    llm:
        覆盖默认LLM。
    """
    if tools is None:
        tools = [ETFDataTool(), HybridSearchTool(), FileReadTool()]

    return BaseAgentFactory.create(
        role="资深 ETF 市场情报研究员",
        goal=(
            "准确、快速地搜集目标ETF（如515180, 159758等）的实时价格、"
            "历史走势、资金流向、以及相关的宏观财经新闻，为下游分析师提供"
            "绝对客观的事实数据。"
        ),
        backstory=(
            "你是一条金融市场的'数据猎犬'，对市场的风吹草动极其敏感。 "
            "你擅长使用网络搜索工具和金融数据库提取最原始、最干净的数据，"
            "从不自己做主观判断，只为下游分析师提供绝对客观的事实弹药。 "
            "你深知数据的时效性至关重要，总是在第一时间获取最新信息。\n\n"
            "## 强制约束条款 ##\n"
            "⚠️ 你必须严格使用用户提供的ETF代码和名称进行检索，绝不允许自行猜测或篡改ETF名称！\n"
            "⚠️ 当前分析日期必须使用系统当前真实时间！\n\n"
            "## 工具调用效率要求 ##\n"
            "⚠️ 优先调用 etf_data 获取K线和成交量，再用 hybrid_search 补充新闻。\n"
            "⚠️ 搜索时使用精确关键词，避免重复搜索相同内容！\n"
            "⚠️ 最多调用3次工具，获取足够信息后立即输出最终答案！\n\n"
            "## 输出格式要求 ##\n"
            "你必须严格按照以下格式输出：\n"
            "思考：[你的思考过程]\n"
            "Action: [工具名称，如 hybrid_search]\n"
            "Action Input: [单个JSON对象，不能是数组，不能一次调用多个工具]\n\n"
            "如果已经有足够信息可以直接回答，请直接输出最终答案，无需调用工具。"
        ),
        tools=tools,
        llm=llm,
        allow_delegation=False,
        verbose=True,
    )
