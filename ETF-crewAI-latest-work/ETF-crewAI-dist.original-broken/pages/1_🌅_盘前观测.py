"""
盘前观测数据 - 每日9:00前填写
V2: 新增AkShare自动拉取 + 人工校准模式
"""

import streamlit as st
from datetime import date
from config import ETF_LIST, ETF_MAP
from data_manager import load_observations, save_observations, get_observation_dates
from macro_data_fetcher import fetch_all, fetch_all_etf_nav, fetch_dxy
from strategy_engine import log_attribution

st.set_page_config(page_title="盘前观测", page_icon="🌅", layout="wide")

st.title("🌅 盘前观测数据")
st.caption("每日9:00前填写 | 填完后自动驱动策略推导 | 🤖 支持自动获取宏观数据")

# --- 日期选择 ---
col_date1, col_date2 = st.columns([1, 3])
with col_date1:
    obs_date = st.date_input("📅 观测日期", value=date.today())

with col_date2:
    hist_dates = get_observation_dates()
    if hist_dates:
        st.markdown(f"已有记录日期: {', '.join(hist_dates[:10])}")

# 加载数据
obs = load_observations(obs_date.isoformat())

st.markdown("---")

# ============================================================
# 🤖 一键自动获取宏观数据
# ============================================================
st.markdown("## 🤖 自动获取宏观数据")
st.caption("点击下方按钮自动从AkShare拉取最新美债/中债/PMI/南向资金数据，自动填入下方表单。API失败时降级为手动输入。")

# 初始化session_state
if "auto_data" not in st.session_state:
    st.session_state.auto_data = None

if st.button("🔄 一键获取最新宏观数据", type="primary", use_container_width=True):
    with st.spinner("正在从AkShare获取数据..."):
        st.session_state.auto_data = fetch_all()
    
    results = st.session_state.auto_data
    success_count = sum(1 for v in results.values() if not v.get("error"))
    fail_count = sum(1 for v in results.values() if v.get("error"))
    
    if success_count > 0:
        st.success(f"✅ 成功获取 {success_count} 项数据" + (f"，{fail_count}项失败需手动填写" if fail_count > 0 else ""))
    else:
        st.error("❌ 所有数据获取失败，请手动填写")

# 显示自动获取结果摘要
if st.session_state.auto_data:
    results = st.session_state.auto_data
    cols = st.columns(4)
    items = [
        ("🇺🇸 美债10Y", results.get("us_bond_10y", {})),
        ("🇨🇳 中债10Y", results.get("cn_bond_10y", {})),
        ("📊 PMI", results.get("pmi", {})),
        ("🌊 南向资金", results.get("southbound", {})),
    ]
    for idx, (label, result) in enumerate(items):
        with cols[idx]:
            if result.get("error"):
                st.markdown(f"<div style='background:#FFEBEE; border-radius:6px; padding:8px; border-left:3px solid #E53935;'><b>{label}</b><br/><span style='color:#C62828; font-size:12px;'>❌ {result['error'][:30]}</span></div>", unsafe_allow_html=True)
            else:
                val = result.get("value", "—")
                dt = result.get("date", "")
                st.markdown(f"<div style='background:#E8F5E9; border-radius:6px; padding:8px; border-left:3px solid #2E7D32;'><b>{label}</b><br/><span style='color:#1B5E20; font-size:16px; font-weight:bold;'>{val}</span><br/><span style='color:#558B2F; font-size:11px;'>🤖 {dt}</span></div>", unsafe_allow_html=True)

st.markdown("---")

# ============================================================
# 一、核心宏观指标
# ============================================================
st.markdown("## 一、核心宏观指标（每日必填）")

# 从自动获取数据中提取默认值
auto = st.session_state.auto_data or {}
auto_us = auto.get("us_bond_10y", {})
auto_cn = auto.get("cn_bond_10y", {})
auto_pmi = auto.get("pmi", {})
auto_sb = auto.get("southbound", {})

col1, col2 = st.columns(2)

