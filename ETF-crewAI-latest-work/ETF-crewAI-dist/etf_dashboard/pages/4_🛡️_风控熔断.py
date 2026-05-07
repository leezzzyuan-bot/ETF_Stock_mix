"""
风控熔断检查 - 每日盘后必检
FIX #9: 风控数据结构化保存，供交易页读取实现硬约束
FIX #10: 30%单票口径改用当前市值/当前权益敞口
FIX #12: 补充单周≥10%熔断
"""

import streamlit as st
from datetime import date
from config import RISK_RULES, DAILY_REFLECTION, EQUITY_POOL, ETF_LIST, ETF_MAP
from data_manager import (
    load_risk_checks, save_risk_check, load_reflections, save_reflection,
    load_positions
)

st.set_page_config(page_title="风控熔断", page_icon="🛡️", layout="wide")

st.title("🛡️ 风控熔断检查")
st.caption("每日盘后必检 | 绝不相信人性，只相信流程")

check_date = st.date_input("📅 检查日期", value=date.today())

# ============================================================
# 一、绝对红线检查
# ============================================================
st.markdown("## 🔴 绝对红线（不可越雷池半步）")

positions = load_positions()

# FIX #10: 单只ETF仓位上限 — 用当前市值/当前权益敞口
st.markdown("### 1. 单只ETF仓位上限 (≤当前权益敞口30%)")

# 编队图标区分
TEAM_ICONS = {"在岸纯防御": "🔵", "在岸质量成长": "🟣", "离岸进攻": "🔴", "在岸核心宽基": "🟢"}

# 计算当前权益敞口（所有持仓市值之和）
# 优先使用仓位管理页保存的 last_nav，缺失时回退到 avg_price
st.caption("⚠️ 请先在仓位管理页填写当日净值，此处优先用 last_nav 计算仓位占比")
total_equity_exposure = 0.0
for code, pos in positions.items():
    shares = pos.get("shares", 0)
    nav = pos.get("last_nav") or pos.get("avg_price", 0)
    mv = shares * nav
    total_equity_exposure += mv

over_limit_codes = []
for code, pos in positions.items():
    etf_info = ETF_MAP.get(code, {})
    etf_name = etf_info.get("name", "")
    etf_team = etf_info.get("team", "")
    team_icon = TEAM_ICONS.get(etf_team, "⚪")
    
    shares = pos.get("shares", 0)
    nav = pos.get("last_nav") or pos.get("avg_price", 0)
    market_value = shares * nav
    
    # FIX #10: 用市值/权益敞口计算
    ratio = market_value / total_equity_exposure if total_equity_exposure > 0 else 0

    # 仓位占比颜色
    if ratio > 0.30:
        ratio_color = "#C62828"
    elif ratio > 0.25:
        ratio_color = "#E65100"
    elif ratio > 0.20:
        ratio_color = "#F57F17"
    else:
        ratio_color = "#2E7D32"

    ratio_str = f"<span style='color:{ratio_color}; font-weight:bold; font-size:15px;'>{ratio:.1%}</span>"

    if ratio > 0.30:
        st.markdown(f"🚫 {team_icon} **{code} {etf_name}** 市值占比 {ratio_str} 超过30%红线！立即减仓！", unsafe_allow_html=True)
        over_limit_codes.append(code)
    elif ratio > 0.25:
        st.markdown(f"⚠️ {team_icon} **{code} {etf_name}** 市值占比 {ratio_str} 接近红线", unsafe_allow_html=True)
    else:
        st.markdown(f"✅ {team_icon} **{code} {etf_name}** 市值占比 {ratio_str}", unsafe_allow_html=True)

st.markdown("### 2. IOPV溢价红线 (>0.5%禁买 — 全标的)")
iopv_pass = st.checkbox("今日所有标的IOPV溢价率均≤0.5%，未触发禁买", value=True)
if not iopv_pass:
    st.error("🚫 有标的IOPV溢价率>0.5%，今日买入操作需要回查！")

