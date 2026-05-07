"""
仓位管理 - 实时追踪持仓明细与加仓历史
"""

import streamlit as st
import traceback
from datetime import date
from config import ETF_LIST, ETF_MAP, EQUITY_POOL
from data_manager import load_positions, load_trades, save_positions
import plotly.express as px
import pandas as pd

st.set_page_config(page_title="仓位管理", page_icon="📦", layout="wide")

st.title("📦 仓位管理")
st.caption("实时追踪持仓 | 自动计算浮盈亏 | 偏差提醒")

# ============================================================
# 数据加载（带防护）
# ============================================================
def _safe_load_positions():
    """安全加载持仓数据，确保返回格式正确"""
    try:
        pos = load_positions()
        if not isinstance(pos, dict):
            return {}
        # 确保所有 key 都是字符串，value 都是 dict
        clean = {}
        for k, v in pos.items():
            if isinstance(k, str) and isinstance(v, dict):
                clean[k] = v
            elif isinstance(k, str):
                # value 不是 dict，重置为默认值
                clean[k] = {"shares": 0, "avg_price": 0.0, "total_cost": 0.0}
        return clean
    except Exception:
        return {}

positions = _safe_load_positions()

# ============================================================
# 一、持仓明细
# ============================================================
st.markdown("## 📊 当前持仓明细")

# 手动输入当前净值（盘后更新）- 每行3个
st.markdown("### 填写当前净值（盘后更新）")

# 获取最近保存日期显示在标题旁
_last_save_date = ""
for etf in ETF_LIST:
    pos = positions.get(etf["code"], {})
    if isinstance(pos, dict):
        t = pos.get("updated", "")
        if t and (not _last_save_date or t > _last_save_date):
            _last_save_date = t
if _last_save_date:
    st.caption(f"上次保存: {_last_save_date}")

# 每行3个ETF净值输入
net_values = {}
TEAM_ICONS = {"在岸纯防御": "🔵", "在岸质量成长": "🟣", "离岸进攻": "🔴", "在岸核心宽基": "🟢"}

for row_start in range(0, len(ETF_LIST), 3):
    row_etfs = ETF_LIST[row_start:row_start + 3]
    cols = st.columns(len(row_etfs))
    for ci, etf in enumerate(row_etfs):
        code = etf["code"]
        pos = positions.get(code, {})
        team_icon = TEAM_ICONS.get(etf["team"], "⚪")

        default_nv = 0.0
        if isinstance(pos, dict):
            try:
                default_nv = float(pos.get("last_nav", 0.0))
            except (TypeError, ValueError):
                default_nv = 0.0

        with cols[ci]:
            st.markdown(f"<span style='color:#1F4E79; font-weight:bold; font-size:14px;'>{team_icon} {code}</span> <span style='color:#666; font-size:13px;'>{etf['name']}</span>", unsafe_allow_html=True)
            nv = st.number_input(
                f"净值_{code}",
                min_value=0.0, value=default_nv, step=0.0001, format="%.4f",
                key=f"nav_{code}",
                label_visibility="collapsed"
            )
            net_values[code] = nv

# 保存净值
if st.button("💾 保存当前净值", type="primary"):
    try:
        for code, nv in net_values.items():
            if not isinstance(code, str):
                continue
            if code not in positions:
                positions[code] = {"shares": 0, "avg_price": 0.0, "total_cost": 0.0}
            positions[code]["last_nav"] = float(nv)
            positions[code]["updated"] = date.today().isoformat()
        save_positions(positions)
        st.success("✅ 净值数据已保存！")
        st.rerun()
    except Exception as e:
        st.error(f"❌ 保存失败: {e}")
        st.code(traceback.format_exc())

st.markdown("---")

# 持仓表格（带颜色区分）
st.markdown("### 持仓总览")

table_data = []
total_market_value = 0.0

def _safe_get(pos, key, default=0):
    """安全从 pos dict 中获取数值"""
    if not isinstance(pos, dict):
        return default
    try:
        val = pos.get(key, default)
        return float(val) if val is not None else default
    except (TypeError, ValueError):
        return default

