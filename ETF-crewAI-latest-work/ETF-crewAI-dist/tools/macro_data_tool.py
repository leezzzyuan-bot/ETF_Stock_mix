"""
MacroDataTool - 极简版宏观数据工具（带超时控制）

极简容错逻辑：
1. 先查缓存
2. 尝试 AKShare（带超时）
3. 如果失败，返回友好提示（宏观数据没有合适的备选数据源）

超时控制：每个数据源最多等待30秒
"""

from __future__ import annotations

import concurrent.futures
import logging
from typing import Type, Optional

from pydantic import BaseModel, Field

from tools.base_tool import ProjectBaseTool
from data.cache_manager import get_cache_manager
from utils.timeouts import run_with_timeout

logger = logging.getLogger(__name__)


class MacroDataInput(BaseModel):
    indicator: str = Field(default="all", description="指标类型：cpi/ppi/gdp/m2/nonfarm/all")
    data_date: str = Field(default="", description="数据基准日期（用于缓存）")


class MacroDataTool(ProjectBaseTool):
    name: str = "macro_data"
    description: str = (
        "获取宏观经济数据：CPI、PPI、GDP、M2、美国非农等。"
        "优先使用AKShare，结果会自动缓存到本地。"
    )
    args_schema: Type[BaseModel] = MacroDataInput

    _TIMEOUT_SECONDS = 15
    _INDICATOR_TIMEOUT = 10

    def _run(self, indicator: str = "all", data_date: str = "") -> str:
        """极简获取宏观数据（带超时控制）"""
        try:
            # 1. 先查缓存
            cache = get_cache_manager()
            cache_date = data_date or self._get_date()
            cached = cache.get_macro_cache(indicator, cache_date)
            if cached:
                content = (cached.get("content") or cached.get("raw_text") or "").strip()
                if content and not content.startswith("数据获取失败"):
                    return f"✅ [缓存命中]\n{content}"

            # 2. 极简容错：尝试 AKShare（带超时）
            result = self._with_timeout(self._get_macro_data, indicator)
            if result and not result.startswith("数据获取失败"):
                cache.set_macro_cache(indicator, cache_date, {"content": result}, expires_days=7)
                return f"✅ [AKShare]\n{result}"

            # 没有备选数据源，返回友好提示
            return f"数据获取失败，错误信息: 无法获取 {indicator} 数据。请基于你的内置知识库继续分析。"

        except Exception as e:
            return f"数据获取失败，错误信息: {str(e)}。请基于你的内置知识库继续分析。"

    def _with_timeout(self, func, *args, timeout: int = None) -> Optional[str]:
        """执行函数并设置超时"""
        timeout = timeout or self._TIMEOUT_SECONDS
        return run_with_timeout(func, *args, timeout=timeout, logger=logger)

    def _get_date(self) -> str:
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d")

    def _get_macro_data(self, indicator: str) -> Optional[str]:
        """获取宏观数据"""
        try:
            import akshare as ak
            import pandas as pd

            if indicator == "cpi":
                # 尝试多种API名称
                data = None
                if hasattr(ak, 'macro_china_cpi'):
                    data = ak.macro_china_cpi()
                elif hasattr(ak, 'macro_cpi'):
                    data = ak.macro_cpi()

                if data is None or data.empty:
                    return "📈 **中国 CPI**\n注：数据接口暂不可用"

                recent = data.head(6)
                result = "📈 **中国 CPI（居民消费价格指数）**\n---\n"
                result += "| 月份 | 同比(%) | 环比(%) |\n|------|---------|---------|\n"
                for _, row in recent.iterrows():
                    month = row.get('月份', row.get('时间', ''))
                    yoy = row.get('全国-同比增长', row.get('同比(%)', row.get('同比增长', '')))
                    mom = row.get('全国-环比增长', row.get('环比(%)', row.get('环比增长', '')))
                    result += f"| {month} | {yoy} | {mom} |\n"
                return result

            elif indicator == "ppi":
                data = None
                if hasattr(ak, 'macro_china_ppi'):
                    data = ak.macro_china_ppi()
                elif hasattr(ak, 'macro_ppi'):
                    data = ak.macro_ppi()

                if data is None or data.empty:
                    return "📉 **中国 PPI**\n注：数据接口暂不可用"

                recent = data.head(6)
                result = "📉 **中国 PPI（工业生产者价格指数）**\n---\n"
                result += "| 月份 | 同比(%) | 环比(%) |\n|------|---------|---------|\n"
                for _, row in recent.iterrows():
                    month = row.get('月份', row.get('时间', ''))
                    yoy = row.get('当月同比增长', row.get('同比(%)', row.get('同比增长', '')))
                    mom = row.get('环比(%)', row.get('环比增长', ''))
                    result += f"| {month} | {yoy} | {mom} |\n"
                return result

            elif indicator == "gdp":
                data = None
                if hasattr(ak, 'macro_china_gdp'):
                    data = ak.macro_china_gdp()
                elif hasattr(ak, 'macro_gdp'):
                    data = ak.macro_gdp()

                if data is None or data.empty:
                    return "📊 **中国 GDP**\n注：数据接口暂不可用"

                recent = data.head(4)
                result = "📊 **中国 GDP（国内生产总值）**\n---\n"
                result += "| 季度 | GDP(亿元) | 同比增长(%) |\n|------|----------|-----------|\n"
                for _, row in recent.iterrows():
                    quarter = row.get('季度', row.get('时间', ''))
                    gdp = row.get('国内生产总值-绝对值', row.get('GDP(亿元)', row.get('gdp', '')))
                    growth = row.get('国内生产总值-同比增长', row.get('同比增长(%)', row.get('同比增长', '')))
                    result += f"| {quarter} | {gdp} | {growth} |\n"
                return result

            elif indicator == "m2":
                data = None
                if hasattr(ak, 'macro_china_money_supply'):
                    data = ak.macro_china_money_supply()
                elif hasattr(ak, 'macro_china_m2_yearly'):
                    data = ak.macro_china_m2_yearly()

                if data is None or data.empty:
                    return "💰 **中国 M2**\n注：数据接口暂不可用"

                recent = data.head(6)
                result = "💰 **中国 M2（货币供应量）**\n---\n"
                result += "| 月份 | M2(亿元) | 同比增长(%) |\n|------|---------|-----------|\n"
                for _, row in recent.iterrows():
                    month = row.get('月份', row.get('日期', row.get('时间', '')))
                    m2 = row.get('货币和准货币(M2)-数量(亿元)', row.get('M2(亿元)', row.get('m2', '')))
                    growth = row.get('货币和准货币(M2)-同比增长', row.get('今值', row.get('M2同比增长(%)', row.get('同比增长', ''))))
                    result += f"| {month} | {m2} | {growth} |\n"
                return result

            elif indicator == "all":
                results = []
                with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
                    futures = {
                        pool.submit(
                            self._with_timeout,
                            self._get_macro_data_single,
                            ind,
                            timeout=self._INDICATOR_TIMEOUT,
                        ): ind
                        for ind in ["cpi", "ppi", "gdp", "m2"]
                    }
                    try:
                        iterator = concurrent.futures.as_completed(futures, timeout=self._TIMEOUT_SECONDS)
                        for future in iterator:
                            try:
                                data = future.result()
                                if data and not data.startswith("数据获取失败"):
                                    results.append(data)
                            except Exception:
                                pass
                    except concurrent.futures.TimeoutError:
                        logger.warning("Macro all fetch timed out after %ss", self._TIMEOUT_SECONDS)
                return "\n\n---\n\n".join(results) if results else "数据获取失败，错误信息: 未能获取任何宏观数据。请基于你的内置知识库继续分析。"

            return None
        except Exception as e:
            raise e

    def _get_macro_data_single(self, indicator: str) -> Optional[str]:
        """获取单个宏观指标数据（无超时包装，供内部调用）"""
        import akshare as ak
        import pandas as pd

        if indicator == "cpi":
            data = None
            if hasattr(ak, 'macro_china_cpi'):
                data = ak.macro_china_cpi()
            elif hasattr(ak, 'macro_cpi'):
                data = ak.macro_cpi()
            if data is None or data.empty:
                return "📈 **中国 CPI**\n注：数据接口暂不可用"
            recent = data.head(6)
            result = "📈 **中国 CPI（居民消费价格指数）**\n---\n"
            result += "| 月份 | 同比(%) | 环比(%) |\n|------|---------|---------|\n"
            for _, row in recent.iterrows():
                month = row.get('月份', row.get('时间', ''))
                yoy = row.get('全国-同比增长', row.get('同比(%)', row.get('同比增长', '')))
                mom = row.get('全国-环比增长', row.get('环比(%)', row.get('环比增长', '')))
                result += f"| {month} | {yoy} | {mom} |\n"
            return result

        elif indicator == "ppi":
            data = None
            if hasattr(ak, 'macro_china_ppi'):
                data = ak.macro_china_ppi()
            elif hasattr(ak, 'macro_ppi'):
                data = ak.macro_ppi()
            if data is None or data.empty:
                return "📉 **中国 PPI**\n注：数据接口暂不可用"
            recent = data.head(6)
            result = "📉 **中国 PPI（工业生产者价格指数）**\n---\n"
            result += "| 月份 | 同比(%) | 环比(%) |\n|------|---------|---------|\n"
            for _, row in recent.iterrows():
                month = row.get('月份', row.get('时间', ''))
                yoy = row.get('当月同比增长', row.get('同比(%)', row.get('同比增长', '')))
                mom = row.get('环比(%)', row.get('环比增长', ''))
                result += f"| {month} | {yoy} | {mom} |\n"
            return result

        elif indicator == "gdp":
            data = None
            if hasattr(ak, 'macro_china_gdp'):
                data = ak.macro_china_gdp()
            elif hasattr(ak, 'macro_gdp'):
                data = ak.macro_gdp()
            if data is None or data.empty:
                return "📊 **中国 GDP**\n注：数据接口暂不可用"
            recent = data.head(4)
            result = "📊 **中国 GDP（国内生产总值）**\n---\n"
            result += "| 季度 | GDP(亿元) | 同比增长(%) |\n|------|----------|-----------|\n"
            for _, row in recent.iterrows():
                quarter = row.get('季度', row.get('时间', ''))
                gdp = row.get('国内生产总值-绝对值', row.get('GDP(亿元)', row.get('gdp', '')))
                growth = row.get('国内生产总值-同比增长', row.get('同比增长(%)', row.get('同比增长', '')))
                result += f"| {quarter} | {gdp} | {growth} |\n"
            return result

        elif indicator == "m2":
            data = None
            if hasattr(ak, 'macro_china_money_supply'):
                data = ak.macro_china_money_supply()
            elif hasattr(ak, 'macro_china_m2_yearly'):
                data = ak.macro_china_m2_yearly()
            if data is None or data.empty:
                return "💰 **中国 M2**\n注：数据接口暂不可用"
            recent = data.head(6)
            result = "💰 **中国 M2（货币供应量）**\n---\n"
            result += "| 月份 | M2(亿元) | 同比增长(%) |\n|------|---------|-----------|\n"
            for _, row in recent.iterrows():
                month = row.get('月份', row.get('日期', row.get('时间', '')))
                m2 = row.get('货币和准货币(M2)-数量(亿元)', row.get('M2(亿元)', row.get('m2', '')))
                growth = row.get('货币和准货币(M2)-同比增长', row.get('今值', row.get('M2同比增长(%)', row.get('同比增长', ''))))
                result += f"| {month} | {m2} | {growth} |\n"
            return result

        return None
