"""
业绩归因页面 - V2新增
追踪每条策略规则的触发频率和命中效果，按编队统计P&L，监控违规冲动
含回测控制面板：一键运行历史回测验证核心阈值
"""

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from datetime import date, datetime
from config import ETF_LIST, ETF_MAP, STRATEGY_RULES, TEAMS
from data_manager import (
    load_attribution,
    get_attribution_dates,
    load_trades,
    load_impulses,
    get_impulse_stats,
    load_observations,
)

st.set_page_config(page_title="业绩归因", page_icon="📊", layout="wide")

st.title("📊 业绩归因仪表盘")
st.caption("追踪策略规则触发频率与命中效果 | 按编队统计P&L | 违规冲动趋势")

# ============================================================
# 0️⃣ 回测控制面板（页面顶部，醒目位置）
# ============================================================
st.markdown("---")
st.markdown("## 🔬 核心阈值回测")
st.caption("用3年历史宏观数据模拟策略推导，验证你的阈值参数是否合理 | ⚠️ 仅验证不自动改参")

col_bt_left, col_bt_mid, col_bt_right = st.columns([2, 1, 1])

with col_bt_left:
    st.info("""
    **什么时候该跑回测？**
    - 🆕 初次建仓前 — 验证阈值靠谱程度
    - 🔧 调参后 — 改了斩仓周数/PMI门槛后重新验证  
    - 📅 季度复盘时 — 对比实际表现 vs 回测预期
    """)

with col_bt_mid:
    # 检查是否有已有回测结果
    import os, json
    backtest_result_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "data", "backtest_report.json"
    )
    has_result = os.path.exists(backtest_result_path)
    if has_result:
        try:
            with open(backtest_result_path, "r") as f:
                bt_data = json.load(f)
            bt_date = bt_data.get("generated_at", "未知")[:10]
            bt_samples = bt_data.get("sample_count", 0)
            st.success(f"✅ 已有回测结果\n📅 {bt_date}\n📋 {bt_samples}个样本")
        except:
            st.warning("⚠️ 有结果文件但读取失败")
    else:
        st.info("📭 尚未运行过回测")

with col_bt_right:
    run_backtest = st.button(
        "🚀 一键运行回测",
        use_container_width=True,
        type="primary",
        help="将联网从AkShare拉取3年历史数据，预计耗时30-60秒",
    )

if run_backtest:
    import subprocess, sys, os
    
    # 显示进度
    with st.status("🔄 正在执行回测...", expanded=True) as status:
        st.write("① 拉取美国10Y国债历史数据...")
        runner_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "backtest", "runner.py"
        )
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        
        try:
            result = subprocess.run(
                [sys.executable, "-c", 
                 f"import sys; sys.path.insert(0,'{project_root}'); "
                 f"exec(open('{runner_path}').read().replace(\"if __name__ == '__main__':\", \"if True:\"))"],
                capture_output=True,
                text=True,
                timeout=180,
                cwd=project_root,
            )
            
            output = result.stdout
            if result.stderr:
                output += "\n--- stderr ---\n" + result.stderr
            
            if result.returncode == 0:
                status.update(label="✅ 回测完成！", state="complete")
                st.success("回测执行成功！下方查看详细报告 👇")
                
                # 展示回测输出
                with st.expander("📄 回测原始日志", expanded=False):
                    st.code(output, language="text")
                
                # 尝试自动生成Markdown报告
                report_path = os.path.join(project_root, "data", "backtest_report.json")
                if os.path.exists(report_path):
                    try:
                        import json as _json
                        with open(report_path, "r") as f:
                            bt_data = _json.load(f)
                        # 在页面内展示摘要
                        tv = bt_data.get("threshold_validation", {})
                        sc = bt_data.get("signal_counts", {})
                        
                        st.markdown("---")
                        st.markdown("### 📈 回测结果速览")
                        
                        bc1, bc2 = st.columns(2)
                        with bc1:
                            st.metric("样本数", f"{bt_data.get('sample_count', 0)}个交易日")
                            st.metric("时间范围", bt_data.get("date_range", "—"))
                        with bc2:
                            us_b = tv.get("us_bond", {})
                            cn_b = tv.get("cn_bond", {})
                            st.markdown("**美债分布**")
                            st.text(f">4.3%压制: {us_b.get('above_43', 0)}天 | 4-4.3%震荡: {us_b.get('40_43', 0)}天 | <4%宽松: {us_b.get('below_40', 0)}天")
                            st.markdown("**中债分布**")
                            st.text(f">2%收紧: {cn_b.get('above_20', 0)}天 | 1.8-2%平稳: {cn_b.get('18_20', 0)}天 | <1.8%资产荒: {cn_b.get('below_18', 0)}天")
                    except Exception:
                        pass  # 报告展示失败不影响主流程
                        
            else:
                status.update(label="❌ 回测异常", state="error")
                st.error(f"回测退出码: {result.returncode}")
                
                # 智能诊断常见错误
                err_lower = output.lower()
                if "proxy" in err_lower or "connection" in err_lower:
                    st.error("🔍 **诊断**: 网络连接问题（可能是代理设置导致）。请检查网络或代理配置。")
                elif "module" in err_lower and "not found" in err_lower:
                    st.error("🔍 **诊断**: 缺少依赖模块。请确认 akshare 已安装。")
                elif "timeout" in err_lower:
                    st.error("🔍 **诊断**: 获取数据超时。网络可能较慢，请重试。")
                    
                with st.expander("❌ 错误详情"):
                    st.code(output, language="text")
                    
        except subprocess.TimeoutExpired:
            status.update(label="⏰ 回测超时(>180s)", state="error")
            st.error("回测超时，可能是网络问题。请重试或稍后再试。")
        except Exception as e:
            status.update(label="❌ 执行错误", state="error")
            st.error(f"执行出错: {e}")