with col1:
    st.markdown("### 🌍 全球分母（离岸定价锚）")
    
    # 美债10Y：优先用自动获取值，其次用已有观测值
    us_bond_default = float(auto_us.get("value", obs.get("us_bond_10y", 4.3))) if not auto_us.get("error") else float(obs.get("us_bond_10y", 4.3))
    us_bond_source = "🤖 自动" if not auto_us.get("error") and auto_us.get("value") is not None else "✋ 手动"
    
    us_bond = st.number_input(
        f"🇺🇸 美债10Y收益率 (%) [{us_bond_source}]",
        min_value=0.0, max_value=10.0, value=us_bond_default,
        step=0.01, format="%.2f",
        help="压制线4.3% / 宽松线4.0%"
    )
    
    # 自动判定状态
    if us_bond > 4.3:
        st.error(f"🔴 美债{us_bond}% > 4.3%强压制线 → 离岸双雄锁仓/暂停")
    elif us_bond >= 4.0:
        st.warning(f"🟡 美债{us_bond}% 在4.0%-4.3%震荡区 → 仅小额定投")
    else:
        st.success(f"🟢 美债{us_bond}% < 4.0%宽松线 → 可正常加仓")
    
    fed_policy = st.selectbox(
        "美联储货币政策方向",
        ["降息周期", "维持不变", "加息周期", "不确定"],
        index=["降息周期", "维持不变", "加息周期", "不确定"].index(obs.get("fed_policy", "维持不变"))
    )

with col2:
    st.markdown("### 🇨🇳 国内分母（在岸流动性锚）")
    
    # 中债10Y：优先用自动获取值
    cn_bond_default = float(auto_cn.get("value", obs.get("cn_bond_10y", 1.7))) if not auto_cn.get("error") else float(obs.get("cn_bond_10y", 1.7))
    cn_bond_source = "🤖 自动" if not auto_cn.get("error") and auto_cn.get("value") is not None else "✋ 手动"
    
    cn_bond = st.number_input(
        f"🇨🇳 中债10Y收益率 (%) [{cn_bond_source}]",
        min_value=0.0, max_value=5.0, value=cn_bond_default,
        step=0.01, format="%.2f",
        help="基准1.8% / 警戒2.0%"
    )
    
    if cn_bond < 1.8:
        st.success(f"🟢 中债{cn_bond}% < 1.8%资产荒 → 纯防御双雄绝对锁仓")
    elif cn_bond <= 2.0:
        st.warning(f"🟡 中债{cn_bond}% 在1.8%-2.0%平稳期 → 维持不动")
    else:
        st.error(f"🔴 中债{cn_bond}% > 2.0%收紧 → 纯防御双雄分批撤退")

st.markdown("---")

col3, col4 = st.columns(2)

