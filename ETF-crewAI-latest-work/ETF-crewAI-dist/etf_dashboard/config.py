"""
全天候宏观轮动配置系统 - 核心配置

配置加载优先级:
1. etf_dashboard/config/etf_list.yaml (ETF标的配置)
2. etf_dashboard/config/strategy_rules.yaml (策略规则配置)
3. 硬编码 fallback (当 YAML 文件不存在时)

修改配置: 直接编辑 YAML 文件，重启 Dashboard 即可生效
"""

from __future__ import annotations

import logging
from pathlib import Path

import yaml

_logger = logging.getLogger(__name__)

# 配置文件目录
CONFIG_DIR = Path(__file__).resolve().parent / "config"

# ============================================================
# 硬编码 fallback（必须在模块级代码使用前定义）
# ============================================================

_ASSET_ALLOCATION_FALLBACK = {
    "固收安全垫": {"ratio": 0.65, "amount": 71.5, "location": "银行端(阶梯理财/存款)", "note": "本金压舱石，预期1.6%-3.0%"},
    "权益进攻池": {"ratio": 0.30, "amount": 33.0, "location": "场内股票账户(6ETF组)", "note": "超额收益引擎，严格宏观指标联动"},
    "黄金终极保险": {"ratio": 0.05, "amount": 5.5, "location": "场内股票账户(独立分组)", "note": "非卖品隔离，仅应对黑天鹅"},
}

_DYNAMIC_WEIGHT_FALLBACK = {
    "lookback_months": [3, 6, 12],
    "equity_cap": {3: 0.40, 6: 0.50, 12: 0.60},
    "a500_warm_pct": 0.30,
    "a500_hot_pct": 0.50,
    "post_circuit_single_max": 0.15,
}

_ETF_LIST_FALLBACK = [
    {"code": "512890", "name": "红利低波", "team": "在岸纯防御", "anchor": "中债10Y收益率", "target_pct": 0.15, "target_amt": 4.95, "priority": "第一优先级新建", "color": "#2E75B6"},
    {"code": "515180", "name": "纯红利", "team": "在岸纯防御", "anchor": "中债10Y收益率", "target_pct": 0.20, "target_amt": 6.60, "priority": "第二优先级加仓", "color": "#2E75B6"},
    {"code": "159758", "name": "红利质量", "team": "在岸质量成长", "anchor": "PMI+相对强弱差", "target_pct": 0.05, "target_amt": 1.65, "priority": "第一优先级减仓", "color": "#7030A0"},
    {"code": "159941", "name": "纳指", "team": "离岸进攻", "anchor": "美债10Y收益率", "target_pct": 0.20, "target_amt": 6.60, "priority": "第三优先级观望", "color": "#CC0000"},
    {"code": "513180", "name": "恒科", "team": "离岸进攻", "anchor": "美债10Y收益率", "target_pct": 0.20, "target_amt": 6.60, "priority": "第三优先级观望", "color": "#CC0000"},
    {"code": "563360", "name": "A500", "team": "在岸核心宽基", "anchor": "制造业PMI", "target_pct": 0.20, "target_amt": 6.60, "priority": "第三优先级观望", "color": "#548235"},
]

_ETF_MAP_FALLBACK = {e["code"]: e for e in _ETF_LIST_FALLBACK}

_TEAMS_FALLBACK = {
    "在岸纯防御": {"icon": "🔵", "etfs": ["512890", "515180"], "anchor": "中债10Y"},
    "在岸质量成长": {"icon": "🟣", "etfs": ["159758"], "anchor": "PMI+相对强弱"},
    "离岸进攻": {"icon": "🔴", "etfs": ["159941", "513180"], "anchor": "美债10Y"},
    "在岸核心宽基": {"icon": "🟢", "etfs": ["563360"], "anchor": "制造业PMI"},
}

_RISK_RULES_FALLBACK = {
    "单只ETF仓位上限": "≤当前权益敞口30%",
    "IOPV溢价红线": ">0.5%禁买(全标的)",
    "单日涨跌幅熔断": "单只单日≥5%",
    "单周涨跌幅熔断": "单只单周≥10%",
    "一级熔断(日内)": "单日净值回撤≥3%",
    "二级熔断(周度)": "单周净值回撤≥6%",
    "不明熔断(尾部)": "二级触发+宏观数据无法解释",
}

_DAILY_REFLECTION_FALLBACK = [
    "① 今日有无宏观信号触发？",
    "② 有无被纪律阻止的违规冲动？",
    "③ IOPV查了吗？",
]