for etf in ETF_LIST:
    code = etf["code"]
    pos = positions.get(code, {})
    shares = int(_safe_get(pos, "shares", 0))
    avg_price = _safe_get(pos, "avg_price", 0.0)
    cost_price = _safe_get(pos, "cost_price") or _safe_get(pos, "avg_price") or 0.0
    total_cost = _safe_get(pos, "total_cost", 0.0)
    nav = float(net_values.get(code, 0.0))

    market_value = shares * nav if nav > 0 else 0.0
    # 浮盈亏 = 当前市值 - 总成本（总成本=份额×成本单价）
    if shares > 0 and total_cost > 0 and nav > 0:
        pnl = round(market_value - total_cost, 2)
        pnl_pct = round(pnl / total_cost * 100, 2)
    else:
        pnl = 0.0
        pnl_pct = 0.0
    deviation = (market_value / 10000) - etf["target_amt"] if market_value > 0 else -etf["target_amt"]

    total_market_value += market_value

    # 盈亏颜色：红涨绿跌（中国股市惯例）
    if pnl > 0:
        pnl_emoji = "🔴"  # 红色=盈利（中国惯例）
        pnl_color = "#C41E3A"  # 红色表示盈利
    elif pnl < 0:
        pnl_emoji = "🟢"  # 绿色=亏损（中国惯例）
        pnl_color = "#228B22"  # 绿色表示亏损
    else:
        pnl_emoji = "⚪"
        pnl_color = "#888888"

    pnl_str = f"{pnl_emoji} ¥{abs(pnl):,.2f}"
    pnl_pct_str = f"{pnl_pct:+.2f}%"
    dev_str = f"{deviation:+.2f}"

    table_data.append({
        "代码": code,
        "名称": etf["name"],
        "编队": etf["team"],
        "持仓份额": f"{shares:,}",
        "买入均价": f"¥{avg_price:.4f}",
        "成本单价": f"¥{cost_price:.4f}",
        "总成本": f"¥{total_cost:,.2f}",
        "当前净值": f"¥{nav:.4f}",
        "当前市值": f"¥{market_value:,.2f}",
        "浮盈亏": pnl_str,
        "盈亏%": pnl_pct_str,
        "目标(万)": f"{etf['target_amt']}",
        "偏差(万)": dev_str,
    })

if table_data:
    df = pd.DataFrame(table_data)

    # 用HTML渲染浮盈亏列，让正负值颜色一目了然（中国股市：红涨绿跌）
    def _render_pnl(val):
        """渲染浮盈亏为带颜色的HTML"""
        # 解析字符串: "🔴 ¥1,834.30" = 盈利(红) 或 "🟢 ¥2,752.80" = 亏损(绿)
        if "🟢" in val:  # 绿色emoji → 亏损
            return f'<span style="color:#228B22; font-weight:bold;">{val}</span>'
        elif "🔴" in val:  # 红色emoji → 盈利
            return f'<span style="color:#C41E3A; font-weight:bold;">{val}</span>'
        else:
            return val

    def _render_pct(val):
        """渲染盈亏%"""
        if val.startswith("-") or "-12" in val or "-0" in val:  # 负数
            return f'<span style="color:#228B22; font-weight:bold;">{val}</span>'
        elif val.startswith("+"):  # 正数
            return f'<span style="color:#C41E3A; font-weight:bold;">{val}</span>'
        return val

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "代码": st.column_config.TextColumn("代码", width="small"),
            "名称": st.column_config.TextColumn("名称", width="small"),
            "编队": st.column_config.TextColumn("编队", width="small"),
            "持仓份额": st.column_config.TextColumn("持仓份额", width="small"),
            "买入均价": st.column_config.TextColumn("买入均价", width="small"),
            "成本单价": st.column_config.TextColumn("成本单价", width="small"),
            "总成本": st.column_config.TextColumn("总成本", width="small"),
            "当前净值": st.column_config.TextColumn("当前净值", width="small"),
            "当前市值": st.column_config.TextColumn("当前市值", width="small"),
            "浮盈亏": st.column_config.TextColumn("浮盈亏", width="small"),
            "盈亏%": st.column_config.TextColumn("盈亏%", width="small"),
            "目标(万)": st.column_config.TextColumn("目标(万)", width="small"),
            "偏差(万)": st.column_config.TextColumn("偏差(万)", width="small"),
        },
    )

# 汇总
def _safe_total_cost(positions, code):
    try:
        pos = positions.get(code, {})
        if isinstance(pos, dict):
            return float(pos.get("total_cost", 0))
    except (TypeError, ValueError):
        pass
    return 0.0

total_pnl = total_market_value - sum(_safe_total_cost(positions, e["code"]) for e in ETF_LIST)
if total_pnl >= 0:
    pnl_emoji = "🔴"  # 红色=盈利（中国惯例）
    pnl_color = "#C41E3A"  # 盈利=红色
    pnl_sign = "+"
else:
    pnl_emoji = "🟢"  # 绿色=亏损（中国惯例）
    pnl_color = "#228B22"  # 亏损=绿色
    pnl_sign = ""

st.markdown(f"""
<div style="
    background: linear-gradient(135deg, #F5F7FA 0%, #E8ECF1 100%);
    border-radius: 10px; padding: 16px 20px; margin-top: 12px;
    border-left: 5px solid {'#C41E3A' if total_pnl >= 0 else '#228B22'};
">
    <span style="font-size:16px; color:#333;">
        <b>权益池总市值</b>: ¥{total_market_value:,.2f} ({total_market_value/10000:.2f}万)
        &nbsp;|&nbsp;
        <b>目标</b>: {EQUITY_POOL}万
        &nbsp;|&nbsp;
        <b style="color:{pnl_color}; font-size:18px;">总浮盈亏: {pnl_emoji} ¥{pnl_sign}{abs(total_pnl):,.2f}</b>
        <span style="color:{pnl_color}; font-weight:bold;"> ({total_pnl/sum(_safe_total_cost(positions, e['code']) for e in ETF_LIST)*100:+.2f}% )</span>
    </span>
</div>
""", unsafe_allow_html=True)

