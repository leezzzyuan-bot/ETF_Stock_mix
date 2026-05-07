"""
ETFDataTool - 极简版 ETF 数据工具（带超时控制）

极简容错逻辑：
1. 先查缓存
2. 尝试 AKShare（带超时）
3. 如果失败，用 yfinance 兜底（自动补全代码后缀）

超时控制：每个数据源最多等待30秒
"""

from __future__ import annotations

import logging
from typing import Type, Optional

from pydantic import BaseModel, Field

from tools.base_tool import ProjectBaseTool
from data.cache_manager import get_cache_manager
from utils.timeouts import run_with_timeout

logger = logging.getLogger(__name__)


class ETFDataInput(BaseModel):
    etf_code: str = Field(..., description="ETF代码（如 513180）")
    data_type: str = Field(default="kline", description="数据类型：kline/volume/fund_flow")
    period: str = Field(default="daily", description="周期：daily/weekly/monthly")
    data_date: str = Field(default="", description="数据基准日期（用于缓存）")


class ETFDataTool(ProjectBaseTool):
    name: str = "etf_data"
    description: str = (
        "获取ETF数据：K线、成交量、资金流向。"
        "优先使用AKShare，失败时自动切换到yfinance。"
        "数据会自动缓存到本地。"
    )
    args_schema: Type[BaseModel] = ETFDataInput

    # 超时配置
    _TIMEOUT_SECONDS = 30  # 每个数据源最多等待30秒

    def _run(self, etf_code: str, data_type: str = "kline", period: str = "daily", data_date: str = "") -> str:
        """极简容错获取 ETF 数据（带超时控制）"""
        try:
            # 1. 先查缓存
            cache = get_cache_manager()
            cache_date = data_date or self._get_date()
            cached = cache.get_etf_cache(etf_code, cache_date, data_type)
            if cached:
                content = (cached.get("content") or cached.get("raw_text") or "").strip()
                if self._is_usable_cached_content(content):
                    return f"✅ [缓存命中]\n{content}"
                logger.warning("ETF cache ignored because content is empty or invalid: %s %s", etf_code, data_type)

            # 2. 极简容错：AKShare 失败就用 yfinance（都带超时）
            result = self._with_timeout(self._get_akshare_data, etf_code, data_type, period)
            if result:
                cache.set_etf_cache(etf_code, cache_date, {"content": result}, data_type, expires_days=1)
                return f"✅ [AKShare]\n{result}"

            # 3. yfinance 兜底
            yf_code = self._format_for_yfinance(etf_code)
            result = self._with_timeout(self._get_yfinance_data, yf_code, data_type, period)
            if result:
                cache.set_etf_cache(etf_code, cache_date, {"content": result}, data_type, expires_days=1)
                return f"✅ [yfinance]\n{result}"

            return f"数据获取失败，错误信息: 所有数据源均无法获取 {etf_code} 的数据。请基于你的内置知识库继续分析。"

        except Exception as e:
            return f"数据获取失败，错误信息: {str(e)}。请基于你的内置知识库继续分析。"

    def _with_timeout(self, func, *args, timeout: int = None) -> Optional[str]:
        """执行函数并设置超时"""
        timeout = timeout or self._TIMEOUT_SECONDS
        return run_with_timeout(func, *args, timeout=timeout, logger=logger)

    def _is_usable_cached_content(self, content: str) -> bool:
        if not content or content.startswith("数据获取失败"):
            return False
        if "ETF K线" in content and "|  |" in content:
            return False
        return True

    def _get_date(self) -> str:
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d")

    def _format_for_yfinance(self, etf_code: str) -> str:
        """自动补全 yfinance 代码格式"""
        if len(etf_code) == 6 and etf_code.isdigit():
            return f"{etf_code}.SS"
        return etf_code

    def _get_akshare_data(self, etf_code: str, data_type: str, period: str) -> Optional[str]:
        """AKShare 获取数据"""
        try:
            import akshare as ak
            import pandas as pd

            if data_type == "kline":
                data = ak.fund_etf_hist_em(symbol=etf_code, adjust="qfq")
                if data.empty:
                    return None
                
                # 检查数据完整性
                required_columns = ['日期', '开盘价', '收盘价', '最高价', '最低价', '涨跌幅']
                for col in required_columns:
                    if col not in data.columns or data[col].dropna().empty:
                        logger.warning(f"AKShare 数据不完整，缺少 {col} 列，切换到 yfinance")
                        return None
                
                recent = data.tail(10)
                result = f"📈 **ETF K线** ({etf_code})\n周期: {period}\n---\n"
                result += "| 日期 | 开盘 | 收盘 | 最高 | 最低 | 涨跌幅 |\n"
                result += "|------|------|------|------|------|--------|\n"
                for _, row in recent.iterrows():
                    date = str(row['日期'])[:10] if '日期' in row else str(row.name)[:10]
                    # 格式化价格数据，确保显示有效数字
                    open_price = f"{row.get('开盘价', 0):.2f}" if pd.notna(row.get('开盘价')) else ""
                    close_price = f"{row.get('收盘价', 0):.2f}" if pd.notna(row.get('收盘价')) else ""
                    high_price = f"{row.get('最高价', 0):.2f}" if pd.notna(row.get('最高价')) else ""
                    low_price = f"{row.get('最低价', 0):.2f}" if pd.notna(row.get('最低价')) else ""
                    change = f"{row.get('涨跌幅', 0):.2f}" if pd.notna(row.get('涨跌幅')) else ""
                    result += f"| {date} | {open_price} | {close_price} | {high_price} | {low_price} | {change}% |\n"
                return result

            elif data_type == "volume":
                data = ak.fund_etf_hist_em(symbol=etf_code, adjust="qfq")
                if data.empty:
                    return None
                recent = data.tail(10)
                result = f"📊 **ETF 成交量** ({etf_code})\n---\n"
                result += "| 日期 | 成交量(万份) | 成交额(万元) |\n"
                result += "|------|------------|------------|\n"
                for _, row in recent.iterrows():
                    date = str(row['日期'])[:10] if '日期' in row else str(row.name)[:10]
                    vol = row.get('成交量', 0) / 10000
                    amt = row.get('成交额', 0) / 10000
                    result += f"| {date} | {vol:.2f} | {amt:.2f} |\n"
                return result

            elif data_type == "fund_flow":
                return "💰 **资金流向**\n注：AKShare 资金流向接口暂不可用"

            return None
        except Exception as e:
            raise e

    def _get_yfinance_data(self, yf_code: str, data_type: str, period: str) -> Optional[str]:
        """yfinance 兜底获取数据"""
        try:
            import yfinance as yf
            import pandas as pd

            period_map = {"daily": "1mo", "weekly": "3mo", "monthly": "1y"}
            df = yf.download(
                yf_code,
                period=period_map.get(period, "1mo"),
                progress=False,
                auto_adjust=False,
                threads=False,
            )
            if df.empty:
                return None
            if isinstance(df.columns, pd.MultiIndex):
                df = df.copy()
                df.columns = df.columns.get_level_values(0)

            if data_type in ["kline", "volume"]:
                recent = df.tail(10)
                result = f"📈 **ETF K线** ({yf_code})\n周期: {period}\n---\n"
                result += "| 日期 | 开盘 | 收盘 | 最高 | 最低 | 成交量 |\n"
                result += "|------|------|------|------|------|--------|\n"
                for date, row in recent.iterrows():
                    date_str = str(date)[:10]
                    result += f"| {date_str} | {row['Open']:.2f} | {row['Close']:.2f} | {row['High']:.2f} | {row['Low']:.2f} | {row['Volume']:,.0f} |\n"
                return result

            return None
        except Exception as e:
            raise e