_STRATEGY_RULES_FALLBACK = {
    "512890": [
        {"trigger": "IOPV溢价>0.5%", "scenario": "拥挤", "action": "禁买", "detail": "绝对不买，拒接飞刀", "direction": "禁买", "emoji": "🚫", "is_veto": True},
        {"trigger": "PMI连续2月≥50且过热", "scenario": "过热转移", "action": "转移", "detail": "经济过热，避险需求消退，减仓转A500", "direction": "减仓→A500", "emoji": "🔄", "priority_over_bond": True},
        {"trigger": "中债<1.8%", "scenario": "资产荒", "action": "绝对锁仓", "detail": "坚定持有，享受利差虹吸，不卖", "direction": "不动", "emoji": "🔒"},
        {"trigger": "1.8%≤中债≤2.0%", "scenario": "平稳期", "action": "观望", "detail": "维持现有仓位，不增不减", "direction": "不动", "emoji": "👀"},
        {"trigger": "中债>2.0%", "scenario": "收紧期", "action": "撤退", "detail": "股息优势削弱，分批减仓", "direction": "减仓", "emoji": "📉"},
    ],
    "515180": [
        {"trigger": "IOPV溢价>0.5%", "scenario": "拥挤", "action": "禁买", "detail": "绝对不买，拒接飞刀", "direction": "禁买", "emoji": "🚫", "is_veto": True},
        {"trigger": "PMI连续2月≥50且过热", "scenario": "过热转移", "action": "转移", "detail": "经济过热，果断减仓转A500", "direction": "减仓→A500", "emoji": "🔄", "priority_over_bond": True},
        {"trigger": "中债<1.8%", "scenario": "资产荒", "action": "绝对锁仓", "detail": "坚定持有，享受纯粹利差", "direction": "不动", "emoji": "🔒"},
        {"trigger": "1.8%≤中债≤2.0%", "scenario": "平稳期", "action": "观望", "detail": "维持现有仓位", "direction": "不动", "emoji": "👀"},
        {"trigger": "中债>2.0%", "scenario": "收紧期", "action": "撤退", "detail": "分批减仓撤退", "direction": "减仓", "emoji": "📉"},
    ],
    "159758": [
        {"trigger": "连续6周+跑输A500且幅度>3%", "scenario": "因子彻底失效", "action": "分3批减仓", "detail": "质量因子长期溃散，分3批卖出(每批1/3)，转投A500", "direction": "减仓→A500", "emoji": "🔥", "is_veto": True},
        {"trigger": "连续4周跑输A500", "scenario": "橙色预警", "action": "禁止加仓", "detail": "因子持续走弱，暂停一切加仓操作，密切监控", "direction": "不加仓", "emoji": "🔶"},
        {"trigger": "连续2周跑输A500", "scenario": "黄色预警", "action": "警惕观察", "detail": "因子短期走弱，不操作但提高关注", "direction": "观察", "emoji": "⚠️"},
        {"trigger": "PMI连续2月≥50且增幅≤0.3", "scenario": "温和复苏", "action": "协同进攻", "detail": "豁免减仓，同步加仓", "direction": "可加仓", "emoji": "📈"},
        {"trigger": "PMI连续2月≥50且增幅>0.5", "scenario": "过热", "action": "强制切换", "detail": "停止交易，切至A500", "direction": "斩仓→A500", "emoji": "⚡"},
        {"trigger": "连续跑赢A500", "scenario": "因子有效", "action": "维持增配", "detail": "Alpha有效，按计划持有", "direction": "不动", "emoji": "✅"},
    ],
    "159941": [
        {"trigger": "科技股财报暴雷跌>2%", "scenario": "分子崩盘", "action": "熔断静默", "detail": "无视美债位置，当日绝对禁止加仓", "direction": "暂停", "emoji": "🛑", "is_veto": True},
        {"trigger": "美债>4.3%", "scenario": "强压制", "action": "锁仓/暂停", "detail": "仅保留底仓，暂停重仓加仓", "direction": "不加仓", "emoji": "🔒"},
        {"trigger": "4.0%≤美债≤4.3%", "scenario": "震荡", "action": "定投", "detail": "不新增重仓，仅小额定投", "direction": "小额定投", "emoji": "💧"},
        {"trigger": "美债<4.0%", "scenario": "宽松", "action": "进攻", "detail": "估值压制解除，恢复正常加仓", "direction": "可加仓", "emoji": "📈"},
    ],
    "513180": [
        {"trigger": "南向连续3日净流出", "scenario": "分子崩盘", "action": "熔断", "detail": "暂停加仓", "direction": "暂停", "emoji": "🛑", "is_veto": True},
        {"trigger": "美债>4.3%", "scenario": "强压制", "action": "防守", "detail": "不重仓，仅留底仓", "direction": "不加仓", "emoji": "🔒"},
        {"trigger": "美债<4.3%+南向流入+政策利好", "scenario": "独立进攻", "action": "可独立大额加仓", "detail": "无须参考纳指", "direction": "可加仓", "emoji": "📈"},
        {"trigger": "南向连续流出+监管收紧", "scenario": "撤退", "action": "暂停加仓", "detail": "仅保留底仓", "direction": "减仓/不加", "emoji": "📉"},
    ],
    "563360": [
        {"trigger": "国家级强刺激", "scenario": "紧急右侧满仓", "action": "40%-50%主攻仓", "detail": "万亿刺激，A500获紧急满仓权(override)", "direction": "加仓", "emoji": "🚀", "is_override": True},
        {"trigger": "PMI连续2月≥50且增幅≤0.3", "scenario": "温和进攻", "action": "20%-30%卫星仓", "detail": "经济温和复苏，A500阶梯加仓", "direction": "加仓", "emoji": "🎯"},
        {"trigger": "PMI连续2月≥50且增幅>0.5", "scenario": "全面进攻", "action": "40%-50%主攻仓", "detail": "经济过热确认，大幅提仓", "direction": "加仓", "emoji": "🔥"},
        {"trigger": "PMI<50", "scenario": "衰退观望", "action": "≤10%观察仓", "detail": "PMI低于荣枯线，绝对禁止左侧抄底", "direction": "观望", "emoji": "🧊"},
        {"trigger": "PMI中间态", "scenario": "中性", "action": "维持现有仓位", "detail": "PMI≥50但未连续2月，或增幅0.3-0.5中间态", "direction": "维持", "emoji": "🛰️"},
    ],
}

