"""
策略推导引擎 - 根据宏观指标自动推导每只ETF的操作策略
核心设计:
1. 黑天鹅/veto规则优先于普通规则
2. A500的唯一发令枪是PMI（美债仅辅助环境）
3. PMI增幅用绝对点差（非相对百分比）
4. PMI温和/过热轨道都需要"连续2月≥50"前提
"""

try:
    from .config import INDICATORS, STRATEGY_RULES, ETF_MAP
    from .data_manager import load_observations, get_observation_dates, save_attribution
except ImportError:
    from config import INDICATORS, STRATEGY_RULES, ETF_MAP
    from data_manager import load_observations, get_observation_dates, save_attribution
from datetime import date


def classify_indicator(indicator_key, value):
    """根据指标值判定当前所处的阈值区间"""
    if indicator_key not in INDICATORS:
        return "未知", "无数据"
    
    ind = INDICATORS[indicator_key]
    for th in ind["thresholds"]:
        if "min" in th and "max" in th:
            if th["min"] <= value < th["max"]:
                return th["condition"], th["label"]
        if "value" in th:
            # 离散值判断
            pass
    return "未匹配", "需人工判断"


def _coerce_float(value):
    """将输入安全转换为 float，失败返回 None。"""
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _get_pmi_prev(obs_date_str, observations, current_pmi=None):
    """获取上上月 PMI。

    优先级：
    1. 当前观测数据中的 `pmi_prev`
    2. 历史观测中与当前 `pmi_last` 同值的一条记录的 `pmi_prev`
    3. 历史观测中最近一个与当前 `pmi_last` 不同的有效 `pmi_last/pmi`
    """
    prev_pmi = observations.get("pmi_prev")
    if prev_pmi is not None:
        return _coerce_float(prev_pmi)

    if not obs_date_str:
        return None

    history_dates = [d for d in get_observation_dates() if d < obs_date_str]

    # 2. 优先找“同一组月度数据”的历史记录中的 pmi_prev
    if current_pmi is not None:
        for hist_date in history_dates:
            hist_obs = load_observations(hist_date)
            hist_last = _coerce_float(hist_obs.get("pmi_last") or hist_obs.get("pmi"))
            hist_prev = _coerce_float(hist_obs.get("pmi_prev"))
            if hist_last is None or hist_prev is None:
                continue
            if round(hist_last, 2) == round(current_pmi, 2):
                return hist_prev

    # 3. 再找最近一个不同于当前 pmi_last 的有效 PMI 值
    for hist_date in history_dates:
        hist_obs = load_observations(hist_date)
        hist_last = _coerce_float(hist_obs.get("pmi_last") or hist_obs.get("pmi"))
        if hist_last is None or hist_last < 40.0:
            continue
        if current_pmi is None or round(hist_last, 2) != round(current_pmi, 2):
            return hist_last

    return None


