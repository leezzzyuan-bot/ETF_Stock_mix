"""
Quantitative Analysis Task - 量化技术分析任务

负责计算核心技术指标并指出ETF的技术面周期。
"""

from __future__ import annotations

from typing import Any

from crewai import Task

from tasks.base_task import BaseTaskFactory


def create_quantitative_analysis_task(
    topic: str,
    agent: Any = None,
    context: list[Task] | None = None,
    current_date: str = "",
) -> Task:
    """创建量化技术分析任务。

    Parameters
    ----------
    topic:
        目标ETF代码或主题。
    agent:
        负责执行此任务的智能体。
    context:
        前置任务列表，用于获取市场情报数据。
    current_date:
        当前日期（YYYY-MM-DD格式），用于标注分析时间范围。
    """
    return BaseTaskFactory.create(
        description=(
            f"对目标ETF进行量化技术分析，主题：**{topic}**\n\n"
            f"分析基准日期：**{current_date}**\n\n"
            f"日期约束：{current_date} 是本系统传入的真实分析基准日期，"
            "不得声称它是未来日期，也不得自行替换为其他日期。\n\n"
            "你的任务包括：\n"
            "1. 计算均线指标（MA5/MA20/MA50/MA200）并判断交叉信号\n"
            "2. 计算RSI指标（14日），判断超买/超卖状态\n"
            "3. 计算MACD指标（12/26/9），判断趋势方向\n"
            "4. 计算波动率指标（历史波动率、ATR）\n"
            "5. 识别关键的支撑位和阻力位\n"
            "6. 判断当前ETF所处的技术面周期（上涨/下跌/震荡）\n\n"
            "注意事项：\n"
            "- 必须包含具体的数值计算结果\n"
            "- 每个技术指标需给出明确的信号解读\n"
            "- 支撑位和阻力位需标注具体价格\n"
            "- 最终输出必须是完整Markdown报告，不得只输出 Observation 或原始工具JSON"
        ),
        expected_output=(
            "一份技术分析报告，包含：\n"
            "- 各均线数值及交叉信号（金叉/死叉）\n"
            "- RSI数值及超买/超卖判断\n"
            "- MACD柱状图及趋势判断\n"
            "- 波动率分析\n"
            "- 关键支撑位和阻力位价格\n"
            "- 技术面周期综合判断\n"
            "- 风险提示（如有背离等）"
        ),
        agent=agent,
        context=context,
        output_file="quantitative_analysis_report.md",
    )