_INDICATORS_FALLBACK = {
    "us_bond_10y": {"name": "美债10Y收益率", "unit": "%", "governs": ["159941", "513180"], "thresholds": [
        {"condition": ">4.3%", "label": "强压制", "min": 4.3, "max": 99},
        {"condition": "4.0%-4.3%", "label": "震荡", "min": 4.0, "max": 4.3},
        {"condition": "<4.0%", "label": "宽松", "min": -99, "max": 4.0},
    ]},
    "cn_bond_10y": {"name": "中债10Y收益率", "unit": "%", "governs": ["512890", "515180"], "thresholds": [
        {"condition": "<1.8%", "label": "资产荒", "min": -99, "max": 1.8},
        {"condition": "1.8%-2.0%", "label": "平稳", "min": 1.8, "max": 2.0},
        {"condition": ">2.0%", "label": "收紧", "min": 2.0, "max": 99},
    ]},
    "pmi": {"name": "制造业PMI", "unit": "", "governs": ["563360", "159758", "512890", "515180"], "thresholds": [
        {"condition": "连续2月≥50且增幅≤0.3", "label": "温和复苏", "min": 50, "max": 99, "delta_max": 0.3, "consec": True},
        {"condition": "连续2月≥50且增幅>0.5", "label": "过热/强复苏", "min": 50, "max": 99, "delta_min": 0.5, "consec": True},
        {"condition": "<50", "label": "衰退", "min": -99, "max": 50},
    ]},
    "relative_strength": {"name": "159758 vs A500强弱", "unit": "", "governs": ["159758"], "thresholds": [
        {"condition": "跑赢A500", "label": "因子有效", "value": "outperform"},
        {"condition": "连续1周跑输", "label": "观察", "value": "underperform_1w"},
        {"condition": "连续2周跑输", "label": "预警", "value": "underperform_2w"},
        {"condition": "连续4周跑输", "label": "橙色预警", "value": "underperform_4w"},
        {"condition": "连续6周+跑输幅度>3%", "label": "触发减仓", "value": "underperform_6w"},
    ]},
    "southbound": {"name": "南向资金", "unit": "", "governs": ["513180"], "thresholds": [
        {"condition": "连续流入+政策利好", "label": "独立进攻", "value": "inflow_policy"},
        {"condition": "连续流出+监管收紧", "label": "撤退", "value": "outflow_tight"},
    ]},
}

# ============================================================
# YAML 加载辅助函数
# ============================================================

def _load_yaml(filename: str) -> dict | None:
    """安全加载 YAML 配置文件"""
    filepath = CONFIG_DIR / filename
    if not filepath.exists():
        _logger.info("YAML 配置不存在，使用硬编码 fallback: %s", filename)
        return None
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
        _logger.info("已加载 YAML 配置: %s", filename)
        return data
    except Exception as e:
        _logger.warning("YAML 加载失败 %s: %s，使用硬编码 fallback", filename, e)
        return None


def _build_etf_list(yaml_data: dict | None) -> tuple[list, dict]:
    """从 YAML 数据构建 ETF_LIST 和 ETF_MAP"""
    if yaml_data is None:
        return _ETF_LIST_FALLBACK, _ETF_MAP_FALLBACK

    etf_list = []
    for item in yaml_data.get("etf_list", []):
        etf_list.append({
            "code": item["code"],
            "name": item["name"],
            "team": item["team"],
            "anchor": item["anchor"],
            "target_pct": item.get("target_pct", 0),
            "target_amt": item.get("target_amt", 0),
            "priority": item.get("priority", ""),
            "color": item.get("color", "#333333"),
        })

    etf_map = {e["code"]: e for e in etf_list}
    return etf_list, etf_map