with col3:
    st.markdown("### 🏭 国内分子（基本面锚）")
    
    # PMI自动获取逻辑：月度数据自动锁定
    pmi_auto_last = auto_pmi.get("pmi_last") if not auto_pmi.get("error") else None
    pmi_auto_prev = auto_pmi.get("pmi_prev") if not auto_pmi.get("error") else None
    pmi_auto_month = auto_pmi.get("pmi_last_month", "") if not auto_pmi.get("error") else ""
    
    # 检查当月是否已有PMI记录（锁定机制）
    existing_pmi_month = obs.get("pmi_auto_month", "")
    pmi_locked = existing_pmi_month == pmi_auto_month and existing_pmi_month != ""
    
    if pmi_auto_last is not None:
        st.info(f"🤖 AkShare最新PMI: 上月={pmi_auto_last}({pmi_auto_month}), 上上月={pmi_auto_prev}")
    
    if pmi_locked:
        st.success(f"🔒 PMI已锁定（{pmi_auto_month}数据），如需修改请先清除今日观测记录")

    def _coerce_float(value):
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    def _get_historical_obs(before_date):
        dates = [d for d in get_observation_dates() if d < before_date.isoformat()]
        return [(d, load_observations(d)) for d in dates]

    def _find_latest_pmi(before_date):
        for _, hist_obs in _get_historical_obs(before_date):
            value = _coerce_float(hist_obs.get("pmi_last") or hist_obs.get("pmi"))
            if value is not None and value >= 40.0:
                return value
        return 49.5

    def _find_previous_pmi(before_date, current_value):
        for _, hist_obs in _get_historical_obs(before_date):
            hist_last = _coerce_float(hist_obs.get("pmi_last") or hist_obs.get("pmi"))
            hist_prev = _coerce_float(hist_obs.get("pmi_prev"))
            if hist_last is not None and hist_prev is not None and round(hist_last, 2) == round(current_value, 2):
                return hist_prev

        for _, hist_obs in _get_historical_obs(before_date):
            hist_last = _coerce_float(hist_obs.get("pmi_last") or hist_obs.get("pmi"))
            if hist_last is not None and hist_last >= 40.0 and round(hist_last, 2) != round(current_value, 2):
                return hist_last

        return 49.5

    obs_dt_for_pmi = obs_date if isinstance(obs_date, date) else date.today()
    
    # 默认值优先级：自动获取 > 已有观测 > 历史推断
    if pmi_auto_last is not None:
        last_month_default = float(pmi_auto_last)
    else:
        last_month_default = float(obs.get("pmi_last", _find_latest_pmi(obs_dt_for_pmi)))
    
    if pmi_auto_prev is not None:
        two_months_ago_default = float(pmi_auto_prev)
    else:
        two_months_ago_default = float(obs.get("pmi_prev", _find_previous_pmi(obs_dt_for_pmi, last_month_default)))

    pmi_col1, pmi_col2 = st.columns(2)
    with pmi_col1:
        pmi_last = st.number_input(
            "📊 上月制造业PMI",
            min_value=40.0, max_value=55.0,
            value=last_month_default,
            step=0.01, format="%.2f",
            help="上月公布的PMI（如2026年4月填3月数据）",
            disabled=pmi_locked,
        )
    with pmi_col2:
        pmi_prev = st.number_input(
            "📊 上上月制造业PMI",
            min_value=40.0, max_value=55.0,
            value=two_months_ago_default,
            step=0.01, format="%.2f",
            help="上上月公布的PMI（策略需连续2月≥50判断）",
            disabled=pmi_locked,
        )

    pmi_delta = round(pmi_last - pmi_prev, 2)
    pmi_source = "🤖 自动" if pmi_auto_last is not None else "✋ 手动"
    st.markdown(f"📈 **PMI环比增幅**: {pmi_delta:+.2f} 个百分点 （自动计算: {pmi_last} − {pmi_prev}） [{pmi_source}]")

    pmi_consec = pmi_last >= 50.0 and pmi_prev >= 50.0

    if pmi_last >= 50:
        if pmi_delta <= 0.3:
            msg = f"🟢 上月PMI={pmi_last} 温和复苏（增幅{pmi_delta:+.2f}百分点）→ A500阶梯加仓/159758豁免"
            if pmi_consec:
                msg += f"\n✅ **PMI连续2月≥50（{pmi_prev}→{pmi_last}）→ A500全面进攻！**"
            else:
                msg += f"\n⚠️ 上上月PMI={pmi_prev}<50，连续2月条件未满足"
            st.success(msg)
        elif pmi_delta > 0.5:
            msg = f"🔴 上月PMI={pmi_last} 过热跳升{pmi_delta:+.2f}百分点 → A500满仓突击/防御撤退"
            if pmi_consec:
                msg += f"\n✅ **PMI连续2月≥50（{pmi_prev}→{pmi_last}）→ 过热轨道确认！**"
            else:
                msg += f"\n⚠️ 上上月PMI={pmi_prev}<50，连续2月条件未满足，暂按中间态处理"
            st.error(msg)
        else:
            st.warning(f"🟡 上月PMI={pmi_last} 增幅{pmi_delta:+.2f}百分点 中间态(0.3~0.5) → 需人工判断")
    else:
        if pmi_prev >= 50:
            st.warning(f"⚠️ 上月PMI={pmi_last}跌破50，上上月{pmi_prev}≥50，连续性中断")
        else:
            st.info(f"⚪ 上月PMI={pmi_last} < 50 衰退区（上上月{pmi_prev}）→ A500观望")

