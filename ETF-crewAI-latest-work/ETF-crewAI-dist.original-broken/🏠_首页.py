"""
全天候宏观轮动配置系统 - 主页仪表盘
"""

import streamlit as st
from config import ETF_LIST, ETF_MAP, ASSET_ALLOCATION, TOTAL_ASSETS, EQUITY_POOL, STRATEGY_RULES, RISK_RULES, INDICATORS
from data_manager import load_positions, load_observations, get_current_quarter
from strategy_engine import get_all_signals, derive_strategy
from datetime import date
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd

st.set_page_config(
    page_title="首页",
    page_icon="🏠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# 侧边栏
st.sidebar.title("📊 全天候宏观轮动")
st.sidebar.markdown(f"**总资产**: {TOTAL_ASSETS}万 | **权益池**: {EQUITY_POOL}万")
st.sidebar.markdown("---")
st.sidebar.markdown("### 📋 使用流程")
st.sidebar.markdown("""
1. 🌅 **盘前观测** → 填写宏观指标
2. 🎯 **策略推导** → 自动出信号
3. 📝 **交易执行** → 记录操作
4. 🛡️ **风控熔断** → 盘后自检
""")
st.sidebar.markdown("---")
st.sidebar.markdown("### ⚡ 快捷操作")
if st.sidebar.button("🔄 刷新数据"):
    st.rerun()

# V2新增：侧边栏季度再平衡倒计时
st.sidebar.markdown("---")
q_info = get_current_quarter()
if q_info["days_until"] > 0:
    if q_info["days_until"] <= 14:
        st.sidebar.error(f"⏰ Q{q_info['quarter']}再平衡: 仅剩 **{q_info['days_until']}天**")
        st.sidebar.caption(f"截止日: {q_info['check_date'].isoformat()}")
    else:
        st.sidebar.info(f"📅 Q{q_info['quarter']}再平衡: 还有 {q_info['days_until']}天")
        st.sidebar.caption(f"截止日: {q_info['check_date'].isoformat()}")
else:
    st.sidebar.success(f"✅ Q{q_info['quarter']}已到再平衡日！请检查仓位偏离度")

# V2新增：侧边栏回测快捷入口
st.sidebar.markdown("---")
st.sidebar.markdown("### 🔬 阈值回测")
st.sidebar.caption("验证核心阈值是否合理（需联网）")
if st.sidebar.button("🚀 运行回测", use_container_width=True, type="primary"):
    st.switch_page("pages/6_📊_业绩归因.py")

# ============================================================
# 主区域: 仪表盘
# ============================================================
st.title("📊 全天候宏观轮动配置系统")
st.caption(f"今日: {date.today().isoformat()} | 铁律: 未填单不交易 | IOPV>0.5%禁买 | 单只≤当前权益敞口30%")

# --- 今日信号总览（表格模式） ---
from data_manager import get_observation_dates
today_str = date.today().isoformat()
observations = load_observations(today_str)
signals = get_all_signals(observations, today_str)
positions = load_positions()

st.markdown("## ⚡ 今日策略信号总览")

signal_rows = []
for etf in ETF_LIST:
    code = etf["code"]
    sig = signals.get(code, {})
    direction = sig.get("direction", "无数据")
    emoji = sig.get("emoji", "⏸️")
    action = sig.get("action", "—")
    detail = sig.get("detail", "—")
    
    pos = positions.get(code, {})
    # 防御性类型检查
    if not isinstance(pos, dict):
        pos = {}
    shares = int(float(pos.get("shares", 0)))
    total_cost = float(pos.get("total_cost", 0))
    last_nav = float(pos.get("last_nav", 0))
    market_value = shares * last_nav if last_nav > 0 else 0
    
    signal_rows.append({
        "编队": etf["team"],
        "代码": code,
        "名称": etf["name"],
        "信号": f"{emoji} {direction}",
        "策略动作": action,
        "详细说明": detail,
        "持仓(份)": f"{shares:,}",
        "市值(万)": f"{market_value/10000:.2f}" if market_value > 0 else "—",
        "目标(万)": f"{etf['target_amt']}",
    })

df_signals = pd.DataFrame(signal_rows)
# 用st.dataframe显示，并按编队排序
st.dataframe(
    df_signals,
    use_container_width=True,
    hide_index=True,
    column_config={
        "信号": st.column_config.TextColumn("信号", width="medium"),
        "策略动作": st.column_config.TextColumn("策略动作", width="medium"),
        "详细说明": st.column_config.TextColumn("详细说明", width="large"),
    }
)

# --- 策略推导详情 ---
st.markdown("---")
st.markdown("## 🎯 策略推导详情（今日观测数据驱动）")

if not observations:
    st.warning("⚠️ 今日尚未填写盘前观测数据，请先前往「盘前观测」页面填写。策略推导需要宏观指标数据。")
else:
    for etf in ETF_LIST:
        code = etf["code"]
        results = derive_strategy(code, observations, today_str)
        team_color = etf.get("color", "#666666")

        # 检查是否有匹配的规则
        has_matched = any(r["matched"] for r in results)

        # 用HTML details/summary实现带彩色标题的折叠面板
        if has_matched:
            summary_color = "#C41E3A"
            summary_weight = "bold"
            status_badge = "<span style='background:#C41E3A; color:#FFF; border-radius:10px; padding:2px 8px; font-size:12px; margin-left:6px;'>🔔 有活跃信号</span>"
        else:
            summary_color = "#888"
            summary_weight = "normal"
            status_badge = "<span style='background:#E0E0E0; color:#666; border-radius:10px; padding:2px 8px; font-size:12px; margin-left:6px;'>⏸️ 静默</span>"

        st.markdown(f"""
        <details {'open' if has_matched else ''}>
            <summary style="font-size:15px; color:{summary_color}; font-weight:{summary_weight}; cursor:pointer; padding:6px 0;">
                ▶ <span style="color:{team_color}; font-weight:bold;">{etf['team']}</span> {ETF_MAP[code]['name']} <span style="color:#888;">({code})</span> {status_badge}
            </summary>
        """, unsafe_allow_html=True)

        for r in results:
            rule = r["rule"]
            matched = r["matched"]

            if matched:
                # ✅ 匹配规则 — 用醒目的彩色卡片
                st.markdown(f"""
                <div style="
                    background: linear-gradient(135deg, #FFF8E1 0%, #FFF3CD 100%);
                    border-left: 5px solid #FF9800;
                    border-radius: 8px; padding: 12px 16px; margin: 6px 0;
                    box-shadow: 0 2px 4px rgba(0,0,0,0.06);
                ">
                    <div style="font-size:17px; color:#E65100; font-weight:bold;">
                        🎯 {rule['emoji']} <b>{rule['trigger']}</b> → <span style="color:#C41E3A;">{rule['direction']}</span>
                    </div>
                    <div style="font-size:14px; color:#555; margin-top:4px;">
                        📋 场景: <b>{rule['scenario']}</b> | 动作: <b>{rule['action']}</b>
                    </div>
                    <div style="font-size:13px; color:#777; margin-top:2px;">
                        💡 {rule['detail']}
                    </div>
                </div>
                """, unsafe_allow_html=True)
            else:
                # ◻️ 未匹配 — 灰色弱化显示
                st.markdown(f"""
                <div style="
                    background: #F5F5F5;
                    border-radius: 6px; padding: 8px 14px; margin: 4px 0;
                    opacity: 0.55;
                ">
                    <span style="color:#999; font-size:14px;">◻️ {rule['trigger']}</span>
                    <span style="color:#BBB; font-size:13px; float:right;">→ {rule['direction']}</span>
                </div>
                """, unsafe_allow_html=True)

        # 关闭details标签
        st.markdown("</details>", unsafe_allow_html=True)

# --- 资产配置概览（饼图联动） ---
st.markdown("---")
st.markdown("## 📊 资产配置概览")

col1, col2 = st.columns(2)

with col1:
    st.markdown("### 大类资产配置")
    # 大类配置饼图
    alloc_labels = list(ASSET_ALLOCATION.keys())
    alloc_values = [v["amount"] for v in ASSET_ALLOCATION.values()]
    alloc_colors = ["#5B9BD5", "#CC0000", "#FFC000"]
    
    fig_alloc = px.pie(
        values=alloc_values,
        names=alloc_labels,
        title=f"大类资产配置 (总资产{TOTAL_ASSETS}万)",
        color_discrete_sequence=alloc_colors,
    )
    fig_alloc.update_traces(
        textposition='inside',
        textinfo='percent+label',
        hovertemplate='<b>%{label}</b><br>金额: %{value}万<br>占比: %{percent}<extra></extra>'
    )
    st.plotly_chart(fig_alloc, use_container_width=True)
    
    # 大类配置文字说明
    for name, info in ASSET_ALLOCATION.items():
        st.markdown(f"- **{name}**: {info['ratio']:.0%} = {info['amount']}万 | {info['note']}")

with col2:
    st.markdown("### 6ETF目标仓位")
    labels = [f"{e['code']} {e['name']}" for e in ETF_LIST]
    values = [e["target_amt"] for e in ETF_LIST]
    colors = [e["color"] for e in ETF_LIST]
    
    fig = px.pie(
        values=values, names=labels,
        title="6ETF目标配置 (权益池33万)",
        color_discrete_sequence=colors,
    )
    fig.update_traces(
        textposition='inside',
        textinfo='percent+label',
        hovertemplate='<b>%{label}</b><br>金额: %{value}万<br>占比: %{percent}<extra></extra>'
    )
    st.plotly_chart(fig, use_container_width=True)

# --- 风控红线提醒（卡片样式） ---
st.markdown("---")
st.markdown("## 🛡️ 风控红线速查")

# 风险等级颜色映射
_risk_level_style = {
    "熔断": {"bg": "#FFEBEE", "border": "#E53935", "icon": "🚨", "text": "#B71C1C"},
    "一级":  {"bg": "#FFF3E0", "border": "#FF9800", "icon": "⚠️", "text": "#E65100"},
    "二级":  {"bg": "#FFF8E1", "border": "#FBC02D", "icon": "🔶", "text": "#F57F17"},
    "日常":  {"bg": "#E3F2FD", "border": "#1976D2", "icon": "📋", "text": "#0D47A1"},
}

# 为每条风控规则分配等级
_risk_levels = {
    "单只ETF仓位上限": "日常",
    "IOPV溢价红线": "一级",
    "单日涨跌幅熔断": "一级",
    "单周涨跌幅熔断": "一级",
    "一级熔断(日内)": "二级",
    "二级熔断(周度)": "二级",
    "不明熔断(尾部)": "熔断",
}

# 用3列网格布局展示风控卡片
risk_cols = st.columns(3)
for idx, (name, rule) in enumerate(RISK_RULES.items()):
    level = _risk_levels.get(name, "日常")
    style = _risk_level_style[level]

    with risk_cols[idx % 3]:
        st.markdown(f"""
        <div style="
            background: {style['bg']};
            border-left: 4px solid {style['border']};
            border-radius: 8px; padding: 14px; margin-bottom: 10px;
            box-shadow: 0 2px 6px rgba(0,0,0,0.08);
        ">
            <div style="font-size:16px; color:{style['text']}; font-weight:bold;">
                {style['icon']} {name}
            </div>
            <div style="font-size:15px; color:#333; font-weight:600; margin-top:6px;">
                📌 规则: {rule['rule']}
            </div>
            <div style="font-size:13px; color:{style['text']}; margin-top:4px;">
                ⚡ 动作: {rule['action']}
            </div>
        </div>
        """, unsafe_allow_html=True)

# --- V2新增：季度再平衡偏离度检查 ---
st.markdown("---")
st.markdown("## ⚖️ 季度再平衡检查")

q_info = get_current_quarter()
st.caption(f"当前: Q{q_info['quarter']} ({q_info['start']} ~ {q_info['end']}) | 再平衡截止日: {q_info['check_date'].isoformat()} | 倒计时: {q_info['days_until']}天")

# 计算实际持仓 vs 目标配比偏离度
deviations = []
total_market_value = 0.0
for etf in ETF_LIST:
    code = etf["code"]
    pos = positions.get(code, {})
    if not isinstance(pos, dict):
        pos = {}
    shares = float(pos.get("shares", 0))
    last_nav = float(pos.get("last_nav", 0))
    if last_nav <= 0:
        last_nav = float(pos.get("avg_price", 0))
    market_value = shares * last_nav
    total_market_value += market_value

if total_market_value > 0:
    for etf in ETF_LIST:
        code = etf["code"]
        pos = positions.get(code, {})
        if not isinstance(pos, dict):
            pos = {}
        shares = float(pos.get("shares", 0))
        last_nav = float(pos.get("last_nav", 0))
        if last_nav <= 0:
            last_nav = float(pos.get("avg_price", 0))
        market_value = shares * last_nav

        actual_pct = market_value / total_market_value
        target_pct = etf["target_pct"]
        deviation = actual_pct - target_pct
        target_amount = etf["target_amt"] * 10000  # 万→元

        need_rebalance = abs(deviation) > 0.05  # 偏离>5%
        deviations.append({
            "ETF": f"{code} {etf['name']}",
            "编队": etf["team"],
            "实际占比": f"{actual_pct:.1%}",
            "目标占比": f"{target_pct:.1%}",
            "偏离": f"{deviation:+.1%}",
            "实际市值(万)": f"{market_value/10000:.2f}",
            "目标市值(万)": f"{etf['target_amt']:.2f}",
            "需调仓": "⚠️ 是" if need_rebalance else "✅ 否",
        })

    df_dev = pd.DataFrame(deviations)
    st.dataframe(df_dev, use_container_width=True, hide_index=True)

    # 检查是否需要再平衡
    needs_rebalance = [d for d in deviations if "⚠️" in d["需调仓"]]
    if needs_rebalance:
        st.warning(f"⚠️ **{len(needs_rebalance)}只ETF偏离目标>5%**，建议在季末前再平衡")
        with st.expander("📋 一键再平衡建议"):
            for d in needs_rebalance:
                actual_m = float(d["实际市值(万)"])
                target_m = float(d["目标市值(万)"])
                diff = target_m - actual_m
                if diff > 0:
                    st.markdown(f"- 📈 **{d['ETF']}**: 需**加仓约{diff:.2f}万**（当前{actual_m:.2f}万→目标{target_m:.2f}万）")
                else:
                    st.markdown(f"- 📉 **{d['ETF']}**: 需**减仓约{abs(diff):.2f}万**（当前{actual_m:.2f}万→目标{target_m:.2f}万）")
    else:
        st.success("✅ 所有ETF持仓偏离度<5%，暂无需再平衡")
else:
    st.info("📝 尚无持仓数据，再平衡检查将在有持仓后生效")

# --- 黑天鹅一票否决权 + 辅助观测指标（紧凑版） ---
st.markdown("---")
st.markdown("## 🦢 黑天鹅一票否决权")

if observations:
    tech_crash = observations.get("tech_earnings_crash", False)
    policy_stim = observations.get("policy_stimulus", False)

    # 黑天鹅状态条：单行紧凑显示
    if tech_crash:
        st.markdown("""
        <div style="background:#D32F2F; border-radius:6px; padding:8px 14px; margin-bottom:8px;">
            <span style="color:#FFF; font-weight:bold; font-size:15px;">🚨 一票否决权已激活！</span>
            <span style="color:#FFCDD2; font-size:13px; margin-left:10px;">科技股财报暴雷 → 禁买进攻型ETF（纳指/恒科/A500）| 仅防御编队可交易</span>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div style="background:#E8F5E9; border-radius:6px; padding:8px 14px; margin-bottom:8px; border:1px solid #A5D6A7;">
            <span style="color:#2E7D32; font-weight:bold; font-size:14px;">✅ 黑天鹅否决权未激活</span>
            <span style="color:#558B2F; font-size:12px; margin-left:10px;">当前无黑天鹅事件，策略正常执行</span>
        </div>
        """, unsafe_allow_html=True)

    # 辅助观测指标：紧凑表格
    aux_items = [
        ("📉 财报暴雷", "⚡ 已触发" if tech_crash else "✅ 正常", "#D32F2F" if tech_crash else "#388E3C"),
        ("🎯 政策强刺激", "⚡ 已触发" if policy_stim else "— 未触发", "#2E7D32" if policy_stim else "#999"),
        ("🔄 相对强弱", str(observations.get("relative_strength_display", "—")), "#1976D2" if observations.get("relative_strength_display", "—") != "—" else "#999"),
        ("🌊 南向资金", str(observations.get("southbound_display", "—")), "#1976D2" if observations.get("southbound_display", "—") != "—" else "#999"),
        ("💱 DXY", str(observations.get("dxy", "—")), "#1976D2" if observations.get("dxy", "—") != "—" else "#999"),
        ("⚠️ IOPV", "⚡ 已触发" if observations.get("iopv_warning", False) else "✅ 正常", "#D32F2F" if observations.get("iopv_warning", False) else "#388E3C"),
    ]
    aux_html = '<div style="display:grid; grid-template-columns:repeat(3,1fr); gap:6px; margin-top:4px;">'
    for label, val, color in aux_items:
        aux_html += f"""<div style="background:#FAFAFA; border-radius:4px; padding:6px 10px; border-left:3px solid {color};">
            <span style="font-size:12px; font-weight:600;">{label}</span>
            <span style="float:right; font-size:12px; font-weight:bold; color:{color};">{val}</span>
        </div>"""
    aux_html += '</div>'
    st.markdown(aux_html, unsafe_allow_html=True)
else:
    st.info("📝 请先在「盘前观测」页面填写数据，辅助指标将在此显示。")

# --- 核心宏观指标阈值速查（表格+重点色） ---
st.markdown("---")
st.markdown("## 📊 核心宏观指标阈值速查")

# 指标表格
table_rows = []
for ind_key, ind_info in INDICATORS.items():
    governs_codes = ind_info.get("governs", [])
    governs_names = [f"{c}({ETF_MAP.get(c, {}).get('name', c)})" for c in governs_codes]
    governs_str = ", ".join(governs_names) if governs_names else "—"

    for th in ind_info["thresholds"]:
        label = th["label"]
        if any(k in label for k in ["压制", "收紧", "衰退", "失效", "过热", "撤退"]):
            status_icon = "🔴"
        elif any(k in label for k in ["宽松", "资产荒", "温和复苏", "因子有效", "温和", "独立进攻"]):
            status_icon = "🟢"
        elif any(k in label for k in ["震荡", "平稳", "观望"]):
            status_icon = "🟡"
        else:
            status_icon = "🔵"

        table_rows.append({
            "指标": ind_info["name"],
            "管辖ETF": governs_str,
            "条件": th["condition"],
            "状态": f"{status_icon} {label}",
        })

df_thresh = pd.DataFrame(table_rows)
st.dataframe(
    df_thresh,
    use_container_width=True,
    hide_index=True,
    column_config={
        "指标": st.column_config.TextColumn("指标", width="small"),
        "管辖ETF": st.column_config.TextColumn("管辖ETF", width="medium"),
        "条件": st.column_config.TextColumn("条件", width="small"),
        "状态": st.column_config.TextColumn("状态", width="small"),
    }
)
