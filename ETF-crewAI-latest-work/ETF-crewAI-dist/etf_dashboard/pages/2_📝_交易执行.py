"""
交易执行单 - 每日14:30前填写，未填单不交易
严格遵循《全天候宏观轮动配置系统(2026终极版)》：
1. 默认绝对静默，仅在当前规则真实触发时允许执行对应方向的交易
2. veto / override / 风控熔断必须落成硬约束，而不是提示
3. 单票上限用当前权益敞口口径，优先使用已保存净值(last_nav)
"""

import streamlit as st
from datetime import date, timedelta
from config import ETF_LIST, ETF_MAP
from data_manager import (
    load_trades,
    save_trade,
    update_position,
    load_positions,
    load_observations,
    load_risk_checks,
    load_reflections,
    save_reflection,
    load_impulses,
    save_impulse,
    get_impulse_stats,
    IMPULSE_CATEGORIES,
)
from strategy_engine import derive_strategy, get_active_rule, get_active_signal

st.set_page_config(page_title="交易执行", page_icon="📝", layout="wide")

BUY_ACTIONS = ("买入", "加仓", "定投")
SELL_ACTIONS = ("卖出", "减仓", "斩仓")
BUY_SIGNAL_DIRECTIONS = {"可加仓", "加仓", "小额定投"}
SELL_SIGNAL_DIRECTIONS = {"减仓", "减仓→A500", "斩仓→A500", "减仓/不加"}
NO_OPEN_DIRECTIONS = {"无信号", "绝对静默", "不动", "维持", "观望", "不加仓", "暂停", "禁买"}
SELL_REASON_OPTIONS = ["风控减仓/仓位纠偏", "账户级熔断减仓", "其他（手动填写）"]


def _next_trading_day(day):
    next_day = day + timedelta(days=1)
    while next_day.weekday() >= 5:
        next_day += timedelta(days=1)
    return next_day


def _next_n_trading_days(day, n):
    days = []
    cursor = day
    for _ in range(n):
        cursor = _next_trading_day(cursor)
        days.append(cursor)
    return days


def _dedupe(items):
    seen = set()
    result = []
    for item in items:
        if item and item not in seen:
            seen.add(item)
            result.append(item)
    return result