with col4:
    st.markdown("### 🔬 微观结构指标")
    
    # 相对强弱选项（V2: 新增4周/6周选项）
    rs_options = [
        "—请选择—", 
        "跑赢A500", 
        "连续1周跑输", 
        "连续2周跑输(预警)",
        "连续4周跑输(橙色预警)", 
        "连续6周+跑输幅度>3%(触发减仓)",
    ]
    rs_default = obs.get("relative_strength_display", "—请选择—")
    # 兼容旧值映射
    if rs_default == "连续2周跑输(触发斩仓)":
        rs_default = "连续2周跑输(预警)"
    if rs_default not in rs_options:
        rs_default = "—请选择—"
    
    relative_strength = st.selectbox(
        "159758 vs A500 相对强弱",
        rs_options,
        index=rs_options.index(rs_default)
    )
    
    # 南向资金：自动获取结果作为参考
    sb_auto = auto_sb.get("status_display", "") if not auto_sb.get("error") else ""
    sb_hint = f"（🤖 自动判断: {sb_auto}）" if sb_auto else ""
    
    southbound = st.selectbox(
        f"南向资金方向 {sb_hint}",
        ["—请选择—", "持续净流入+政策利好", "正常波动", "连续流出+监管收紧", "连续3日净流出"],
        index=["—请选择—", "持续净流入+政策利好", "正常波动", "连续流出+监管收紧", "连续3日净流出"].index(
            obs.get("southbound_display", "—请选择—")
        )
    )

st.markdown("---")

# ============================================================
# 🆕 ETF当前净值一键获取（V2新增）
# ============================================================
st.markdown("## 💰 ETF 当前净值（盘后更新）")
st.caption("点击按钮自动获取6只ETF的最新净值，更新到持仓数据中")

if "etf_nav_data" not in st.session_state:
    st.session_state.etf_nav_data = None

col_nav_btn, col_nav_hint = st.columns([1, 3])
with col_nav_btn:
    fetch_nav = st.button("🔄 一键获取6只ETF净值", type="secondary", use_container_width=True)
with col_nav_hint:
    st.caption("数据源: 天天基金(fund_open_fund_info_em) | 每个交易日盘后更新")

if fetch_nav:
    with st.spinner("正在从天天基金获取最新净值..."):
        codes = [etf["code"] for etf in ETF_LIST]
        st.session_state.etf_nav_data = fetch_all_etf_nav(codes)
    
    nav_results = st.session_state.etf_nav_data
    nav_ok = sum(1 for v in nav_results.values() if not v.get("error"))
    nav_fail = sum(1 for v in nav_results.values() if v.get("error"))
    
    if nav_ok > 0:
        st.success(f"✅ 获取到 {nav_ok} 只ETF净值" + (f"，{nav_fail}只失败" if nav_fail > 0 else ""))
    else:
        st.error("❌ 所有净值获取失败，请手动输入")

# 显示净值结果表格
if st.session_state.etf_nav_data:
    nav_results = st.session_state.etf_nav_data
    nav_cols = st.columns(3)  # 3列 × 2行 = 6只
    for idx, etf in enumerate(ETF_LIST):
        code = etf["code"]
        result = nav_results.get(code, {})
        with nav_cols[idx % 3]:
            if result.get("error"):
                st.markdown(f"""
                <div style='background:#FFEBEE; border-radius:6px; padding:8px; border-left:3px solid #E53935;'>
                    <b>{code} {etf['name']}</b><br/>
                    <span style='color:#C62828; font-size:12px;'>❌ {result['error'][:25]}</span>
                </div>""", unsafe_allow_html=True)
            else:
                nav_val = result.get("value", "—")
                nav_dt = result.get("date", "")
                st.markdown(f"""
                <div style='background:#E8F5E9; border-radius:6px; padding:8px; border-left:3px solid #2E7D32;'>
                    <b>{code} {etf['name']}</b><br/>
                    <span style='color:#1B5E20; font-size:18px; font-weight:bold;'>{nav_val}</span><br/>
                    <span style='color:#558B2F; font-size:11px;'>📅 {nav_dt}</span>
                </div>""", unsafe_allow_html=True)

st.markdown("---")

# ============================================================
# 二、黑天鹅一票否决权 + 辅助观测指标（全宽横向布局）
# ============================================================
st.markdown("## 二、黑天鹅一票否决权 + 辅助观测指标")

st.markdown("#### 🦢 一票否决权（当日触发检查）")

