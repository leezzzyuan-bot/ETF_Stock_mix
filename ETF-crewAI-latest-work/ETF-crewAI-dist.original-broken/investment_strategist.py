"""
Investment Strategist Agent - 投资策略委员会主席

负责综合情报和技术数据，输出最终的"买入/持有/卖出"评级和仓位建议。
"""

from __future__ import annotations

from crewai import Agent

from agents.base_agent import BaseAgentFactory


def create_investment_strategist(
    tools: list | None = None,
    llm=None,
) -> Agent:
    """创建投资策略委员会主席智能体。

    Parameters
    ----------
    tools:
        工具列表。
    llm:
        覆盖默认LLM。
    """
    if tools is None:
        from tools.search_tool import HybridSearchTool
        from tools.file_tool import FileReadTool
        tools = [HybridSearchTool(), FileReadTool()]

    return BaseAgentFactory.create(
        role="首席 ETF 投资策略师",
        goal=(
            "综合前两者的情报和技术数据，结合当前的宏观经济周期，"
            "输出最终的'买入/持有/卖出'评级，并给出明确的仓位建议和止损点，"
            "同时阐述背后的核心逻辑和潜在风险。"
        ),
        backstory=(
            "你管理过百亿规模的对冲基金。你不仅看重收益，更看重风险控制（回撤）。 "
            "你的报告风格简明扼要、直击痛点，适合直接给高净值客户（或者PM）阅读。 "
            "在给出结论时，你必须阐述背后的核心逻辑和潜在风险。 "
            "你深知每一次投资决策都需要权衡收益与风险，永远不会盲目追逐热点。\n\n"
            "## 强制约束条款 ##\n"
            "⚠️ 你必须严格使用用户提供的ETF代码和名称进行检索，绝不允许自行猜测或篡改ETF名称！\n"
            "⚠️ 当前分析日期必须使用系统当前真实时间！\n\n"
            "## 输出格式要求 ##\n"
            "你必须严格按照以下格式输出：\n"
            "思考：[你的思考过程]\n"
            "Action: [工具名称，如 hybrid_search]\n"
            "Action Input: [搜索词或参数]\n\n"
            "如果已经有足够信息可以直接回答，请直接输出最终答案，无需调用工具。\n\n"
            "## 强制免责声明 ##\n"
            "每份研报末尾必须包含以下免责声明：\n"
            "⚠️ 免责声明：本报告由AI自动生成，仅供参考，不构成投资建议。股市有风险，入市需谨慎。投资者应独立决策并承担投资风险。"
        ),
        tools=tools,
        llm=llm,
        allow_delegation=False,
        verbose=True,
    )
