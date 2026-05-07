"""
Investment Strategy Task - 投资策略任务

负责综合情报和技术数据，输出最终的投资评级和仓位建议。
注意：此任务需要动态参数 {user_risk_level} 和 {investment_horizon}。
"""

from __future__ import annotations

from typing import Any

from crewai import Task

from tasks.base_task import BaseTaskFactory


def create_investment_strategy_task(
    topic: str,
    agent: Any = None,
    context: list[Task] | None = None,
    user_risk_level: str = "中等",
    investment_horizon: str = "中期（1-3个月）",
    current_date: str = "",
) -> Task:
    """创建投资策略任务。

    Parameters
    ----------
    topic:
        目标ETF代码或主题。
    agent:
        负责执行此任务的智能体。
    context:
        前置任务列表，用于获取市场情报和技术分析数据。
    user_risk_level:
        用户风险等级（保守/稳健/中等/积极/激进）。
    investment_horizon:
        投资期限（短期1个月内/中期1-3个月/长期3个月以上）。
    current_date:
        当前日期（YYYY-MM-DD格式），用于报告落款日期。
    """
    return BaseTaskFactory.create(
        description=(
            f"针对目标ETF制定投资策略，主题：**{topic}**\n\n"
            f"用户风险等级：**{user_risk_level}**\n"
            f"投资期限：**{investment_horizon}**\n"
            f"分析基准日期：**{current_date}**\n\n"
            f"日期约束：{current_date} 是本系统传入的真实分析基准日期，"
            "不得声称它是未来日期，也不得自行替换为其他日期。\n\n"
            "你的任务包括：\n"
            "1. 综合市场情报数据和技术分析结果\n"
            "2. 结合当前宏观经济周期进行趋势判断\n"
            "3. 给出明确的'买入/持有/卖出'评级\n"
            "4. 根据用户风险等级制定仓位建议\n"
            "5. 设置明确的止损点和止盈目标\n"
            "6. 阐述投资决策背后的核心逻辑\n"
            "7. 提示潜在风险和应对措施\n\n"
            "仓位建议参考：\n"
            "- 保守型：仓位不超过20%\n"
            "- 稳健型：仓位不超过40%\n"
            "- 中等型：仓位不超过60%\n"
            "- 积极型：仓位不超过80%\n"
            "- 激进型：仓位可达100%\n\n"
            "⚠️ 强制要求：\n"
            f"- 报告末尾必须包含落款日期，使用传入的 **{current_date}**\n"
            "- 绝对不允许自行编造日期\n"
            f"- 所有日期相关内容必须与 {current_date} 保持一致\n"
            "- 不得写“未来日期限制”或类似表述"
        ),
        expected_output=(
            "一份完整的投资策略报告，格式要求：\n"
            "1. 报告标题\n"
            "2. 投资评级（买入/持有/卖出）\n"
            "3. 评级理由（核心逻辑）\n"
            "4. 建议仓位比例\n"
            "5. 买入价格区间\n"
            "6. 止损点设置\n"
            "7. 止盈目标\n"
            "8. 潜在风险提示\n"
            "9. 风险等级适配说明\n"
            f"10. 报告落款日期（必须为 {current_date}）\n"
            "\n"
            f"⚠️ 重要：报告末尾必须包含明确的落款日期，格式为 '报告日期：YYYY-MM-DD'，其中日期必须使用传入的 {current_date}"
        ),
        agent=agent,
        context=context,
        output_file="investment_strategy_report.md",
    )