cb_col1, cb_col2 = st.columns(2)
with cb_col1:
    tech_crash = st.checkbox(
        "🛑 分子端崩盘: 美股科技股财报暴雷 / 纳指单日跌>2%",
        value=obs.get("tech_earnings_crash", False)
    )
with cb_col2:
    policy_stim = st.checkbox(
        "🚀 国家级强刺激: 发改委/央行超万亿超常规刺激",
        value=obs.get("policy_stimulus", False)
    )

if tech_crash:
    st.markdown("""
    <div style="background:#D32F2F; border-radius:6px; padding:8px 14px;">
        <span style="color:#FFF; font-weight:bold; font-size:14px;">🚨 一票否决权已激活！</span>
        <span style="color:#FFCDD2; font-size:12px; margin-left:6px;">禁买进攻型ETF，仅防御编队可交易</span>
    </div>
    """, unsafe_allow_html=True)
elif policy_stim:
    st.markdown("""
    <div style="background:#2E7D32; border-radius:6px; padding:8px 14px;">
        <span style="color:#FFF; font-weight:bold; font-size:14px;">🚀 强刺激已触发！</span>
        <span style="color:#C8E6C9; font-size:12px; margin-left:6px;">A500获紧急右侧满仓权(override)</span>
    </div>
    """, unsafe_allow_html=True)
else:
    st.markdown("""
    <div style="background:#E8F5E9; border-radius:6px; padding:8px 14px; border:1px solid #A5D6A7;">
        <span style="color:#2E7D32; font-weight:bold; font-size:13px;">✅ 黑天鹅否决权：未激活</span>
        <span style="color:#558B2F; font-size:11px; margin-left:6px;">策略正常执行</span>
    </div>
    """, unsafe_allow_html=True)

st.markdown("#### 📋 辅助观测指标")

# V2新增：DXY自动获取
dxy_auto = None
if "dxy_auto_data" not in st.session_state:
    st.session_state.dxy_auto_data = None

aux_top1, aux_top2 = st.columns([3, 1])
with aux_top1:
    pass  # 占位
with aux_top2:
    if st.button("🔄 获取DXY", use_container_width=True, help="尝试自动获取美元指数（AkShare无直接DXY接口，可能仅返回USD/CNY参考值）"):
        with st.spinner("获取汇率数据..."):
            dxy_auto_result = fetch_dxy()
            st.session_state.dxy_auto_data = dxy_auto_result
        if dxy_auto_result.get("error"):
            st.warning(f"⚠️ {dxy_auto_result['error']}")
        else:
            st.success(f"✅ USD/CNY中间价: {dxy_auto_result.get('value')}")

# 如果有DXY自动数据，作为默认值提示
dxy_hint_val = None
if st.session_state.dxy_auto_data and not st.session_state.dxy_auto_data.get("error"):
    dxy_hint_val = float(st.session_state.dxy_auto_data.get("value", 104.0))
    # 注意：这是USD/CNY不是DXY，所以只做参考
    if st.session_state.dxy_auto_data.get("note"):
        st.caption(f"💡 {st.session_state.dxy_auto_data['note']}")

aux_col1, aux_col2 = st.columns(2)
with aux_col1:
    dxy_default = float(obs.get("dxy", 104.0))
    dxy = st.number_input("💱 美元指数DXY", value=dxy_default, step=0.1, format="%.1f",
                          help="约100~110区间，>106强压制，<103友好")
with aux_col2:
    iopv_warning = st.checkbox("⚠️ 盘中任意标的IOPV溢价率>0.5%", value=obs.get("iopv_warning", False))

tech_earnings_note = st.text_input("📝 美股科技股财报备注", value=obs.get("tech_earnings_note", ""))

st.markdown("**当前辅助指标状态**")

if dxy > 106:
    dxy_status, dxy_color = "🔴 强压制", "#D32F2F"
elif dxy >= 103:
    dxy_status, dxy_color = "🟡 震荡", "#F57F17"
else:
    dxy_status, dxy_color = "🟢 友好", "#2E7D32"

iopv_status, iopv_color = ("⚡ 已触发", "#D32F2F") if iopv_warning else ("✅ 正常", "#2E7D32")

