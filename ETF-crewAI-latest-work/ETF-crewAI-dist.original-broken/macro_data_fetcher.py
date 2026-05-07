"""
宏观数据自动拉取模块 - 通过AkShare API获取核心宏观指标
设计原则：
1. 自动拉取 + 人工校准模式，API失败不阻塞
2. PMI月度数据自动锁定（当月不重复获取）
3. 所有函数返回统一结构 {value, source, date, error}
"""

import akshare as ak
import pandas as pd
from datetime import date, datetime


def _result(value=None, source="auto", date_str=None, error=None, extra=None):
    """统一返回结构"""
    result = {
        "value": value,
        "source": source,   # "auto" | "manual" | "cached"
        "date": date_str,
        "error": error,
    }
    if extra:
        result.update(extra)
    return result


def fetch_us_bond_10y():
    """获取美国10年期国债收益率（%）
    
    数据源：ak.bond_zh_us_rate() 
    字段：美国国债收益率10年
    """
    try:
        df = ak.bond_zh_us_rate()
        if df is None or df.empty:
            return _result(error="API返回空数据")
        
        latest = df.iloc[-1]
        value = float(latest["美国国债收益率10年"])
        data_date = str(latest["日期"].date()) if hasattr(latest["日期"], "date") else str(latest["日期"])
        
        return _result(value=round(value, 4), source="auto", date_str=data_date)
    except Exception as e:
        return _result(error=f"美债10Y获取失败: {e}")


def fetch_cn_bond_10y():
    """获取中国10年期国债收益率（%）
    
    数据源：ak.bond_zh_us_rate()
    字段：中国国债收益率10年
    """
    try:
        df = ak.bond_zh_us_rate()
        if df is None or df.empty:
            return _result(error="API返回空数据")
        
        latest = df.iloc[-1]
        value = float(latest["中国国债收益率10年"])
        data_date = str(latest["日期"].date()) if hasattr(latest["日期"], "date") else str(latest["日期"])
        
        return _result(value=round(value, 4), source="auto", date_str=data_date)
    except Exception as e:
        return _result(error=f"中债10Y获取失败: {e}")


def fetch_bond_rates():
    """一次性获取美债+中债（避免重复调用bond_zh_us_rate）"""
    try:
        df = ak.bond_zh_us_rate()
        if df is None or df.empty:
            return fetch_us_bond_10y(), fetch_cn_bond_10y()  # fallback won't help but structure preserved
        
        latest = df.iloc[-1]
        data_date = str(latest["日期"].date()) if hasattr(latest["日期"], "date") else str(latest["日期"])
        
        us_value = round(float(latest["美国国债收益率10年"]), 4)
        cn_value = round(float(latest["中国国债收益率10年"]), 4)
        
        us_result = _result(value=us_value, source="auto", date_str=data_date)
        cn_result = _result(value=cn_value, source="auto", date_str=data_date)
        
        return us_result, cn_result
    except Exception as e:
        return _result(error=f"债券收益率获取失败: {e}"), _result(error=f"债券收益率获取失败: {e}")


def fetch_pmi():
    """获取最新制造业PMI
    
    数据源：ak.macro_china_pmi()
    返回：上月PMI + 上上月PMI（策略需要连续2月判断）
    """
    try:
        df = ak.macro_china_pmi()
        if df is None or df.empty:
            return _result(error="API返回空数据")
        
        # PMI按月份降序排列（最新在前）
        pmi_values = []
        for _, row in df.head(2).iterrows():
            val = float(row["制造业-指数"])
            month_str = str(row["月份"])
            pmi_values.append({"value": val, "month": month_str})
        
        if len(pmi_values) >= 2:
            return _result(
                value=pmi_values[0]["value"],      # 上月PMI
                source="auto",
                date_str=pmi_values[0]["month"],
                error=None,
                extra={
                    "pmi_last": pmi_values[0]["value"],
                    "pmi_prev": pmi_values[1]["value"],
                    "pmi_last_month": pmi_values[0]["month"],
                    "pmi_prev_month": pmi_values[1]["month"],
                }
            )
        elif len(pmi_values) == 1:
            return _result(
                value=pmi_values[0]["value"],
                source="auto",
                date_str=pmi_values[0]["month"],
                extra={"pmi_last": pmi_values[0]["value"], "pmi_prev": None}
            )
        else:
            return _result(error="PMI数据不足")
    except Exception as e:
        return _result(error=f"PMI获取失败: {e}")