st.markdown("### 3. 单日涨跌幅熔断 (≥5%暂停次日买入)")
circuit_trigger = st.checkbox("今日有ETF单日涨跌幅绝对值≥5%", value=False)
circuit_codes_input = ""
if circuit_trigger:
    st.error("🚫 触发微观熔断！明日暂停对应标的买入！")
    circuit_codes_input = st.text_input("触发标的代码（多个用逗号分隔）", placeholder="例: 159941,513180")

# FIX #12: 补充单周≥10%熔断
st.markdown("### 4. 单周涨跌幅熔断 (≥10%暂停次日买入)")
weekly_circuit_trigger = st.checkbox("今日有ETF单周涨跌幅绝对值≥10%", value=False)
weekly_circuit_codes_input = ""
if weekly_circuit_trigger:
    st.error("🚫 触发单周熔断！明日暂停对应标的买入！")
    weekly_circuit_codes_input = st.text_input("单周熔断标的代码（多个用逗号分隔）", placeholder="例: 513180")

st.markdown("---")

# ============================================================
# 二、账户级熔断
# ============================================================
st.markdown("## 🔥 账户级熔断检查")

col1, col2 = st.columns(2)

with col1:
    st.markdown("### 一级熔断（日内）")
    st.markdown("**条件**: 单日净值回撤≥3%")
    daily_drawdown = st.number_input("今日净值回撤(%)", min_value=0.0, max_value=20.0, value=0.0, step=0.1)
    if daily_drawdown >= 3:
        st.error(f"🚫 触发一级熔断！回撤{daily_drawdown}%≥3% → 暂停所有开仓！")
    else:
        st.success(f"✅ 未触发一级熔断 (回撤{daily_drawdown}%)")

with col2:
    st.markdown("### 二级熔断（周度）")
    st.markdown("**条件**: 单周净值回撤≥6%")
    weekly_drawdown = st.number_input("本周累计回撤(%)", min_value=0.0, max_value=30.0, value=0.0, step=0.1)
    if weekly_drawdown >= 6:
        st.error(f"🚫 触发二级熔断！回撤{weekly_drawdown}%≥6% → 持仓降至中性，暂停3日！")
    else:
        st.success(f"✅ 未触发二级熔断 (回撤{weekly_drawdown}%)")

st.markdown("### 不明熔断（尾部风险）")
unknown_circuit = st.checkbox("二级熔断触发 + 宏观数据无法解释", value=False)
if unknown_circuit:
    st.error("🚫 触发不明熔断！全系清仓仅留现金！")

st.markdown("---")

# ============================================================
# 三、盘后三省吾身
# ============================================================
st.markdown("## 🧘 盘后三省吾身")

answers = {}
for q in DAILY_REFLECTION:
    answers[q] = st.text_input(q, key=f"reflect_{q}")

st.markdown("---")

# ============================================================
# 保存
# ============================================================
if st.button("💾 保存风控检查结果", type="primary", use_container_width=True):
    # 解析熔断标的代码
    def _parse_codes(text):
        return [c.strip() for c in text.split(",") if c.strip()]
    
    all_circuit_codes = _parse_codes(circuit_codes_input) + _parse_codes(weekly_circuit_codes_input)
    
    risk_data = {
        "iopv_pass": iopv_pass,
        "circuit_trigger": circuit_trigger,
        "circuit_codes": all_circuit_codes,  # FIX #9: 结构化保存熔断标的
        "daily_circuit_codes": _parse_codes(circuit_codes_input),
        "weekly_circuit_trigger": weekly_circuit_trigger,
        "weekly_circuit_codes": _parse_codes(weekly_circuit_codes_input),
        "daily_drawdown": daily_drawdown,
        "weekly_drawdown": weekly_drawdown,
        "unknown_circuit": unknown_circuit,
        "level1_triggered": daily_drawdown >= 3,
        "level2_triggered": weekly_drawdown >= 6,
        "over_limit_codes": over_limit_codes,  # FIX #10: 保存超限标的
    }
    save_risk_check(check_date.isoformat(), risk_data)
    save_reflection(check_date.isoformat(), answers)
    st.success(f"✅ {check_date.isoformat()} 风控检查已保存！风控数据将自动同步到交易页进行硬约束。")