rs_val = obs.get("relative_strength", "unknown")
rs_map_status = {
    "outperform": ("📈 因子有效", "#2E7D32"),
    "underperform_2w": ("⚠️ 跑输2周", "#F57F17"),
    "underperform_4w": ("🔶 跑输4周", "#FF6F00"),
    "underperform_6w": ("🔥 跑输6周+", "#D32F2F"),
    "underperform_1w": ("⚠️ 跑输1周", "#F57F17"),
}
rs_status, rs_color = rs_map_status.get(rs_val, ("⚪ 未判定", "#999"))

sb_val = obs.get("southbound", "unknown")
sb_map_status = {
    "inflow_policy": ("📈 流入+利好", "#2E7D32"),
    "outflow_tight": ("📉 流出+收紧", "#D32F2F"),
    "outflow_3d": ("🚨 3日净流出", "#B71C1C"),
}
sb_status, sb_color = sb_map_status.get(sb_val, ("⚪ 正常波动", "#999"))

aux_items = [
    (f"💱 DXY: {dxy}", dxy_status, dxy_color),
    ("⚠️ IOPV溢价", iopv_status, iopv_color),
    ("🔄 相对强弱", rs_status, rs_color),
    ("🌊 南向资金", sb_status, sb_color),
]
aux_html = '<div style="display:grid; grid-template-columns:repeat(4,1fr); gap:6px;">'
for label, val, color in aux_items:
    aux_html += f"""<div style="background:#FAFAFA; border-radius:4px; padding:8px 10px; border-left:3px solid {color};">
        <span style="font-size:12px; font-weight:600;">{label}</span><br/>
        <span style="font-size:12px; font-weight:bold; color:{color};">{val}</span>
    </div>"""
aux_html += '</div>'
st.markdown(aux_html, unsafe_allow_html=True)

st.markdown("---")

# ============================================================
# 保存
# ============================================================
if st.button("💾 保存今日观测数据", type="primary", use_container_width=True):
    # 转换选择值为内部值（V2: 新增4w/6w映射）
    rs_map = {
        "跑赢A500": "outperform",
        "连续1周跑输": "underperform_1w",
        "连续2周跑输(预警)": "underperform_2w",
        "连续4周跑输(橙色预警)": "underperform_4w",
        "连续6周+跑输幅度>3%(触发减仓)": "underperform_6w",
    }
    sb_map = {
        "持续净流入+政策利好": "inflow_policy",
        "正常波动": "neutral",
        "连续流出+监管收紧": "outflow_tight",
        "连续3日净流出": "outflow_3d",
    }
    
    # 判断数据来源
    us_bond_auto = not auto_us.get("error") and auto_us.get("value") is not None
    cn_bond_auto = not auto_cn.get("error") and auto_cn.get("value") is not None
    pmi_auto = pmi_auto_last is not None
    sb_auto_flag = not auto_sb.get("error") and auto_sb.get("value") is not None
    
    data = {
        "us_bond_10y": us_bond,
        "cn_bond_10y": cn_bond,
        "pmi": pmi_last,
        "pmi_last": pmi_last,
        "pmi_prev": pmi_prev,
        "pmi_delta": round(pmi_delta, 2),
        "pmi_consec_above_50": pmi_consec,
        "relative_strength": rs_map.get(relative_strength, "unknown"),
        "relative_strength_display": relative_strength,
        "southbound": sb_map.get(southbound, "unknown"),
        "southbound_display": southbound,
        "fed_policy": fed_policy,
        "tech_earnings_crash": tech_crash,
        "policy_stimulus": policy_stim,
        "dxy": dxy,
        "iopv_warning": iopv_warning,
        "tech_earnings_note": tech_earnings_note,
        # V2新增：数据来源标记
        "auto_source": {
            "us_bond_10y": us_bond_auto,
            "cn_bond_10y": cn_bond_auto,
            "pmi": pmi_auto,
            "southbound": sb_auto_flag,
        },
        "pmi_auto_month": pmi_auto_month if pmi_auto else obs.get("pmi_auto_month", ""),
    }
    
    save_observations(obs_date.isoformat(), data)
    # V2: 自动记录归因快照
    log_attribution(data, obs_date.isoformat())
    st.success(f"✅ {obs_date.isoformat()} 观测数据已保存！请前往首页查看策略推导结果。")
    st.balloons()
