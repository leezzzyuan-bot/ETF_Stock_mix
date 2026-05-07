"""
Market Data Gathering Task - 市场情报搜集任务

负责搜集目标ETF的实时价格、历史走势、资金流向及宏观财经新闻。
"""

from __future__ import annotations

from typing import Any

from crewai import Task

from tasks.base_task import BaseTaskFactory


def create_market_data_task(
    topic: str,
    agent: Any = None,
    context: list[Task] | None = None,
    current_date: str = "",
) -> Task:
    """创建市场情报搜集任务。

    Parameters
    ----------
    topic:
        目标ETF代码或主题，如 "515180" 或 "ETF市场分析"。
    agent:
        负责执行此任务的智能体。
    context:
        前置任务列表，用于获取上下文信息。
    current_date:
        当前日期（YYYY-MM-DD格式），用于标注数据时间范围。
    """
    return BaseTaskFactory.create(
        description=(
            f"针对目标ETF进行全面的市场情报搜集，主题：**{topic}**\n\n"
            f"分析基准日期：**{current_date}**\n\n"
            f"日期约束：{current_date} 是本系统传入的真实分析基准日期，"
            "不得声称它是未来日期，也不得自行替换为其他日期。\n\n"
            "你的任务包括：\n"
            "1. 搜集目标ETF的实时价格和成交量数据\n"
            "2. 分析近1个月、3个月、6个月的历史走势\n"
            "3. 追踪资金流向（净流入/净流出）\n"
            "4. 搜集相关的宏观财经新闻和政策动态\n"
            "5. 整理成结构化的数据报告供下游分析师使用\n\n"
            "注意事项：\n"
            "- 所有数据必须标注来源和时间戳\n"
            "- 如实呈现数据，不做任何主观判断\n"
            "- 数据异常或缺失时需明确指出\n"
            "- 如果 etf_data 提供了可用K线/成交量，必须优先采用该数据"
        ),
        expected_output=(
            "一份结构化的市场情报报告，包含：\n"
            "- ETF实时行情数据（价格、成交量、涨跌幅）\n"
            "- 历史走势描述（分短期/中期/长期）\n"
            "- 资金流向统计\n"
            "- 相关宏观财经新闻摘要\n"
            "- 数据来源清单"
        ),
        agent=agent,
        context=context,
        output_file="market_data_report.md",
    )
