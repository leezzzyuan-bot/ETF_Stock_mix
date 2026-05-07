"""
指标阈值速查表 - 一张表看懂所有触发条件
"""

import streamlit as st
import pandas as pd
from config import INDICATORS, STRATEGY_RULES, ETF_MAP, RISK_RULES

st.set_page_config(page_title="阈值速查", page_icon="📚", layout="wide")

st.title("📚 指标阈值速查表")
st.caption("一张表看懂所有触发条件 | 核心驱动→阈值→策略→操作方向")

# ============================================================
# 一、核心指标阈值（表格+重点色）
# ============================================================
st.markdown("## 📊 核心宏观指标阈值")

# 构建表格数据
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

st.markdown("---")

# ============================================================
# 二、6ETF完整策略规则
# ============================================================
st.markdown("## 🎯 6ETF完整策略规则")

for code, rules in STRATEGY_RULES.items():
    etf = ETF_MAP.get(code, {})
    team = etf.get("team", "")
    
    team_icon = {
        "在岸纯防御": "🔵",
        "在岸质量成长": "🟣",
        "离岸进攻": "🔴",
        "在岸核心宽基": "🟢",
    }
    
    with st.expander(f"{team_icon.get(team, '⚪')} {code} {etf.get('name', '')} ({team}) | 定价锚: {etf.get('anchor', '')}"):
        for r in rules:
            direction = r["direction"]
            # 根据操作方向决定样式
            if any(k in direction for k in ["加仓", "进攻", "可加仓"]):
                dir_icon = "📈"
                dir_bg, dir_border, dir_text = "#E8F5E9", "#43A047", "#2E7D32"
            elif any(k in direction for k in ["减仓", "斩仓", "撤退", "禁买", "暂停", "不加仓", "观望"]):
                dir_icon = "📉"
                dir_bg, dir_border, dir_text = "#FFEBEE", "#E53935", "#C62828"
            else:
                dir_icon = "➡️"
                dir_bg, dir_border, dir_text = "#E3F2FD", "#1E88E5", "#1565C0"
            
            st.markdown(f"""
            <div style="
                background: {dir_bg}; border-left: 4px solid {dir_border};
                border-radius: 8px; padding: 10px 14px; margin: 6px 0;
            ">
                <div style="font-size:15px; font-weight:bold; color:{dir_text};">
                    {r['emoji']} {r['trigger']} → {dir_icon} {direction}
                </div>
                <div style="font-size:13px; color:#555; margin-top:4px;">
                    📋 场景: <b>{r['scenario']}</b> | 动作: <b>{r['action']}</b>
                </div>
                <div style="font-size:12px; color:#777; margin-top:2px;">
                    💡 {r['detail']}
                </div>
            </div>
            """, unsafe_allow_html=True)

st.markdown("---")

# ============================================================
# 三、风控红线速查（卡片样式）
# ============================================================
st.markdown("## 🛡️ 风控红线速查")

# 风险等级颜色映射
_risk_level_style = {
    "熔断": {"bg": "#FFEBEE", "border": "#E53935", "icon": "🚨", "text": "#B71C1C", "badge": "🔴 熔断级"},
    "一级":  {"bg": "#FFF3E0", "border": "#FF9800", "icon": "⚠️", "text": "#E65100", "badge": "🟠 一级"},
    "二级":  {"bg": "#FFF8E1", "border": "#FBC02D", "icon": "🔶", "text": "#F57F17", "badge": "🟡 二级"},
    "日常":  {"bg": "#E3F2FD", "border": "#1976D2", "icon": "📋", "text": "#0D47A1", "badge": "🔵 日常"},
}

_risk_levels = {
    "单只ETF仓位上限": "日常",
    "IOPV溢价红线": "一级",
    "单日涨跌幅熔断": "一级",
    "单周涨跌幅熔断": "一级",
    "一级熔断(日内)": "二级",
    "二级熔断(周度)": "二级",
    "不明熔断(尾部)": "熔断",
}

# 3列卡片布局
risk_cols = st.columns(3)
for idx, (name, rule) in enumerate(RISK_RULES.items()):
    level = _risk_levels.get(name, "日常")
    style = _risk_level_style[level]
    
    with risk_cols[idx % 3]:
        st.markdown(f"""
        <div style="
            background: {style['bg']};
            border-left: 5px solid {style['border']};
            border-radius: 10px; padding: 16px; margin-bottom: 12px;
            box-shadow: 0 2px 6px rgba(0,0,0,0.08);
        ">
            <div style="font-size:17px; color:{style['text']}; font-weight:bold;">
                {style['icon']} {name}
            </div>
            <div style="font-size:12px; color:#999; margin-top:2px; margin-bottom:8px;">
                {style['badge']}
            </div>
            <div style="font-size:15px; color:#333; font-weight:600;">
                📌 规则: {rule['rule']}
            </div>
            <div style="font-size:14px; color:{style['text']}; margin-top:6px; font-weight:600;">
                ⚡ 动作: {rule['action']}
            </div>
        </div>
        """, unsafe_allow_html=True)

st.markdown("---")

# ============================================================
# 四、三条铁律（醒目卡片样式）
# ============================================================
st.markdown("## ⚖️ 三条不可动摇的底层铁律")

iron_laws = [
    {
        "icon": "🔇",
        "title": "噪音零容忍（极简信息摄入）",
        "desc": "仅围绕持有的6只ETF建立映射。所有未列入本矩阵的非核心指标直接划入<b style='color:#C62828;'>「完全屏蔽」</b>区。",
        "color": "#1565C0",
        "bg": "#E3F2FD",
        "border": "#1976D2",
    },
    {
        "icon": "🔒",
        "title": "权责清晰化（杜绝指标越权越级）",
        "desc": "严格区分<b style='color:#C62828;'>「核心驱动（唯一调仓依据）」</b>与<b style='color:#F57F17;'>「辅助观察（仅极端场景验证）」</b>。<br/>• A500的&ldquo;发令枪&rdquo;<b>只能是</b>制造业PMI，绝不能因为利率低就直接重仓。<br/>• 中债10Y下行<b>只能</b>作为A500的&ldquo;辅助环境&rdquo;。",
        "color": "#2E7D32",
        "bg": "#E8F5E9",
        "border": "#43A047",
    },
    {
        "icon": "✂️",
        "title": "因子彻底解绑（撕破同名同姓伪装）",
        "desc": "• 纯防御组(515180/512890): 看<b style='color:#1565C0;'>债券利率</b>脸色<br/>• 质量成长组(159758): 看<b style='color:#C62828;'>消费与宏观复苏</b>脸色<br/>• 彻底杜绝<b style='color:#C62828;'>同质化一刀切调仓</b>",
        "color": "#E65100",
        "bg": "#FFF3E0",
        "border": "#FF9800",
    },
]

law_cols = st.columns(3)
for i, law in enumerate(iron_laws):
    with law_cols[i]:
        st.markdown(f"""
        <div style="
            background: {law['bg']};
            border: 2px solid {law['border']};
            border-radius: 12px; padding: 18px; margin-bottom: 10px;
            box-shadow: 0 3px 8px rgba(0,0,0,0.1);
        ">
            <div style="font-size:28px; text-align:center; margin-bottom:8px;">{law['icon']}</div>
            <div style="font-size:16px; color:{law['color']}; font-weight:bold; text-align:center; margin-bottom:10px;">
                {law['title']}
            </div>
            <div style="font-size:13px; color:#444; line-height:1.6;">
                {law['desc']}
            </div>
        </div>
        """, unsafe_allow_html=True)
