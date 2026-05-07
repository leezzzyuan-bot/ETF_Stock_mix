"""
技术指标分析工具 - CrewAI标准Tool封装

为量化分析师角色提供ETF技术指标分析功能，包括MA20、MACD、RSI等核心指标。

Usage:
    from tools.technical_analysis_tool import TechnicalAnalysisTool
    
    # 在Agent中使用
    agent = Agent(tools=[TechnicalAnalysisTool()], ...)
"""

from __future__ import annotations

import json
import logging
from typing import Type

from pydantic import BaseModel, Field

from tools.base_tool import ProjectBaseTool
from utils.timeouts import run_with_timeout

logger = logging.getLogger(__name__)


class TechnicalAnalysisInput(BaseModel):
    """技术指标分析工具输入参数"""
    
    ticker: str = Field(..., description="ETF代码（如SPY, 510050.SS）")
    period: str = Field(default="6mo", description="数据周期（如1mo, 3mo, 6mo, 1y）")


class TechnicalAnalysisTool(ProjectBaseTool):
    """技术指标分析工具 - 计算ETF的MA20、MACD、RSI等技术指标"""
    
    name: str = "technical_analysis"
    description: str = (
        "对ETF进行技术指标分析，计算MA20（20日移动平均线）、MACD（指数平滑异同平均线）"
        "和RSI（相对强弱指数）。返回详细的技术指标报告，包括当前数值和状态判断。"
        "输入参数：ticker（ETF代码）和可选的period（数据周期，默认6mo）。"
    )
    args_schema: Type[BaseModel] = TechnicalAnalysisInput
    _TIMEOUT_SECONDS: int = 30
    
    def _run(self, ticker: str, period: str = "6mo") -> str:
        """执行技术指标分析并返回格式化报告"""
        try:
            ticker, period = self._normalize_input(ticker, period)

            # 延迟导入避免启动时加载依赖
            from tools.technical_analyzer import TechnicalAnalyzer
            
            analyzer = TechnicalAnalyzer()
            result = run_with_timeout(
                analyzer.analyze,
                ticker,
                period,
                timeout=self._TIMEOUT_SECONDS,
                logger=logger,
            )
            if result is None:
                return "数据获取失败，错误信息: 技术分析数据源超时。请基于已有市场数据继续分析。"
            
            if not result['success']:
                return f"数据获取失败，错误信息: {result.get('error', '未知错误')}。请基于你的内置知识库继续分析。"
            
            # 构建格式化报告
            report = []
            report.append(f"📈 **ETF代码**: {result['ticker']}")
            report.append(f"📅 **分析时间**: {result['analysis_date']}")
            report.append(f"💰 **最新收盘价**: ${result['latest_close']}")
            report.append("")
            
            # MA20
            report.append("--- **移动平均线(MA20)** ---")
            ma20 = result['ma20']
            if ma20:
                report.append(f"MA20: ${ma20}")
                price_position = "在均线上方" if result['latest_close'] > ma20 else "在均线下方"
                report.append(f"状态: 当前价格{price_position}")
            else:
                report.append("数据不足，无法计算MA20")
            report.append("")
            
            # MACD
            report.append("--- **MACD指标** ---")
            macd = result['macd']
            report.append(f"MACD线: {macd['macd_line']}")
            report.append(f"信号线: {macd['signal_line']}")
            report.append(f"柱状线: {macd['histogram']}")
            macd_status = "🟢 MACD金叉" if macd['macd_line'] > macd['signal_line'] else "🔴 MACD死叉"
            report.append(f"状态: {macd_status}")
            report.append("")
            
            # RSI
            report.append("--- **相对强弱指数(RSI)** ---")
            rsi = result['rsi']
            if rsi:
                report.append(f"RSI(14): {rsi}")
                if rsi >= 70:
                    report.append("状态: 🔴 超买区域 (≥70)")
                elif rsi <= 30:
                    report.append("状态: 🟢 超卖区域 (≤30)")
                else:
                    report.append("状态: ⚪ 正常区域 (30-70)")
            else:
                report.append("数据不足，无法计算RSI")
            report.append("")
            
            report.append("⚠️ 提示: 技术指标仅供参考，不构成投资建议")
            
            return "\n".join(report)
            
        except ImportError as e:
            return f"数据获取失败，错误信息: 缺少依赖库: {e}。请基于你的内置知识库继续分析。"
        except Exception as e:
            return f"数据获取失败，错误信息: {str(e)}。请基于你的内置知识库继续分析。"

    def _normalize_input(self, ticker: str, period: str) -> tuple[str, str]:
        """Accept both CrewAI parsed args and raw JSON-ish Action Input strings."""
        raw = str(ticker).strip()
        if raw.startswith("{") and raw.endswith("}"):
            try:
                payload = json.loads(raw)
                raw = str(payload.get("ticker") or payload.get("etf_code") or raw)
                period = str(payload.get("period") or period)
            except json.JSONDecodeError:
                pass
        return raw, period
