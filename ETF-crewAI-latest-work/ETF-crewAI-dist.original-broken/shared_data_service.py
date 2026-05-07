"""
共享数据服务层 (Shared Data Service)

从 ETF-crewAI 的 ETFTool 和 CacheManager 中抽取的通用数据获取能力，
供 stock-analysis-docs 和 ETF-crewAI 两个项目共享使用。

使用方式:
    from shared_data_service import get_etf_data, get_a_spot_data, get_cache_manager

注意: 本模块需要在 ETF-crewAI 的 .venv 中运行，因为它依赖 AKShare/yfinance
"""

from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

import pandas as pd

# 确保能导入 ETF-crewAI 的模块
import sys
_ETF_CREWAI_ROOT = Path(__file__).resolve().parent.parent
if str(_ETF_CREWAI_ROOT) not in sys.path:
    sys.path.insert(0, str(_ETF_CREWAI_ROOT))

from data.cache_manager import get_cache_manager
from utils.timeouts import run_with_timeout

logger = logging.getLogger(__name__)

# 超时配置
_TIMEOUT_AKSHARE = 30  # AKShare 超时秒数
_TIMEOUT_YFINANCE = 20  # yfinance 超时秒数


def get_etf_data(
    code: str,
    days: int = 30,
    data_type: str = "kline",
    use_cache: bool = True,
) -> Optional[pd.DataFrame]:
    """通用 ETF 数据获取（不依赖 CrewAI 框架）

    三层容错: 缓存 → AKShare → yfinance

    Args:
        code: ETF代码（如 "513180"）
        days: 获取最近N天数据
        data_type: 数据类型（kline/volume）
        use_cache: 是否使用缓存

    Returns:
        DataFrame 或 None（所有数据源均失败时）
    """
    cache = get_cache_manager()
    today = datetime.now().strftime("%Y-%m-%d")

    # 1. 先查缓存（缓存存储的是 DataFrame 的 tail(20) JSON）
    if use_cache:
        cached = cache.get_etf_cache(code, today, data_type)
        if cached and "content" in cached:
            content = cached["content"]
            if content and not content.startswith("数据获取失败"):
                try:
                    if content.startswith("["):
                        data = json.loads(content)
                        if data:
                            df = pd.DataFrame(data)
                            logger.info("ETF缓存命中: %s/%s (%d行)", code, data_type, len(df))
                            return df
                except (json.JSONDecodeError, TypeError, ValueError):
                    pass

    # 2. 尝试 AKShare
    result = run_with_timeout(_fetch_akshare_etf, code, days, data_type, timeout=_TIMEOUT_AKSHARE, logger=logger)
    if result is not None and not result.empty:
        if use_cache:
            _save_to_cache(cache, code, today, data_type, result)
        return result

    # 3. yfinance 兜底
    yf_code = _format_for_yfinance(code)
    result = run_with_timeout(_fetch_yfinance_etf, yf_code, days, timeout=_TIMEOUT_YFINANCE, logger=logger)
    if result is not None and not result.empty:
        if use_cache:
            _save_to_cache(cache, code, today, data_type, result)
        return result

    logger.warning("所有数据源均无法获取 ETF 数据: %s", code)
    return None


def get_a_spot_data() -> Optional[pd.DataFrame]:
    """获取 A 股全量实时行情

    数据来源: AKShare 东方财富实时行情接口

    Returns:
        DataFrame (含代码、名称、最新价、涨跌幅、成交量、成交额、PE、PB等列)
    """
    try:
        import akshare as ak

        logger.info("获取 A 股全量实时行情...")
        df = ak.stock_zh_a_spot_em()
        logger.info("A 股实时行情获取完成, 共 %d 只", len(df))
        return df
    except Exception as e:
        logger.error("获取 A 股实时行情失败: %s", e)
        return None


def get_etf_spot_data(etf_codes: list[str] | None = None) -> Optional[pd.DataFrame]:
    """获取 ETF 实时行情

    Args:
        etf_codes: ETF代码列表，None则返回全部

    Returns:
        DataFrame (含代码、名称、最新价、涨跌幅、成交量、成交额等列)
    """
    try:
        import akshare as ak

        df = ak.fund_etf_spot_em()
        if etf_codes:
            df = df[df["代码"].isin(etf_codes)]
        return df
    except Exception as e:
        logger.error("获取 ETF 实时行情失败: %s", e)
        return None