# ============================================================
# 二、可视化
# ============================================================
st.markdown("---")
st.markdown("## 📈 可视化分析")

col1, col2 = st.columns(2)

with col1:
    st.markdown("### 目标 vs 实际仓位")
    chart_data = []
    for etf in ETF_LIST:
        code = etf["code"]
        pos = positions.get(code, {})
        nav = float(net_values.get(code, 0.0))
        shares = int(_safe_get(pos, "shares", 0))
        actual = (shares * nav / 10000) if nav > 0 else 0.0
        chart_data.append({
            "ETF": f"{code} {etf['name']}",
            "目标": etf["target_amt"],
            "实际": round(actual, 2),
        })

    # 检查是否有实际持仓数据
    has_actual = any(d["实际"] > 0 for d in chart_data)

    if chart_data:
        df_chart = pd.DataFrame(chart_data)
        fig = px.bar(
            df_chart, x="ETF", y=["目标", "实际"], barmode="group",
            title="目标 vs 实际仓位 (万)",
            color_discrete_map={"目标": "#2E75B6", "实际": "#C41E3A"},
        )
        fig.update_traces(
            hovertemplate="<b>%{x}</b><br>金额: %{y:.2f}万<extra></extra>"
        )
        fig.update_layout(
            yaxis_title="金额(万元)",
            xaxis_title="",
            legend_title_text="类型",
            font=dict(size=13),
        )
        st.plotly_chart(fig, use_container_width=True)

        if not has_actual:
            st.caption("💡 当前所有ETF实际仓位为0，仅显示目标线。请填写净值后查看实际仓位。")

with col2:
    st.markdown("### 持仓占比")
    pie_data = []
    for etf in ETF_LIST:
        code = etf["code"]
        pos = positions.get(code, {})
        nav = float(net_values.get(code, 0.0))
        shares = int(_safe_get(pos, "shares", 0))
        actual = shares * nav / 10000 if nav > 0 else 0.0
        if actual > 0:
            pie_data.append({"ETF": f"{code} {etf['name']}", "金额(万)": round(actual, 2)})

    if pie_data:
        df_pie = pd.DataFrame(pie_data)
        fig2 = px.pie(df_pie, values="金额(万)", names="ETF", title="当前持仓分布")
        st.plotly_chart(fig2, use_container_width=True)
    else:
        st.info("暂无持仓数据，请先在下方初始化持仓")

# ============================================================
# 三、初始化持仓（首次使用）
# ============================================================
st.markdown("---")
st.markdown("## 🔧 初始化/修改持仓")

with st.expander("点击展开持仓初始化面板"):
    st.warning("⚠️ 此操作会覆盖现有持仓数据，请谨慎操作！")
    st.info("""💡 **字段说明**：
- **份额**: 当前持有数量（减仓后自动减少）
- **买入均价**: 你的加权平均买入价（仅作参考，不影响浮盈亏计算）
- **成本单价**: 券商用于计算浮盈亏的成本基准价（**以此为准算盈亏**）
- ⚠️ 两者不同是因为分红再投、配息等因素会改变券商成本""")

    init_cols = st.columns(3)
    init_data = {}
    for i, etf in enumerate(ETF_LIST):
        with init_cols[i % 3]:
            code = etf["code"]
            pos = positions.get(code, {})
            if not isinstance(pos, dict):
                pos = {}
            old_shares = int(_safe_get(pos, "shares", 0))
            old_avg = _safe_get(pos, "avg_price") or _safe_get(pos, "cost_price", 0.0)
            old_cost = _safe_get(pos, "cost_price", old_avg)  # 兼容旧数据无cost_price

            st.markdown(f"**{code} {etf['name']}**")
            s = st.number_input("份额", value=old_shares, min_value=0, step=100, key=f"init_s_{code}")
            c = st.number_input("买入均价(参考)", value=old_avg, min_value=0.0, step=0.001, format="%.4f", key=f"init_c_{code}")
            cp = st.number_input("成本单价(用于算盈亏)", value=max(old_cost, old_avg), min_value=0.0, step=0.001, format="%.4f",
                                key=f"init_cp_{code}", help="券商计算浮盈亏用的成本价，通常≤买入均价")
            init_data[code] = (s, c, cp)

    if st.button("💾 保存持仓数据"):
        new_positions = {}
        for code, (s, c, cp) in init_data.items():
            new_positions[code] = {
                "shares": s,
                "avg_price": c,
                "cost_price": cp,
                "total_cost": round(s * cp, 2),   # 用成本单价×份额 = 总成本
                "last_nav": float(net_values.get(code, c)),
                "updated": date.today().isoformat(),
            }
        save_positions(new_positions)
        st.success("✅ 持仓数据已保存！")
        st.rerun()