# 如果有回测结果，直接在页面展示摘要
if has_result and run_backtest == False:
    try:
        with open(backtest_result_path, "r") as f:
            bt_data = json.load(f)
        
        with st.expander("📊 最近一次回测结果摘要", expanded=False):
            tv = bt_data.get("threshold_validation", {})
            us_b = tv.get("us_bond", {})
            cn_b = tv.get("cn_bond", {})
            sc = bt_data.get("signal_counts", {})

            st.markdown(f"""
            **回测时间**: {bt_data.get('generated_at', '—')}
            **样本范围**: {bt_data.get('date_range', '—')} ({bt_data.get('sample_count', 0)}个交易日)
            
            ### 🇺🇸 美债10Y分布
            | 区间 | 天数 |
            |------|------|
            | >4.3%（强压制） | {us_b.get('above_43', 0)}天 |
            | 4.0%-4.3%（震荡） | {us_b.get('40_43', 0)}天 |
            | <4.0%（宽松） | {us_b.get('below_40', 0)}天 |

            ### 🇨🇳 中债10Y分布
            | 区间 | 天数 |
            |------|------|
            | >2.0%（收紧） | {cn_b.get('above_20', 0)}天 |
            | 1.8%-2.0%（平稳） | {cn_b.get('18_20', 0)}天 |
            | <1.8%（资产荒） | {cn_b.get('below_18', 0)}天 |
            
            > 💡 完整Markdown报告请运行回测后查看 `data/backtest_report.md`
            """)
    except Exception as e:
        pass  # 文件损坏就跳过

st.markdown("---")

# ============================================================
# 一、规则触发频率统计
# ============================================================
st.markdown("---")
st.markdown("## 🎯 策略规则触发频率")

attr_dates = get_attribution_dates()
attr_data = load_attribution()

if not attr_dates:
    st.info("暂无归因数据。请在盘前观测页填写并保存数据后，系统将自动记录策略触发快照。")