def _safe_number(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _position_market_value(pos, fallback_price=0.0):
    shares = _safe_number(pos.get("shares", 0), 0.0)
    nav = pos.get("last_nav")
    if nav is None or _safe_number(nav, 0.0) <= 0:
        nav = pos.get("avg_price", fallback_price)
    return shares * _safe_number(nav, fallback_price)


def _build_risk_state(trade_date, risk_checks):
    state = {
        "level1_active": False,
        "level1_source": None,
        "level2_active": False,
        "level2_source": None,
        "unknown_active": False,
        "unknown_source": None,
        "circuit_codes": [],
        "circuit_sources": [],
        "over_limit_codes": [],
    }

    parsed = []
    for risk_date_str, risk_data in risk_checks.items():
        try:
            risk_date = date.fromisoformat(risk_date_str)
        except (TypeError, ValueError):
            continue
        if risk_date <= trade_date:
            parsed.append((risk_date, risk_data))

    parsed.sort(key=lambda item: item[0])
    if not parsed:
        return state

    latest_snapshot = parsed[-1][1]
    state["over_limit_codes"] = latest_snapshot.get("over_limit_codes", [])

    latest_unknown_flag = None
    latest_unknown_date = None

    for risk_date, risk_data in parsed:
        if risk_data.get("level1_triggered") and risk_date == trade_date:
            state["level1_active"] = True
            state["level1_source"] = risk_date

        if risk_data.get("level2_triggered") and trade_date in _next_n_trading_days(risk_date, 3):
            state["level2_active"] = True
            state["level2_source"] = risk_date

        if trade_date == _next_trading_day(risk_date):
            codes = risk_data.get("circuit_codes", [])
            if codes:
                state["circuit_codes"].extend(codes)
                state["circuit_sources"].append(risk_date)

        if "unknown_circuit" in risk_data:
            latest_unknown_flag = bool(risk_data.get("unknown_circuit"))
            latest_unknown_date = risk_date

    state["circuit_codes"] = _dedupe(state["circuit_codes"])
    if latest_unknown_flag:
        state["unknown_active"] = True
        state["unknown_source"] = latest_unknown_date

    return state


st.title("📝 交易执行单")
st.error("铁律: ① 未填单不交易 ② 默认绝对静默 ③ 仅按当前触发信号执行 ④ IOPV>0.5%绝对禁买")

trade_date = st.date_input("📅 交易日期", value=date.today())
trade_date_str = trade_date.isoformat()
observations = load_observations(trade_date_str)
positions = load_positions()
risk_checks = load_risk_checks()
if not isinstance(observations, dict):
    observations = {}
if not isinstance(positions, dict):
    positions = {}
if not isinstance(risk_checks, dict):
    risk_checks = {}
risk_state = _build_risk_state(trade_date, risk_checks)

st.markdown("## ⚡ 当日策略信号提醒")

if not observations:
    st.warning("⚠️ 该日期尚未填写盘前观测数据，系统保持绝对静默。请先填写盘前观测。")
else:
    for etf in ETF_LIST:
        emoji, direction, action, detail = get_active_signal(etf["code"], observations, trade_date_str)
        if direction != "无信号" and direction != "—":
            team_icon = {"在岸纯防御": "🔵", "在岸质量成长": "🟣", "离岸进攻": "🔴", "在岸核心宽基": "🟢"}.get(etf["team"], "⚪")
            st.markdown(f"- {emoji} **{etf['code']} {etf['name']}** {team_icon}{etf['team']}: {direction} — {action} ({detail})")

st.markdown("---")
st.markdown("## 🛡️ 当前风控状态")

risk_messages = []
if observations.get("iopv_warning", False):
    risk_messages.append("盘前观测已标记 IOPV 溢价 > 0.5%，今日禁止任何买入动作")
if risk_state["level1_active"]:
    risk_messages.append(f"一级熔断生效中（{risk_state['level1_source'].isoformat()}），今日暂停所有开仓")
if risk_state["level2_active"]:
    risk_messages.append(f"二级熔断生效中（源自 {risk_state['level2_source'].isoformat()}），暂停交易 3 个交易日")
if risk_state["unknown_active"]:
    risk_messages.append(f"不明熔断仍未解除（源自 {risk_state['unknown_source'].isoformat()}），只允许卖出/斩仓")
if risk_state["circuit_codes"]:
    risk_messages.append(f"以下标的处于次日微观熔断禁买期: {', '.join(risk_state['circuit_codes'])}")

if risk_messages:
    for message in risk_messages:
        st.error(f"🚫 {message}")
else:
    st.success("✅ 当前无账户级风控阻断。")

if risk_state["over_limit_codes"]:
    st.warning(f"⚠️ 最新风控快照显示这些标的仍超 30% 红线: {', '.join(risk_state['over_limit_codes'])}")

st.markdown("---")
st.markdown("## 📋 录入交易")

col1, col2 = st.columns([1, 1])

with col1:
    code_options = [f"{e['code']} {e['name']}" for e in ETF_LIST]
    selected = st.selectbox("标的", code_options)
    trade_code = selected.split()[0]
    direction = st.selectbox("操作方向", ["买入", "加仓", "定投", "卖出", "减仓", "斩仓"])

with col2:
    shares = st.number_input("操作份额(份)", min_value=0, value=1000, step=100, format="%d")
    price = st.number_input("成交价(元/份)", min_value=0.0, value=1.0, step=0.001, format="%.4f")
    amount = shares * price
    st.markdown(f"**预估金额**: ¥{amount:,.2f}")

strategy_rows = derive_strategy(trade_code, observations, trade_date_str) if observations else []
current_rule = get_active_rule(trade_code, observations, trade_date_str) if observations else None

if current_rule:
    st.success(
        f"📊 当前活跃信号: {current_rule['emoji']} **{current_rule['direction']}**"
        f" — {current_rule['action']} ({current_rule['detail']})"
    )
else:
    st.info("📊 当前无活跃信号，系统应保持绝对静默。")

st.markdown("#### ⚖️ 交易后仓位红线预估")
current_pos = positions.get(trade_code, {})
current_shares = _safe_number(current_pos.get("shares", 0), 0.0)
trade_code_nav = price if price > 0 else _safe_number(current_pos.get("last_nav"), _safe_number(current_pos.get("avg_price"), 0.0))
current_market_value = current_shares * trade_code_nav

total_equity_exposure = 0.0
for code, pos in positions.items():
    if code == trade_code:
        continue
    total_equity_exposure += _position_market_value(pos)

if direction in BUY_ACTIONS:
    post_shares = current_shares + shares
else:
    post_shares = max(current_shares - shares, 0)

post_market_value = post_shares * trade_code_nav
post_total_equity_exposure = total_equity_exposure + post_market_value
single_pct = post_market_value / post_total_equity_exposure if post_total_equity_exposure > 0 else 0.0
st.markdown(f"交易后 **{trade_code}** 预计占当前权益敞口 **{single_pct:.1%}**")

col_iopv1, col_iopv2 = st.columns(2)
with col_iopv1:
    iopv_rate = st.number_input("IOPV溢价率(%)", min_value=-1.0, max_value=5.0, value=0.0, step=0.01, format="%.2f")
with col_iopv2:
    if iopv_rate > 0.5:
        st.error("🚫 IOPV 溢价率 > 0.5%，绝对禁止买入。")
    else:
        st.success("✅ IOPV 检查通过")

st.markdown("#### 📌 对应触发器（必须与当前已触发规则一致）")

matched_trigger_options = []
if observations:
    matched_trigger_options = [row["rule"]["trigger"] for row in strategy_rows if row["matched"]]

trigger_options = ["—请选择触发器—"]
if direction in BUY_ACTIONS:
    trigger_options.extend(matched_trigger_options)
else:
    trigger_options.extend(matched_trigger_options)
    trigger_options.extend([opt for opt in SELL_REASON_OPTIONS if opt not in trigger_options])

selected_trigger = st.selectbox("本次交易对应的触发器", trigger_options)
manual_reason = st.text_area("补充说明（如有）", placeholder="如选‘其他（手动填写）’，请填写具体原因")

if selected_trigger == "其他（手动填写）":
    reason = manual_reason.strip()
elif selected_trigger != "—请选择触发器—":
    reason = selected_trigger + (f"；{manual_reason}" if manual_reason.strip() else "")
else:
    reason = ""

st.markdown("---")

if st.button("✅ 提交交易记录", type="primary", use_container_width=True):
    blocked = False

    if not reason.strip():
        st.error("🚫 必须填写对应触发器。未填单，不交易。")
        blocked = True

    if not blocked and direction in BUY_ACTIONS and not observations:
        st.error("🚫 当日没有盘前观测数据，系统保持绝对静默，禁止开仓。")
        blocked = True

    if not blocked and direction in BUY_ACTIONS and selected_trigger not in matched_trigger_options:
        st.error("🚫 买入类操作必须对应当前已触发的规则，不可手动绕开系统信号。")
        blocked = True

    if not blocked and direction in BUY_ACTIONS and current_rule is None:
        st.error("🚫 当前无活跃信号，系统默认绝对静默，禁止开仓。")
        blocked = True

    if not blocked and direction in BUY_ACTIONS and current_rule["direction"] not in BUY_SIGNAL_DIRECTIONS:
        st.error(f"🚫 当前信号为「{current_rule['direction']}」，不允许执行买入类操作。")
        blocked = True

    if not blocked and direction in BUY_ACTIONS and current_rule.get("is_veto"):
        st.error("🚫 当前活跃信号属于一票否决权，禁止开仓。")
        blocked = True

    if not blocked and direction in BUY_ACTIONS and iopv_rate > 0.5:
        st.error("🚫 IOPV 溢价率 > 0.5%，交易被拦截。")
        blocked = True

    if not blocked and direction in BUY_ACTIONS and observations.get("iopv_warning", False):
        st.error("🚫 盘前观测已标记 IOPV 异常，今日禁止任何买入动作。")
        blocked = True

    if not blocked and direction in BUY_ACTIONS and risk_state["level1_active"]:
        st.error("🚫 一级熔断生效中，今日暂停所有开仓。")
        blocked = True

    if not blocked and direction in BUY_ACTIONS and risk_state["level2_active"]:
        st.error("🚫 二级熔断生效中，暂停交易 3 个交易日。")
        blocked = True

    if not blocked and direction in BUY_ACTIONS and risk_state["unknown_active"]:
        st.error("🚫 不明熔断未解除，只允许卖出/斩仓。")
        blocked = True

    if not blocked and direction in BUY_ACTIONS and trade_code in risk_state["circuit_codes"]:
        st.error(f"🚫 {trade_code} 处于次日微观熔断禁买期。")
        blocked = True

    if not blocked and direction in BUY_ACTIONS and trade_code in risk_state["over_limit_codes"]:
        st.error(f"🚫 {trade_code} 在最新风控快照里仍超 30% 红线，不能继续加仓。")
        blocked = True

    if not blocked and direction in BUY_ACTIONS and single_pct > 0.30 and post_total_equity_exposure > 0:
        st.error(f"🚫 交易后 {trade_code} 占权益敞口 {single_pct:.1%}，超过 30% 红线。")
        blocked = True

    if not blocked and direction in SELL_ACTIONS and current_rule and current_rule["direction"] in BUY_SIGNAL_DIRECTIONS:
        st.warning(f"⚠️ 当前活跃信号为「{current_rule['direction']}」，你正在执行卖出类操作，请确认这是风险纠偏。")

    if not blocked:
        trade = {
            "date": trade_date_str,
            "code": trade_code,
            "name": ETF_MAP[trade_code]["name"],
            "direction": direction,
            "shares": shares,
            "price": price,
            "amount": amount,
            "iopv_rate": iopv_rate,
            "trigger": selected_trigger,
            "reason": reason,
            "signal_at_trade": current_rule["direction"] if current_rule else "无信号",
        }
        save_trade(trade)
        update_position(trade_code, shares, price, direction)
        st.success(f"✅ 交易已记录: {direction} {trade_code} {shares}份 @ ¥{price}")
        st.balloons()

st.markdown("---")
st.markdown("## 📚 历史交易记录")

trades = load_trades()
if trades:
    recent = trades[-20:] if len(trades) > 20 else trades
    for t in reversed(recent):
        dir_emoji = {"买入": "📈", "加仓": "📈", "定投": "💧", "卖出": "📉", "减仓": "📉", "斩仓": "🔥"}.get(t.get("direction", ""), "📝")
        st.markdown(
            f"{dir_emoji} **{t.get('date', '')}** {t.get('code', '')} {t.get('name', '')}"
            f" | {t.get('direction', '')} {t.get('shares', 0)}份@¥{t.get('price', 0):.4f}"
            f" = ¥{t.get('amount', 0):,.2f}"
        )
        if t.get("trigger") and t["trigger"] != "—请选择触发器—":
            st.markdown(f"&nbsp;&nbsp;&nbsp;_触发器: {t['trigger']}_")
        if t.get("reason"):
            st.markdown(f"&nbsp;&nbsp;&nbsp;_原因: {t['reason']}_")
        if t.get("signal_at_trade"):
            st.markdown(f"&nbsp;&nbsp;&nbsp;_当时信号: {t['signal_at_trade']}_")
else:
    st.info("暂无交易记录")

# ============================================================
# V2新增：盘后三省 + 违规冲动记录
# ============================================================
st.markdown("---")
st.markdown("## 🪞 盘后三省（收盘后填写）")

existing_reflection = load_reflections().get(trade_date_str, {})

ref1 = st.text_area(
    "① 今日有无宏观信号触发？",
    value=existing_reflection.get("q1", ""),
    placeholder="如：美债<4.0%触发纳指加仓信号",
)
ref2 = st.text_area(
    "② 有无被纪律阻止的违规冲动？",
    value=existing_reflection.get("q2", ""),
    placeholder="如：想追涨恒科但被veto拦截",
)
ref3 = st.text_area(
    "③ IOPV查了吗？",
    value=existing_reflection.get("q3", ""),
    placeholder="如：已查，全部正常",
)

if st.button("💾 保存盘后三省", use_container_width=True):
    save_reflection(trade_date_str, {"q1": ref1, "q2": ref2, "q3": ref3})
    st.success(f"✅ {trade_date_str} 盘后三省已保存")

st.markdown("---")
st.markdown("## 🚫 违规冲动记录（今日）")

st.caption("记录被纪律阻止的冲动操作，帮助识别行为弱点")

impulse_cat = st.selectbox(
    "冲动类型",
    IMPULSE_CATEGORIES,
    index=0,
)
impulse_desc = st.text_input(
    "具体描述",
    placeholder="如：看到纳指大涨想追加，但系统信号为'震荡→小额定投'",
)

if st.button("📝 记录违规冲动"):
    if impulse_cat and impulse_cat != "其他冲动":
        save_impulse(trade_date_str, impulse_cat, impulse_desc)
        st.success(f"✅ 已记录: {impulse_cat}")
    elif impulse_cat == "其他冲动" and impulse_desc.strip():
        save_impulse(trade_date_str, impulse_cat, impulse_desc)
        st.success(f"✅ 已记录: {impulse_desc[:30]}")
    else:
        st.warning("请选择冲动类型或填写描述")

# ============================================================
# V2新增：违规冲动统计图表
# ============================================================
st.markdown("---")
st.markdown("## 📊 违规冲动趋势统计")

stats = get_impulse_stats()

if stats["total"] == 0:
    st.info("暂无违规冲动记录，继续保持纪律！")
else:
    col_s1, col_s2 = st.columns(2)

    with col_s1:
        st.markdown("#### 按类型分布")
        by_cat = stats["by_category"]
        if by_cat:
            for cat, count in sorted(by_cat.items(), key=lambda x: -x[1]):
                bar_len = min(int(count / max(by_cat.values()) * 20), 20)
                bar = "█" * bar_len
                st.markdown(f"- **{cat}**: {count}次 {bar}")

    with col_s2:
        st.markdown("#### 按月趋势")
        by_month = stats["by_month"]
        if by_month:
            max_val = max(by_month.values())
            for month, count in by_month.items():
                bar_len = min(int(count / max_val * 20), 20) if max_val > 0 else 0
                bar = "█" * bar_len
                st.markdown(f"- **{month}**: {count}次 {bar}")

    st.markdown(f"**累计违规冲动**: {stats['total']}次")

    with st.expander("📋 近期记录详情"):
        for item in reversed(stats["recent"]):
            st.markdown(
                f"- **{item.get('date', '')}** [{item.get('category', '')}]"
                + (f" — {item.get('description', '')}" if item.get('description') else "")
            )