def get_stock_fundamental(symbol: str) -> dict:
    """获取个股基本面数据（巴菲特15项checklist需要的数据）

    Args:
        symbol: 股票代码（如 "300207"）

    Returns:
        dict 包含 PE, PB, ROE, 毛利率, 净利率, 资产负债率等关键指标
    """
    result = {
        "symbol": symbol,
        "pe": None,          # 市盈率
        "pb": None,          # 市净率
        "roe": None,         # 净资产收益率
        "gross_margin": None,    # 毛利率
        "net_margin": None,      # 净利率
        "debt_ratio": None,      # 资产负债率
        "revenue_growth": None,  # 营收增长率
        "dividend_yield": None,  # 股息率
    }

    try:
        import akshare as ak

        # 获取实时指标 (PE/PB)
        try:
            df = ak.stock_a_indicator_lg(symbol=symbol)
            if not df.empty:
                latest = df.iloc[-1]
                result["pe"] = latest.get("pe")
                result["pb"] = latest.get("pb")
                result["roe"] = latest.get("roe")
                result["gross_margin"] = latest.get("grossprofit_margin")
        except Exception:
            pass

        # 获取财务指标 (ROE/毛利率/资产负债率等)
        try:
            df = ak.stock_financial_analysis_indicator(symbol=symbol, start_year="2022")
            if not df.empty:
                latest = df.iloc[0]
                if result["roe"] is None:
                    result["roe"] = latest.get("净资产收益率")
                if result["gross_margin"] is None:
                    result["gross_margin"] = latest.get("毛利率")
                result["debt_ratio"] = latest.get("资产负债率")
        except Exception:
            pass

        # 获取分红信息
        try:
            df = ak.stock_history_dividend_detail(symbol=symbol, indicator="分红")
            if not df.empty:
                result["dividend_yield"] = len(df)  # 分红次数作为简化的分红记录
        except Exception:
            pass

    except Exception as e:
        logger.error("获取个股基本面数据失败 %s: %s", symbol, e)

    return result


# ======================== 内部函数 ========================

def _fetch_akshare_etf(code: str, days: int, data_type: str) -> pd.DataFrame | None:
    """AKShare 获取 ETF 数据"""
    try:
        import akshare as ak

        if data_type == "kline":
            df = ak.fund_etf_hist_em(symbol=code, adjust="qfq")
            if df.empty:
                return None
            # 验证数据完整性
            required = ["日期", "开盘价", "收盘价", "最高价", "最低价"]
            for col in required:
                if col not in df.columns or df[col].dropna().empty:
                    return None
            return df.tail(days)

        elif data_type == "volume":
            df = ak.fund_etf_hist_em(symbol=code, adjust="qfq")
            if df.empty:
                return None
            return df.tail(days)

    except Exception as e:
        logger.debug("AKShare ETF 获取失败 %s: %s", code, e)
        return None


def _fetch_yfinance_etf(yf_code: str, days: int) -> pd.DataFrame | None:
    """yfinance 获取 ETF 数据（兜底）"""
    try:
        import yfinance as yf

        period_map = {7: "1mo", 30: "3mo", 90: "6mo", 365: "1y"}
        period = period_map.get(days, "3mo")

        df = yf.download(yf_code, period=period, progress=False, auto_adjust=False, threads=False)
        if df.empty:
            return None

        # 处理 MultiIndex 列
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)

        # 标准化列名
        df = df.rename(columns={
            "Open": "开盘价", "Close": "收盘价", "High": "最高价",
            "Low": "最低价", "Volume": "成交量"
        })
        df["日期"] = df.index
        df["涨跌幅"] = df["收盘价"].pct_change() * 100

        return df.tail(days)

    except Exception as e:
        logger.debug("yfinance ETF 获取失败 %s: %s", yf_code, e)
        return None


def _format_for_yfinance(code: str) -> str:
    """自动补全 yfinance 代码格式"""
    if len(code) == 6 and code.isdigit():
        return f"{code}.SS"
    return code


def _save_to_cache(cache, code: str, date: str, data_type: str, df: pd.DataFrame):
    """将 DataFrame 保存到缓存"""
    try:
        data_dict = {
            "content": df.tail(20).to_json(orient="records", force_ascii=False),
            "rows": len(df),
            "date": date,
        }
        cache.set_etf_cache(code, date, data_dict, data_type, expires_days=1)
        logger.debug("已缓存 ETF 数据: %s/%s (%d行)", code, data_type, len(df))
    except Exception as e:
        logger.warning("缓存 ETF 数据失败: %s", e)