else:
    # 统计每条规则的触发次数
    rule_trigger_counts = {}  # {trigger: {"total": N, "matched": M}}
    for dt in attr_dates:
        day_data = attr_data.get(dt, {})
        etfs = day_data.get("etfs", {})
        for code, rules in etfs.items():
            for r in rules:
                trigger = r.get("trigger", "")
                if trigger not in rule_trigger_counts:
                    rule_trigger_counts[trigger] = {"total": 0, "matched": 0, "etfs": set()}
                rule_trigger_counts[trigger]["total"] += 1
                if r.get("matched"):
                    rule_trigger_counts[trigger]["matched"] += 1
                rule_trigger_counts[trigger]["etfs"].add(code)

    if rule_trigger_counts:
        rows = []
        for trigger, counts in sorted(rule_trigger_counts.items(), key=lambda x: -x[1]["matched"]):
            hit_rate = counts["matched"] / counts["total"] if counts["total"] > 0 else 0
            etf_names = ", ".join(ETF_MAP.get(c, {}).get("name", c) for c in counts["etfs"])
            rows.append({
                "触发条件": trigger,
                "管辖ETF": etf_names,
                "观测天数": counts["total"],
                "触发天数": counts["matched"],
                "命中率": f"{hit_rate:.1%}",
                "触发率_sort": hit_rate,
            })

        df_rules = pd.DataFrame(rows)
        st.dataframe(
            df_rules.drop(columns=["触发率_sort"]),
            use_container_width=True,
            hide_index=True,
            column_config={
                "触发条件": st.column_config.TextColumn("触发条件", width="large"),
                "管辖ETF": st.column_config.TextColumn("管辖ETF", width="medium"),
                "命中率": st.column_config.TextColumn("命中率", width="small"),
            }
        )

        # 命中率可视化
        fig = px.bar(
            df_rules.sort_values("触发率_sort", ascending=True),
            x="触发率_sort",
            y="触发条件",
            color="触发率_sort",
            color_continuous_scale="RdYlGn",
            title="策略规则命中率",
            labels={"触发率_sort": "命中率", "触发条件": ""},
        )
        fig.update_layout(height=max(300, len(rows) * 28), yaxis=dict(tickfont=dict(size=12)))
        st.plotly_chart(fig, use_container_width=True)

# ============================================================
# 二、编队维度P&L统计
# ============================================================
st.markdown("---")
st.markdown("## 📈 编队P&L统计")

trades = load_trades()
if trades and isinstance(trades, list):
    # 按编队汇总交易
    team_pnl = {}
    team_trades = {}

    for t in trades:
        code = t.get("code", "")
        etf_info = ETF_MAP.get(code, {})
        team = etf_info.get("team", "未知")
        direction = t.get("direction", "")
        amount = float(t.get("amount", 0))

        if team not in team_pnl:
            team_pnl[team] = {"buy": 0, "sell": 0, "net": 0, "count": 0}
            team_trades[team] = []

        if direction in ("买入", "加仓", "定投"):
            team_pnl[team]["buy"] += amount
        elif direction in ("卖出", "减仓", "斩仓"):
            team_pnl[team]["sell"] += amount

        team_pnl[team]["count"] += 1
        team_pnl[team]["net"] = team_pnl[team]["sell"] - team_pnl[team]["buy"]
        team_trades[team].append(t)

    if team_pnl:
        rows = []
        for team, pnl in sorted(team_pnl.items()):
            icon = TEAMS.get(team, {}).get("icon", "⚪")
            rows.append({
                "编队": f"{icon} {team}",
                "买入总额(万)": f"{pnl['buy']/10000:.2f}",
                "卖出总额(万)": f"{pnl['sell']/10000:.2f}",
                "净流入(万)": f"{pnl['net']/10000:+.2f}",
                "交易次数": pnl["count"],
            })

        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

        # 编队P&L柱状图
        fig_teams = px.bar(
            [{"编队": r["编队"], "净流入(万)": float(r["净流入(万)"])} for r in rows],
            x="编队", y="净流入(万)",
            color="净流入(万)",
            color_continuous_scale="RdYlGn",
            title="编队净流入对比",
        )
        st.plotly_chart(fig_teams, use_container_width=True)

        # 按日P&L曲线
        daily_pnl = {}
        for t in trades:
            t_date = t.get("date", "")
            if not t_date:
                continue
            direction = t.get("direction", "")
            amount = float(t.get("amount", 0))
            if t_date not in daily_pnl:
                daily_pnl[t_date] = 0
            if direction in ("卖出", "减仓", "斩仓"):
                daily_pnl[t_date] += amount
            elif direction in ("买入", "加仓", "定投"):
                daily_pnl[t_date] -= amount

        if daily_pnl:
            sorted_dates = sorted(daily_pnl.keys())
            cum_pnl = 0
            cum_data = []
            for d in sorted_dates:
                cum_pnl += daily_pnl[d]
                cum_data.append({"日期": d, "累计净流入(万)": cum_pnl / 10000})

            fig_cum = px.line(
                cum_data, x="日期", y="累计净流入(万)",
                title="全系统累计P&L曲线",
                markers=True,
            )
            fig_cum.add_hline(y=0, line_dash="dash", line_color="gray")
            st.plotly_chart(fig_cum, use_container_width=True)