def fetch_southbound():
    """获取南向资金流向
    
    数据源：ak.stock_hsgt_hist_em(symbol='南向资金')
    返回：最近5日净买额趋势判断
    """
    try:
        df = ak.stock_hsgt_hist_em(symbol="南向资金")
        if df is None or df.empty:
            return _result(error="API返回空数据")
        
        # 取最近5个交易日
        recent = df.tail(5)
        net_buys = recent["当日成交净买额"].astype(float).tolist()
        dates = recent["日期"].astype(str).tolist()
        
        # 判断趋势
        consecutive_inflow = all(v > 0 for v in net_buys[-3:]) if len(net_buys) >= 3 else False
        consecutive_outflow_3d = all(v < 0 for v in net_buys[-3:]) if len(net_buys) >= 3 else False
        
        # 最近1日净买额
        latest_net = net_buys[-1] if net_buys else 0
        latest_date = dates[-1] if dates else ""
        
        # 自动判断状态
        if consecutive_outflow_3d:
            status = "outflow_3d"
            status_display = "连续3日净流出"
        elif consecutive_inflow:
            status = "inflow_policy"  # 简化：连续流入+需人工确认政策利好
            status_display = "连续净流入(需确认政策利好)"
        elif latest_net < 0:
            status = "outflow_tight"  # 简化：需人工确认监管是否收紧
            status_display = "净流出(需确认监管收紧)"
        else:
            status = "neutral"
            status_display = "正常波动"
        
        return _result(
            value=latest_net,
            source="auto",
            date_str=latest_date,
            extra={
                "status": status,
                "status_display": status_display,
                "net_buys_5d": net_buys,
                "consecutive_inflow": consecutive_inflow,
                "consecutive_outflow_3d": consecutive_outflow_3d,
            }
        )
    except Exception as e:
        return _result(error=f"南向资金获取失败: {e}")


def fetch_all():
    """一次性获取所有宏观指标（优化API调用次数）"""
    results = {}
    
    # 美债+中债共用一次API
    us_result, cn_result = fetch_bond_rates()
    results["us_bond_10y"] = us_result
    results["cn_bond_10y"] = cn_result
    
    # PMI
    results["pmi"] = fetch_pmi()
    
    # 南向资金
    results["southbound"] = fetch_southbound()
    
    return results


def fetch_etf_nav(etf_code):
    """获取单只ETF最新净值（盘后更新）
    
    数据源：ak.fund_open_fund_info_em(symbol=code, indicator='单位净值走势')
    返回: {value: 净值, date: 净值日期}
    """
    try:
        df = ak.fund_open_fund_info_em(symbol=etf_code, indicator="单位净值走势")
        if df is None or df.empty:
            return _result(error="API返回空数据")
        
        latest = df.iloc[-1]
        nav = float(latest["单位净值"])
        nav_date = str(latest["净值日期"])[:10]
        
        return _result(value=round(nav, 4), source="auto", date_str=nav_date)
    except Exception as e:
        return _result(error=f"ETF{etf_code}净值获取失败: {e}")


def fetch_all_etf_nav(etf_codes):
    """批量获取多只ETF最新净值"""
    results = {}
    for code in etf_codes:
        results[code] = fetch_etf_nav(code)
    return results


def fetch_dxy():
    """获取美元指数DXY
    
    数据源：尝试多种方式获取
    注：AkShare无直接DXY接口，此处通过USD/CNY汇率间接推断或返回提示
    """
    # 方案1：尝试从外汇市场数据中查找
    try:
        df = ak.fx_spot_quote()
        if df is not None and not df.empty:
            usd_cny_row = df[df["货币对"].str.contains("USD/CNY", na=False)]
            if not usd_cny_row.empty:
                bid = float(usd_cny_row.iloc[0]["买报价"])
                ask = float(usd_cny_row.iloc[0]["卖报价"])
                mid = round((bid + ask) / 2, 4)
                # DXY和USD/CNY大致负相关，这里仅提供汇率参考
                return _result(
                    value=mid,
                    source="auto",
                    date_str=str(date.today()),
                    extra={"note": "此为USD/CNY中间价，非DXY指数。如需精确DXY请手动输入。", "usdcny": mid},
                )
    except Exception:
        pass
    
    # 降级：返回提示信息
    return _result(
        error="AkShare暂无DXY直接接口，请手动输入美元指数(约100~110区间)",
    )


# ============================================================
# CLI测试入口
# ============================================================
if __name__ == "__main__":
    print("=== 宏观数据自动拉取测试 ===\n")
    
    all_data = fetch_all()
    for key, result in all_data.items():
        if result["error"]:
            print(f"❌ {key}: {result['error']}")
        else:
            val = result["value"]
            dt = result.get("date", "")
            src = result["source"]
            print(f"✅ {key}: {val} (来源:{src}, 日期:{dt})")
            if result.get("extra"):
                for k, v in result["extra"].items():
                    print(f"   ↳ {k}: {v}")