def derive_strategy(code, observations, obs_date=None):
    """
    根据当前观测数据，推导指定ETF的策略
    
    Args:
        code: ETF代码
        observations: dict, 当前观测数据
        obs_date: str, 观测日期（ISO格式），用于读取上月数据
    
    Returns:
        list of dict, 每项包含 {rule, matched, signal}
    """
    rules = STRATEGY_RULES.get(code, [])
    results = []
    
    us_bond = observations.get("us_bond_10y")
    cn_bond = observations.get("cn_bond_10y")
    # PMI: pmi_last=上月PMI, pmi=兼容旧字段
    pmi = _coerce_float(observations.get("pmi_last") or observations.get("pmi"))
    prev_pmi = _get_pmi_prev(obs_date, observations, pmi)
    
    pmi_consec = observations.get("pmi_consec_above_50", False)
    relative_strength = observations.get("relative_strength")
    southbound = observations.get("southbound")
    tech_earnings_crash = observations.get("tech_earnings_crash", False)
    policy_stimulus = observations.get("policy_stimulus", False)
    iopv_warning = observations.get("iopv_warning", False)
    
    # PMI 增幅统一使用绝对点差（上月 PMI - 上上月 PMI）
    if pmi is not None and prev_pmi is not None:
        pmi_delta = round(pmi - prev_pmi, 2)
    else:
        pmi_delta = _coerce_float(observations.get("pmi_delta"))
    
    # FIX #7: 判断PMI连续2月≥50 — 用当前观测中的pmi_last和pmi_prev
    pmi_2m_consec = False
    if pmi is not None and prev_pmi is not None:
        pmi_2m_consec = (pmi >= 50 and prev_pmi >= 50)
    elif pmi_consec:
        pmi_2m_consec = True
    
    for rule in rules:
        matched = False
        trigger = rule["trigger"]
        
        # ===== 黑天鹅 / Veto 规则（is_veto=True）=====
        if trigger == "科技股财报暴雷跌>2%":
            matched = tech_earnings_crash
        elif trigger == "南向连续3日净流出":
            matched = southbound == "outflow_3d"
        elif trigger == "连续6周+跑输A500且幅度>3%":
            # V2: 最高优先级veto，6周+跑输幅度>3%触发分批减仓
            matched = relative_strength == "underperform_6w"
        elif trigger == "连续4周跑输A500":
            # V2: 橙色预警，禁止加仓
            matched = relative_strength == "underperform_4w"
        elif trigger == "连续2周跑输A500":
            # V2: 黄色预警（原veto降级为观察）
            matched = relative_strength == "underperform_2w"
        elif trigger == "IOPV溢价>0.5%":
            # FIX #11: IOPV使用观测数据中的iopv_warning标志
            matched = iopv_warning
        
        # ===== Override 规则（is_override=True）=====
        elif trigger == "国家级强刺激":
            # FIX #4: A500强刺激独立规则，不会被美债elif吃掉
            matched = policy_stimulus
        
        # ===== A500 PMI驱动规则（FIX #1: A500只看PMI）=====
        elif trigger == "PMI连续2月≥50且增幅≤0.3":
            # FIX #5: 温和轨道需要连续2月≥50
            matched = pmi_2m_consec and (pmi_delta is not None and pmi_delta <= 0.3)
        elif trigger == "PMI连续2月≥50且增幅>0.5":
            # FIX #5: 过热轨道需要连续2月≥50
            matched = pmi_2m_consec and (pmi_delta is not None and pmi_delta > 0.5)
        elif trigger == "PMI<50":
            matched = pmi is not None and pmi < 50
        elif trigger == "PMI中间态":
            # PMI≥50但未连续2月，或增幅在0.3-0.5之间
            matched = (pmi is not None and pmi >= 50 and 
                       (not pmi_2m_consec or 
                        (pmi_delta is not None and 0.3 < pmi_delta <= 0.5)))
        
        # ===== 159758 PMI规则 =====
        # (使用与A500相同的PMI连续2月条件)
        # trigger名称与A500一致，在159758中也生效
        
        # ===== 美债10Y相关判断 =====
        elif trigger == "美债>4.3%" and us_bond is not None:
            matched = us_bond > 4.3
        elif trigger == "4.0%≤美债≤4.3%" and us_bond is not None:
            matched = 4.0 <= us_bond <= 4.3
        elif trigger == "美债<4.0%" and us_bond is not None:
            matched = us_bond < 4.0
        elif trigger == "美债<4.3%+南向流入+政策利好" and us_bond is not None:
            # FIX #3: 南向映射修复 — "inflow_policy"而非"inflow"
            matched = us_bond < 4.3 and southbound == "inflow_policy"
        
        # ===== 中债10Y相关判断 =====
        elif trigger == "中债<1.8%" and cn_bond is not None:
            matched = cn_bond < 1.8
        elif trigger == "1.8%≤中债≤2.0%" and cn_bond is not None:
            matched = 1.8 <= cn_bond <= 2.0
        elif trigger == "中债>2.0%" and cn_bond is not None:
            matched = cn_bond > 2.0
        
        # ===== PMI触发防御组撤退（FIX #8: 与强刺激解耦）=====
        elif trigger == "PMI连续2月≥50且过热":
            # 防御组撤退条件：PMI过热（连续2月≥50 + 增幅>0.5），无需强刺激
            matched = pmi_2m_consec and (pmi_delta is not None and pmi_delta > 0.5)
        
        # ===== 相对强弱 =====
        elif trigger == "连续跑赢A500":
            matched = relative_strength == "outperform"
        
        # ===== 南向资金 =====
        elif trigger == "南向连续流出+监管收紧":
            matched = southbound == "outflow_tight"
        
        results.append({
            "rule": rule,
            "matched": matched,
            "signal": rule["direction"] if matched else "—",
        })
    
    return results


def log_attribution(observations, obs_date=None):
    """V2新增：记录当日策略推导的归因快照
    
    在盘前观测保存后调用，将每条规则的触发/未触发状态记录到 attribution_log
    """
    from data_manager import load_attribution, save_attribution
    
    if obs_date is None:
        obs_date = date.today().isoformat()
    
    all_codes = list(STRATEGY_RULES.keys())
    snapshot = {
        "obs_date": obs_date,
        "etfs": {},
    }
    
    for code in all_codes:
        rules_result = derive_strategy(code, observations, obs_date)
        etf_log = []
        for r in rules_result:
            etf_log.append({
                "trigger": r["rule"]["trigger"],
                "scenario": r["rule"]["scenario"],
                "direction": r["rule"]["direction"],
                "matched": r["matched"],
            })
        snapshot["etfs"][code] = etf_log
    
    save_attribution(obs_date, snapshot)
    return snapshot


def get_active_rule(code, observations, obs_date=None):
    """获取当前最优先的活跃规则。"""
    results = derive_strategy(code, observations, obs_date)

    for r in results:
        if r["matched"] and r["rule"].get("is_veto"):
            return r["rule"]

    for r in results:
        if r["matched"] and r["rule"].get("is_override"):
            return r["rule"]

    for r in results:
        if r["matched"] and r["rule"].get("priority_over_bond"):
            return r["rule"]

    for r in results:
        if r["matched"]:
            return r["rule"]

    return None


def get_active_signal(code, observations, obs_date=None):
    """获取当前最优先的活跃信号。"""
    rule = get_active_rule(code, observations, obs_date)
    if rule:
        return rule["emoji"], rule["direction"], rule["action"], rule["detail"]
    return "⏸️", "无信号", "绝对静默", "双手离开键盘"


def get_all_signals(observations, obs_date=None):
    """获取所有ETF的当前信号"""
    signals = {}
    for code in STRATEGY_RULES:
        emoji, direction, action, detail = get_active_signal(code, observations, obs_date)
        signals[code] = {
            "emoji": emoji,
            "direction": direction,
            "action": action,
            "detail": detail,
            "name": ETF_MAP[code]["name"],
            "team": ETF_MAP[code]["team"],
        }
    return signals
