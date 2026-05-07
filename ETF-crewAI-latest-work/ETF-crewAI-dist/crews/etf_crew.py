"""
ETF Crew - ETF投资分析流水线

完整的工作流程：
  1. **MarketDataGatherer** 搜集ETF市场情报（价格、资金流向、新闻）
  2. **QuantitativeAnalyst** 进行量化技术分析（均线、RSI、MACD等）
  3. **FundamentalResearcher** 分析宏观经济和研报基本面
  4. **InvestmentStrategist** 综合输出最终投资策略

Usage::

    from crews.etf_crew import create_etf_crew

    crew = create_etf_crew(
        topic="515180",
        user_risk_level="中等",
        investment_horizon="中期（1-3个月）"
    )
    result = crew.kickoff()
    print(result)
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Any

from crewai import Crew, Process

from agents.market_data_gatherer import create_market_data_gatherer
from agents.quantitative_analyst import create_quantitative_analyst
from agents.fundamental_researcher import create_fundamental_researcher
from agents.investment_strategist import create_investment_strategist
from tasks.market_data_task import create_market_data_task
from tasks.quantitative_analysis_task import create_quantitative_analysis_task
from tasks.fundamental_research_task import create_fundamental_research_task
from tasks.investment_strategy_task import create_investment_strategy_task
from crews.base_crew import BaseCrewFactory

logger = logging.getLogger(__name__)


def get_current_date() -> str:
    """获取当前系统日期，格式为 YYYY-MM-DD
    
    考虑股票市场收盘时间：
    - 如果当前时间 < 15:00（未收盘），使用前一日日期
    - 如果当前时间 >= 15:00（已收盘），使用当日日期
    """
    now = datetime.now()
    # 检查是否已过收盘时间（15:00）
    if now.hour < 15:
        # 未收盘，使用前一日
        trading_date = now - timedelta(days=1)
        logger.info("当前时间 %s 未到收盘时间(15:00)，使用前一日日期: %s", now.strftime("%H:%M"), trading_date.strftime("%Y-%m-%d"))
    else:
        trading_date = now
        logger.info("当前时间 %s 已过收盘时间(15:00)，使用当日日期: %s", now.strftime("%H:%M"), trading_date.strftime("%Y-%m-%d"))
    return trading_date.strftime("%Y-%m-%d")


def create_etf_crew(
    topic: str,
    user_risk_level: str = "中等",
    investment_horizon: str = "中期（1-3个月）",
    process_mode: str = "sequential",
    current_date: str | None = None,
    step_callback: Any | None = None,  # Step Callback 函数
) -> Crew:
    """构建ETF投资分析流水线。

    Parameters
    ----------
    topic:
        目标ETF代码或分析主题（如 "515180"、"159758"）。
    user_risk_level:
        用户风险等级，可选值：保守、稳健、中等、积极、激进。
    investment_horizon:
        投资期限，如 "短期（1个月内）"、"中期（1-3个月）"、"长期（3个月以上）"。
    process_mode:
        流程模式，"sequential"（顺序执行，默认）或 "hierarchical"（层级执行）。
    current_date:
        当前日期，格式为 YYYY-MM-DD。如果为None，则自动获取系统当前日期。

    Returns
    -------
    Crew
        配置完整的Crew实例，可直接执行。
    """
    # 获取当前日期（修复时间幻觉）
    if current_date is None:
        current_date = get_current_date()

    logger.info("分析基准日期: %s", current_date)

    # ── 1. 创建智能体 ──────────────────────────────────────────
    market_gatherer = create_market_data_gatherer()
    quantitative_analyst = create_quantitative_analyst()
    fundamental_researcher = create_fundamental_researcher()
    investment_strategist = create_investment_strategist()

    logger.info(
        "ETF团队成员: %s, %s, %s, %s",
        market_gatherer.role,
        quantitative_analyst.role,
        fundamental_researcher.role,
        investment_strategist.role,
    )

    # ── 2. 创建任务（通过context串联） ──────────────────────────
    # 步骤1：市场情报搜集
    market_data_task = create_market_data_task(
        topic=topic,
        agent=market_gatherer,
        context=None,
        current_date=current_date,
    )

    # 步骤2：量化技术分析（依赖市场情报）
    quantitative_task = create_quantitative_analysis_task(
        topic=topic,
        agent=quantitative_analyst,
        context=[market_data_task],
        current_date=current_date,
    )

    # 步骤3：基本面分析（依赖市场情报和技术分析）
    fundamental_task = create_fundamental_research_task(
        topic=topic,
        agent=fundamental_researcher,
        context=[market_data_task, quantitative_task],
        current_date=current_date,
    )

    # 步骤4：投资策略（依赖所有上游任务）
    strategy_task = create_investment_strategy_task(
        topic=topic,
        agent=investment_strategist,
        context=[market_data_task, quantitative_task, fundamental_task],
        user_risk_level=user_risk_level,
        investment_horizon=investment_horizon,
        current_date=current_date,
    )

    logger.info(
        "任务流水线: %s → %s → %s → %s",
        "市场情报搜集",
        "量化技术分析",
        "基本面分析",
        "投资策略",
    )

    # ── 3. 组装Crew ───────────────────────────────────────────
    process = Process.sequential if process_mode == "sequential" else Process.hierarchical

    crew = BaseCrewFactory.create(
        name="ETFCrew",
        agents=[
            market_gatherer,
            quantitative_analyst,
            fundamental_researcher,
            investment_strategist,
        ],
        tasks=[
            market_data_task,
            quantitative_task,
            fundamental_task,
            strategy_task,
        ],
        process=process,
        memory=False,  # one-shot ETF reports do not need CrewAI vector memory; avoids slow storage init
        verbose=False,  # 禁用详细日志，提升性能
        inputs={"current_date": current_date},
    )

    logger.info("ETF分析Crew已组装 (process=%s)", process_mode)
    return crew


def create_enhanced_etf_crew(
    topic: str,
    user_risk_level: str = "中等",
    investment_horizon: str = "中期（1-3个月）",
    process_mode: str = "sequential",
    current_date: str | None = None,
    step_callback: Any | None = None,
) -> Crew:
    """构建增强版ETF投资分析流水线（含巴菲特基本面检查）

    5-Agent 流水线:
      1. MarketDataGatherer  → 市场情报搜集
      2. QuantitativeAnalyst → 量化技术分析
      3. ValueAnalyst        → 巴菲特基本面检查（新增）
      4. FundamentalResearcher → 宏观经济分析
      5. InvestmentStrategist → 综合投资策略

    与普通 create_etf_crew 的区别:
      - 在第2步和第3步之间插入 ValueAnalyst（巴菲特15项checklist）
      - InvestmentStrategist 会综合 ValueAnalyst 的基本面评分过滤策略
      - 适合需要深度基本面分析的场景

    Parameters
    ----------
    topic:
        目标ETF代码或分析主题。
    user_risk_level:
        用户风险等级。
    investment_horizon:
        投资期限。
    process_mode:
        流程模式。
    current_date:
        分析日期。
    step_callback:
        Step回调函数。

    Returns
    -------
    Crew
        配置完整的增强版Crew实例。
    """
    from agents.value_analyst import create_value_analyst
    from tasks.fundamental_research_task import create_fundamental_research_task as create_value_check_task

    if current_date is None:
        current_date = get_current_date()

    logger.info("增强版分析基准日期: %s", current_date)

    # ── 1. 创建5个智能体 ──────────────────────────────────────
    market_gatherer = create_market_data_gatherer()
    quantitative_analyst = create_quantitative_analyst()
    value_analyst = create_value_analyst()  # 新增：巴菲特基本面检查
    fundamental_researcher = create_fundamental_researcher()
    investment_strategist = create_investment_strategist()

    logger.info(
        "增强版团队成员: %s, %s, %s, %s, %s",
        market_gatherer.role,
        quantitative_analyst.role,
        value_analyst.role,
        fundamental_researcher.role,
        investment_strategist.role,
    )

    # ── 2. 创建任务流水线 ──────────────────────────────────────
    # 步骤1：市场情报
    market_data_task = create_market_data_task(
        topic=topic, agent=market_gatherer, context=None, current_date=current_date,
    )

    # 步骤2：量化分析
    quantitative_task = create_quantitative_analysis_task(
        topic=topic, agent=quantitative_analyst,
        context=[market_data_task], current_date=current_date,
    )

    # 步骤3：巴菲特基本面检查（新增）
    from tasks.base_task import BaseTaskFactory
    value_check_task = BaseTaskFactory.create(
        description=(
            f"对目标ETF执行巴菲特15项基本面检查，主题：**{topic}**\n\n"
            f"分析基准日期：**{current_date}**\n\n"
            "使用 financial_data_tool 获取以下数据并逐项检查：\n"
            "1. PE < 25x\n2. PB < 3x\n3. ROE > 15% (连续3年)\n"
            "4. 营收增长CAGR > 20%\n5. 自由现金流/净利润 > 0.7\n"
            "6. 资产负债率 < 60%\n7. 连续3年分红\n8. 股息率 > 2%\n"
            "9. 审计意见为标准无保留\n10. 商誉占比 < 30%\n"
            "11. 高管持股 > 5%\n12. 近期无大股东减持\n"
            "13. 关联交易 < 10%\n14. 护城河类型清晰\n15. 无重大监管风险\n\n"
            "输出格式：逐项检查结果（✅/❌/⚠️）+ 总分(X/15) + 质量评级(A/B/C/D) + 安全边际估算\n\n"
            "⚠️ 免责声明：以上分析仅供参考，不构成投资建议。"
        ),
        expected_output="巴菲特15项基本面检查报告，包含逐项结果、总分、质量评级和安全边际",
        agent=value_analyst,
        context=[market_data_task, quantitative_task],
        output_file="value_analysis_report.md",
    )

    # 步骤4：宏观分析（依赖上游全部）
    fundamental_task = create_fundamental_research_task(
        topic=topic, agent=fundamental_researcher,
        context=[market_data_task, quantitative_task, value_check_task],
        current_date=current_date,
    )

    # 步骤5：投资策略（依赖全部上游，包含基本面评分）
    strategy_task = create_investment_strategy_task(
        topic=topic, agent=investment_strategist,
        context=[market_data_task, quantitative_task, value_check_task, fundamental_task],
        user_risk_level=user_risk_level,
        investment_horizon=investment_horizon,
        current_date=current_date,
    )

    logger.info(
        "增强版流水线: %s → %s → %s → %s → %s",
        "市场情报", "量化分析", "巴菲特基本面", "宏观分析", "投资策略",
    )

    # ── 3. 组装Crew ───────────────────────────────────────────
    process = Process.sequential if process_mode == "sequential" else Process.hierarchical

    crew = BaseCrewFactory.create(
        name="EnhancedETFCrew",
        agents=[
            market_gatherer, quantitative_analyst, value_analyst,
            fundamental_researcher, investment_strategist,
        ],
        tasks=[
            market_data_task, quantitative_task, value_check_task,
            fundamental_task, strategy_task,
        ],
        process=process,
        memory=False,
        verbose=False,
        inputs={"current_date": current_date},
    )

    logger.info("增强版ETF分析Crew已组装 (5 Agents, process=%s)", process_mode)
    return crew
