"""
Fundamental Research Task - 宏观与基本面分析任务

负责深度阅读和提炼宏观经济数据及顶尖投行的ETF行业研报。
"""

from __future__ import annotations

from typing import Any

from crewai import Task

from tasks.base_task import BaseTaskFactory


def create_fundamental_research_task(
    topic: str,
    agent: Any = None,
    context: list[Task] | None = None,
    current_date: str = "",
) -> Task:
    """创建宏观与基本面分析任务。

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
            f"对目标ETF进行宏观与基本面深度分析，主题：**{topic}**\n\n"
            f"分析基准日期：**{current_date}**\n\n"
            f"日期约束：{current_date} 是本系统传入的真实分析基准日期，"
            "不得声称它是未来日期，也不得自行替换为其他日期。\n\n"
            "你的任务包括：\n"
            "1. 分析近期宏观经济数据（CPI、PPI、非农就业、美联储/央行决议）\n"
            "2. 阅读并提炼顶尖投行（中金、国泰君安、华泰等）的ETF行业研报\n"
            "3. 追踪宏观经济政策变化（财政政策、货币政策）\n"
            "4. 分析ETF所跟踪指数的基本面（成分股行业分布、权重股表现）\n"
            "5. 提炼出对ETF的'利好'因素和'利空'因素\n"
            "6. 给出基本面综合评分（1-10分）\n\n"
            "注意事项：\n"
            "- 研报来源需权威（如中金、国泰君安、招商等）\n"
            "- 需标注数据的时间范围和来源\n"
            "- 利好/利空因素需具体、可量化"
        ),
        expected_output=(
            "一份基本面分析报告，包含：\n"
            "- 宏观经济环境概述（增长、通胀、流动性）\n"
            "- 重点宏观数据解读（CPI、非农、央行决议等）\n"
            "- 行业研报核心观点摘要\n"
            "- ETF跟踪指数基本面分析\n"
            "- 利好因素列表（至少3条）\n"
            "- 利空因素列表（至少2条）\n"
            "- 基本面综合评分及理由\n"
            "- 对投资决策的参考建议"
        ),
        agent=agent,
        context=context,
        output_file="fundamental_research_report.md",
    )