else:
    st.info("暂无交易记录，P&L统计将在有交易后生效。")

# ============================================================
# 三、违规冲动统计
# ============================================================
st.markdown("---")
st.markdown("## 🚫 违规冲动统计")

stats = get_impulse_stats()
if stats["total"] > 0:
    col1, col2 = st.columns(2)

    with col1:
        st.markdown("#### 按类型分布")
        by_cat = stats["by_category"]
        if by_cat:
            fig_cat = px.pie(
                values=list(by_cat.values()),
                names=list(by_cat.keys()),
                title="违规冲动类型分布",
                color_discrete_sequence=px.colors.qualitative.Set3,
            )
            st.plotly_chart(fig_cat, use_container_width=True)

    with col2:
        st.markdown("#### 按月趋势")
        by_month = stats["by_month"]
        if by_month:
            fig_month = px.bar(
                x=list(by_month.keys()),
                y=list(by_month.values()),
                title="月度违规冲动次数",
                labels={"x": "月份", "y": "次数"},
                color=list(by_month.values()),
                color_continuous_scale="Oranges",
            )
            st.plotly_chart(fig_month, use_container_width=True)

    st.markdown(f"**累计违规冲动**: {stats['total']}次")

    with st.expander("📋 全部记录详情"):
        for item in reversed(stats["recent"]):
            st.markdown(
                f"- **{item.get('date', '')}** [{item.get('category', '')}]"
                + (f" — {item.get('description', '')}" if item.get('description') else "")
            )
else:
    st.success("🎉 暂无违规冲动记录，纪律执行完美！")

# ============================================================
# 四、月度策略有效性报告
# ============================================================
st.markdown("---")
st.markdown("## 📋 月度策略有效性报告")

if attr_dates:
    # 按月汇总
    monthly_stats = {}
    for dt in attr_dates:
        month_key = dt[:7]  # YYYY-MM
        if month_key not in monthly_stats:
            monthly_stats[month_key] = {"obs_days": 0, "active_days": 0, "vetos": 0, "overrides": 0}

        monthly_stats[month_key]["obs_days"] += 1

        day_data = attr_data.get(dt, {})
        etfs = day_data.get("etfs", {})
        has_active = False
        for code, rules in etfs.items():
            for r in rules:
                if r.get("matched"):
                    has_active = True
                    trigger = r.get("trigger", "")
                    # 判断是否是veto
                    for rule_set in STRATEGY_RULES.values():
                        for rule in rule_set:
                            if rule["trigger"] == trigger:
                                if rule.get("is_veto"):
                                    monthly_stats[month_key]["vetos"] += 1
                                if rule.get("is_override"):
                                    monthly_stats[month_key]["overrides"] += 1

        if has_active:
            monthly_stats[month_key]["active_days"] += 1

    if monthly_stats:
        rows = []
        for month, s in sorted(monthly_stats.items()):
            active_rate = s["active_days"] / s["obs_days"] if s["obs_days"] > 0 else 0
            rows.append({
                "月份": month,
                "观测天数": s["obs_days"],
                "有信号天数": s["active_days"],
                "信号覆盖率": f"{active_rate:.1%}",
                "Veto触发": s["vetos"],
                "Override触发": s["overrides"],
            })

        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
else:
    st.info("暂无归因数据，月度报告将在数据积累后生成。")
