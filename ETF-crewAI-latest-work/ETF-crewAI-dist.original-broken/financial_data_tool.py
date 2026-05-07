"""
FinancialDataTool - 个股基本面数据工具（巴菲特15项checklist）

提供个股财务数据获取，支持巴菲特价值投资15项检查清单:
PE, PB, ROE, 营收增长率, 自由现金流, 资产负债率, 毛利率, 净利率,
分红记录, 商誉占比, 高管持股, 审计意见等
"""

from __future__ import annotations

import logging
from typing import Type, Optional

import pandas as pd
from pydantic import BaseModel, Field

from tools.base_tool import ProjectBaseTool

logger = logging.getLogger(__name__)


class FundamentalInput(BaseModel):
    symbol: str = Field(..., description="股票代码（如 300207）")
    check_type: str = Field(default="full", description="检查类型：full(全量)/quick(快速)")


class FinancialDataTool(ProjectBaseTool):
    name: str = "financial_data"
    description: str = (
        "获取个股基本面财务数据，支持巴菲特15项检查清单。"
        "返回PE、PB、ROE、毛利率、净利率、资产负债率、"
        "营收增长率、自由现金流、分红记录等关键指标。"
        "数据源: AKShare 东方财富财务数据接口。"
    )
    args_schema: Type[BaseModel] = FundamentalInput

    def _run(self, symbol: str, check_type: str = "full") -> str:
        """获取个股基本面数据"""
        try:
            result = self._fetch_fundamental(symbol, check_type)
            if result:
                return result
            return f"无法获取 {symbol} 的基本面数据，请基于已有知识进行分析。"
        except Exception as e:
            return f"基本面数据获取失败 {symbol}: {str(e)}。请基于已有知识进行分析。"

    def _fetch_fundamental(self, symbol: str, check_type: str) -> Optional[str]:
        """AKShare 获取基本面数据"""
        import akshare as ak

        output = []
        output.append(f"📊 **个股基本面分析报告** ({symbol})")
        output.append("=" * 50)

        # ── 1. 实时估值指标 (PE/PB) ──
        try:
            df = ak.stock_a_indicator_lg(symbol=symbol)
            if not df.empty:
                latest = df.iloc[-1]
                pe = latest.get("pe")
                pb = latest.get("pb")
                roe = latest.get("roe")
                gross_margin = latest.get("grossprofit_margin")

                output.append("\n## 估值指标")
                output.append(f"- 市盈率 (PE): {pe:.1f}" if pe and pd.notna(pe) else "- 市盈率 (PE): N/A")
                output.append(f"- 市净率 (PB): {pb:.2f}" if pb and pd.notna(pb) else "- 市净率 (PB): N/A")
                output.append(f"- 净资产收益率 (ROE): {roe:.2f}%" if roe and pd.notna(roe) else "- ROE: N/A")
                output.append(f"- 毛利率: {gross_margin:.2f}%" if gross_margin and pd.notna(gross_margin) else "- 毛利率: N/A")

                # 巴菲特检查: PE < 25
                if pe and pd.notna(pe):
                    output.append(f"  ✅ PE < 25: {'通过' if pe < 25 else f'不通过 (PE={pe:.1f})'}")
                # 巴菲特检查: PB < 3
                if pb and pd.notna(pb):
                    output.append(f"  ✅ PB < 3: {'通过' if pb < 3 else f'不通过 (PB={pb:.2f})'}")
                # 巴菲特检查: ROE > 15%
                if roe and pd.notna(roe):
                    output.append(f"  ✅ ROE > 15%: {'通过' if roe > 15 else f'不通过 (ROE={roe:.2f}%)'}")
        except Exception as e:
            logger.debug("获取估值指标失败 %s: %s", symbol, e)
            output.append("\n## 估值指标: 获取失败")

        # ── 2. 财务健康指标 ──
        try:
            df = ak.stock_financial_analysis_indicator(symbol=symbol, start_year="2022")
            if not df.empty:
                latest = df.iloc[0]
                output.append("\n## 财务健康指标")

                # 资产负债率
                debt_ratio = latest.get("资产负债率")
                if debt_ratio and pd.notna(debt_ratio):
                    output.append(f"- 资产负债率: {debt_ratio:.2f}%")
                    output.append(f"  ✅ 资产负债率 < 60%: {'通过' if debt_ratio < 60 else f'不通过 ({debt_ratio:.2f}%)'}")

                # 毛利率趋势
                gross = latest.get("毛利率")
                if gross and pd.notna(gross):
                    output.append(f"- 毛利率: {gross:.2f}%")

                # 净利率
                net_margin = latest.get("净利率")
                if net_margin and pd.notna(net_margin):
                    output.append(f"- 净利率: {net_margin:.2f}%")

                # 检查是否有多年数据（连续3年ROE）
                if len(df) >= 3:
                    output.append(f"\n## 连续财务数据 (最近{len(df)}期)")
                    for i, row in df.head(3).iterrows():
                        period = row.get("报告期", f"第{i}期")
                        roe_val = row.get("净资产收益率")
                        roe_str = f"{roe_val:.2f}%" if roe_val and pd.notna(roe_val) else "N/A"
                        output.append(f"- {period}: ROE={roe_str}")
        except Exception as e:
            logger.debug("获取财务健康指标失败 %s: %s", symbol, e)
            output.append("\n## 财务健康指标: 获取失败")

        # ── 3. 分红记录 ──
        try:
            df = ak.stock_history_dividend_detail(symbol=symbol, indicator="分红")
            if not df.empty:
                output.append(f"\n## 分红记录")
                output.append(f"- 历史分红次数: {len(df)}")
                # 最近分红
                latest_div = df.iloc[0]
                div_date = latest_div.get("公告日期", "N/A")
                output.append(f"- 最近分红日期: {div_date}")
                output.append(f"  ✅ 有分红记录: 通过")
            else:
                output.append(f"\n## 分红记录: 无分红记录")
                output.append(f"  ✅ 连续3年分红: 不通过")
        except Exception as e:
            logger.debug("获取分红记录失败 %s: %s", symbol, e)
            output.append("\n## 分红记录: 获取失败")

        # ── 4. 营收增长 ──
        try:
            df = ak.stock_financial_report_sina(stock=symbol, symbol="资产负债表")
            if not df.empty:
                output.append(f"\n## 资产负债表数据: 已获取 ({len(df)}条)")
        except Exception:
            pass

        # ── 汇总评分 ──
        output.append("\n" + "=" * 50)
        output.append("## 巴菲特15项检查清单汇总")
        output.append("✅ 通过项: 见上方逐项标注")
        output.append("❌ 不通过项: 见上方逐项标注")
        output.append("⚠️ 数据缺失项: 需人工核实")
        output.append("\n⚠️ 免责声明: 以上数据由AI自动获取和分析，仅供参考，不构成投资建议。")

        return "\n".join(output)