def _build_strategy_rules(yaml_data: dict | None) -> dict:
    """从 YAML 数据构建 STRATEGY_RULES"""
    if yaml_data is None:
        return _STRATEGY_RULES_FALLBACK

    rules = {}
    for code, rule_list in yaml_data.get("strategy_rules", {}).items():
        rules[code] = []
        for r in rule_list:
            rules[code].append({
                "trigger": r.get("trigger", ""),
                "scenario": r.get("scenario", ""),
                "action": r.get("action", ""),
                "detail": r.get("detail", ""),
                "direction": r.get("direction", ""),
                "emoji": r.get("emoji", ""),
                "is_veto": r.get("is_veto", False),
                "priority_over_bond": r.get("priority_over_bond", False),
                "is_override": r.get("is_override", False),
            })
    return rules


def _build_indicators(yaml_data: dict | None) -> dict:
    """从 YAML 构建 INDICATORS"""
    if not yaml_data:
        return _INDICATORS_FALLBACK
    result = {}
    for key, ind in yaml_data.get("indicators", {}).items():
        result[key] = {
            "name": ind.get("name", key),
            "unit": ind.get("unit", ""),
            "governs": ind.get("governs", []),
            "thresholds": ind.get("thresholds", []),
        }
    return result if result else _INDICATORS_FALLBACK


# ============================================================
# 从 YAML 加载配置
# ============================================================

_etf_yaml = _load_yaml("etf_list.yaml")
_strategy_yaml = _load_yaml("strategy_rules.yaml")

ETF_LIST, ETF_MAP = _build_etf_list(_etf_yaml)
STRATEGY_RULES = _build_strategy_rules(_strategy_yaml)

# 从 YAML 加载其他配置（如有）
if _etf_yaml:
    _aa = _etf_yaml.get("asset_allocation", {})
    ASSET_ALLOCATION = {
        k: {"ratio": v["ratio"], "amount": v["amount"], "location": v.get("location", ""), "note": v.get("note", "")}
        for k, v in _aa.items()
    } if _aa else _ASSET_ALLOCATION_FALLBACK

    TOTAL_ASSETS = _etf_yaml.get("total_assets", 110.0)
    EQUITY_POOL = _etf_yaml.get("equity_pool", 33.0)

    _dw = _etf_yaml.get("dynamic_weight", {})
    DYNAMIC_WEIGHT = {
        "lookback_months": _dw.get("lookback_months", [3, 6, 12]),
        "equity_cap": {int(k): v for k, v in _dw.get("equity_cap", {3: 0.40, 6: 0.50, 12: 0.60}).items()},
        "a500_warm_pct": _dw.get("a500_warm_pct", 0.30),
        "a500_hot_pct": _dw.get("a500_hot_pct", 0.50),
        "post_circuit_single_max": _dw.get("post_circuit_single_max", 0.15),
    } if _dw else _DYNAMIC_WEIGHT_FALLBACK

    _teams = _etf_yaml.get("teams", {})
    TEAMS = {
        k: {"icon": v.get("icon", ""), "etfs": v.get("etfs", []), "anchor": v.get("anchor", "")}
        for k, v in _teams.items()
    } if _teams else _TEAMS_FALLBACK

    _rr = _etf_yaml.get("risk_rules", {})
    RISK_RULES = {k: v for k, v in _rr.items()} if _rr else _RISK_RULES_FALLBACK

    DAILY_REFLECTION = _etf_yaml.get("daily_reflection", _DAILY_REFLECTION_FALLBACK)

    INDICATORS = _build_indicators(_strategy_yaml) if _strategy_yaml else _INDICATORS_FALLBACK
else:
    ASSET_ALLOCATION = _ASSET_ALLOCATION_FALLBACK
    TOTAL_ASSETS = 110.0
    EQUITY_POOL = 33.0
    DYNAMIC_WEIGHT = _DYNAMIC_WEIGHT_FALLBACK
    TEAMS = _TEAMS_FALLBACK
    RISK_RULES = _RISK_RULES_FALLBACK
    DAILY_REFLECTION = _DAILY_REFLECTION_FALLBACK
    INDICATORS = _INDICATORS_FALLBACK

# ============================================================
# 验证配置加载
# ============================================================
_logger.info(
    "配置加载完成: ETF列表=%d只, 策略规则=%d只, 编队=%d个",
    len(ETF_LIST), len(STRATEGY_RULES), len(TEAMS),
)
