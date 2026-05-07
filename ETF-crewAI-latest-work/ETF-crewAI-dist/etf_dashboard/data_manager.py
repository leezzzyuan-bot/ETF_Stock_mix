"""
数据持久化管理 - JSON文件读写
"""

import json
import os
import importlib.util
from datetime import date, datetime

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")


def _ensure_dir():
    os.makedirs(DATA_DIR, exist_ok=True)


def _path(name):
    _ensure_dir()
    return os.path.join(DATA_DIR, f"{name}.json")


def _load(name):
    p = _path(name)
    if os.path.exists(p):
        with open(p, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def _save(name, data):
    p = _path(name)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def _load_local_config():
    """Load the dashboard config module by file path.

    Backend routes import this module dynamically, where a top-level
    ``import config`` may resolve to the application config package instead of
    ``etf_dashboard/config.py``. File-path loading keeps the dashboard data
    helpers portable inside the distribution package.
    """
    config_path = os.path.join(os.path.dirname(__file__), "config.py")
    spec = importlib.util.spec_from_file_location("etf_dashboard_runtime_config", config_path)
    if spec is None or spec.loader is None:
        raise ImportError("Unable to load etf_dashboard/config.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ============================================================
# 观测数据
# ============================================================
def load_observations(obs_date=None):
    """加载指定日期的观测数据，默认今天"""
    if obs_date is None:
        obs_date = date.today().isoformat()
    all_data = _load("observations")
    return all_data.get(obs_date, {})


def save_observations(obs_date, data):
    """保存指定日期的观测数据"""
    all_data = _load("observations")
    all_data[obs_date] = data
    _save("observations", all_data)


def get_observation_dates():
    """获取所有有记录的日期"""
    all_data = _load("observations")
    return sorted(all_data.keys(), reverse=True)


# ============================================================
# 持仓数据
# ============================================================
def load_positions():
    """加载当前持仓"""
    return _load("positions")


def save_positions(data):
    """保存当前持仓"""
    _save("positions", data)


def init_position(code, shares=0, avg_price=0.0, cost_price=None):
    """初始化一个ETF的持仓"""
    positions = load_positions()
    if cost_price is None:
        cost_price = avg_price
    positions[code] = {
        "shares": shares,
        "avg_price": avg_price,
        "cost_price": cost_price,
        "total_cost": shares * cost_price,
        "updated": date.today().isoformat(),
    }
    save_positions(positions)


def update_position(code, shares_delta, trade_price, direction):
    """更新持仓（加仓/减仓后）
    
    买入均价(avg_price)的计算逻辑:
    - 买入/加仓/定投: 新均价 = (旧总成本 + 新增成本) / 新总份额 — 加权平均
    - 卖出/减仓/斩仓: 均价不变 — 减仓不改变历史买入均价
    """
    positions = load_positions()
    pos = positions.get(code, {"shares": 0, "avg_price": 0, "total_cost": 0})
    # 兼容旧数据中的 cost_price 字段
    if "avg_price" not in pos and "cost_price" in pos:
        pos["avg_price"] = pos["cost_price"]
    
    old_shares = pos.get("shares", 0)
    old_cost = pos.get("total_cost", 0)
    old_avg = pos.get("avg_price", 0)

    if direction in ("买入", "加仓", "定投"):
        new_shares = old_shares + shares_delta
        new_cost = old_cost + shares_delta * trade_price
        new_avg = new_cost / new_shares if new_shares > 0 else 0
    else:  # 卖出/减仓/斩仓
        new_shares = max(old_shares - shares_delta, 0)
        new_cost = old_avg * new_shares  # 按买入均价计算剩余成本
        new_avg = old_avg  # 减仓不影响买入均价

    pos["shares"] = new_shares
    pos["avg_price"] = new_avg
    pos["total_cost"] = new_cost
    pos["updated"] = date.today().isoformat()
    # 清理旧字段
    if "cost_price" in pos:
        del pos["cost_price"]
    positions[code] = pos
    save_positions(positions)


# ============================================================
# 交易记录
# ============================================================
def load_trades():
    """加载全部交易记录"""
    trades = _load("trades")
    return trades if isinstance(trades, list) else []


def save_trades(trades):
    """保存完整交易记录列表（供 FastAPI 交易接口使用）"""
    _save("trades", trades if isinstance(trades, list) else [])


def save_trade(trade):
    """保存一条交易记录"""
    trades = _load("trades")
    if not isinstance(trades, list):
        trades = []
    trade["id"] = len(trades) + 1
    trade["timestamp"] = datetime.now().isoformat()
    trades.append(trade)
    _save("trades", trades)


def get_portfolio_summary(cash=0.0):
    """返回前端持仓页需要的组合摘要。

    该函数只使用本地持仓 JSON 和配置目标仓位，不主动联网拉行情，避免
    页面加载因外部数据源波动而失败。实时价格可由持仓中的 last_nav 或
    current_price 字段提供；没有时使用成本价作为保守兜底。
    """
    cfg = _load_local_config()
    positions = load_positions()
    if not isinstance(positions, dict):
        positions = {}

    etf_map = getattr(cfg, "ETF_MAP", {})
    configured_codes = [item["code"] for item in getattr(cfg, "ETF_LIST", [])]
    all_codes = list(dict.fromkeys(configured_codes + list(positions.keys())))

    rows = []
    total_value = 0.0
    total_cost = 0.0

    for code in all_codes:
        pos = positions.get(code, {})
        if not isinstance(pos, dict):
            pos = {}

        meta = etf_map.get(code, {})
        shares = float(pos.get("shares", 0) or 0)
        cost_price = float(pos.get("avg_price", pos.get("cost_price", 0)) or 0)
        current_price = float(pos.get("last_nav", pos.get("current_price", cost_price)) or 0)
        market_value = shares * current_price
        cost = float(pos.get("total_cost", shares * cost_price) or 0)
        profit_loss = market_value - cost
        profit_loss_pct = (profit_loss / cost * 100) if cost else 0.0

        total_value += market_value
        total_cost += cost

        rows.append({
            "code": code,
            "name": meta.get("name", pos.get("name", code)),
            "shares": shares,
            "cost_price": cost_price,
            "current_price": current_price,
            "market_value": market_value,
            "profit_loss": profit_loss,
            "profit_loss_pct": profit_loss_pct,
            "target_pct": float(meta.get("target_pct", 0) or 0) * 100,
            "current_pct": 0.0,
            "deviation": 0.0,
        })

    for row in rows:
        row["current_pct"] = (row["market_value"] / total_value * 100) if total_value else 0.0
        row["deviation"] = row["current_pct"] - row["target_pct"]

    total_profit_loss = total_value - total_cost
    return {
        "total_value": total_value,
        "total_cost": total_cost,
        "total_profit_loss": total_profit_loss,
        "total_profit_loss_pct": (total_profit_loss / total_cost * 100) if total_cost else 0.0,
        "positions": rows,
        "cash": float(cash or 0),
        "disclaimer": "以上持仓与业绩数据仅供参考，不构成投资建议。",
    }


# ============================================================
# 交易确认机制（V2新增）
# ============================================================
def preview_trade(code, direction, shares, trade_price, current_price=None):
    """预览交易效果
    
    Args:
        code: ETF代码
        direction: 交易方向（买入/加仓/定投/卖出/减仓/斩仓）
        shares: 交易数量
        trade_price: 交易价格
        current_price: 当前市价（用于计算预估价值）
    
    Returns:
        dict: 包含交易预览信息
    """
    positions = load_positions()
    pos = positions.get(code, {"shares": 0, "avg_price": 0, "total_cost": 0})
    
    old_shares = pos.get("shares", 0)
    old_avg_price = pos.get("avg_price", 0)
    old_total_cost = pos.get("total_cost", 0)
    
    trade_amount = shares * trade_price
    
    if direction in ("买入", "加仓", "定投"):
        new_shares = old_shares + shares
        new_total_cost = old_total_cost + trade_amount
        new_avg_price = new_total_cost / new_shares if new_shares > 0 else 0
        change_type = "增加"
    else:  # 卖出/减仓/斩仓
        if shares > old_shares:
            return {
                "valid": False,
                "error": f"卖出数量({shares})超过持仓数量({old_shares})"
            }
        new_shares = old_shares - shares
        new_total_cost = old_avg_price * new_shares
        new_avg_price = old_avg_price  # 减仓不改变均价
        change_type = "减少"
    
    # 计算预估市值
    est_market_value = new_shares * (current_price or trade_price)
    
    return {
        "valid": True,
        "code": code,
        "direction": direction,
        "shares": shares,
        "trade_price": trade_price,
        "trade_amount": trade_amount,
        "change_type": change_type,
        "before": {
            "shares": old_shares,
            "avg_price": round(old_avg_price, 4),
            "total_cost": round(old_total_cost, 2),
        },
        "after": {
            "shares": new_shares,
            "avg_price": round(new_avg_price, 4),
            "total_cost": round(new_total_cost, 2),
            "est_market_value": round(est_market_value, 2),
        },
        "change": {
            "shares_delta": shares if direction in ("买入", "加仓", "定投") else -shares,
            "cost_delta": trade_amount if direction in ("买入", "加仓", "定投") else -trade_amount,
        }
    }


def confirm_and_execute_trade(code, direction, shares, trade_price, confirm_id=None):
    """执行交易（带确认机制）
    
    Args:
        code: ETF代码
        direction: 交易方向
        shares: 交易数量
        trade_price: 交易价格
        confirm_id: 确认ID（用于幂等性检查）
    
    Returns:
        dict: 执行结果
    """
    # 验证输入
    if shares <= 0:
        return {"success": False, "error": "交易数量必须大于0"}
    
    if trade_price <= 0:
        return {"success": False, "error": "交易价格必须大于0"}
    
    # 预览交易
    preview = preview_trade(code, direction, shares, trade_price)
    if not preview["valid"]:
        return {"success": False, "error": preview["error"]}
    
    # 更新持仓
    update_position(code, shares, trade_price, direction)
    
    # 保存交易记录
    trade_record = {
        "code": code,
        "direction": direction,
        "shares": shares,
        "price": trade_price,
        "amount": shares * trade_price,
        "confirm_id": confirm_id,
        "preview": preview,
    }
    save_trade(trade_record)
    
    return {
        "success": True,
        "message": f"交易成功！{direction} {code} {shares}份",
        "trade": trade_record,
        "preview": preview,
    }


def get_pending_trades():
    """获取待确认的交易（预留接口）"""
    return []


# ============================================================
# 风控记录
# ============================================================
def load_risk_checks():
    """加载风控检查记录"""
    return _load("risk_checks")


def save_risk_check(check_date, data):
    """保存指定日期的风控检查"""
    all_data = _load("risk_checks")
    all_data[check_date] = data
    _save("risk_checks", all_data)


# ============================================================
# 盘后三省
# ============================================================
def load_reflections():
    return _load("reflections")


def save_reflection(check_date, answers):
    all_data = _load("reflections")
    all_data[check_date] = answers
    _save("reflections", all_data)


# ============================================================
# 违规冲动记录（V2新增：盘后三省增强）
# ============================================================
IMPULSE_CATEGORIES = [
    "想逆信号加仓",
    "想逆信号减仓/卖出",
    "想追涨热门板块",
    "想抄底'便宜'的ETF",
    "想绕过IOPV禁令",
    "想忽略熔断信号",
    "其他冲动",
]


def load_impulses():
    """加载所有违规冲动记录"""
    return _load("impulses")


def save_impulse(impulse_date, category, description=""):
    """保存一条违规冲动记录"""
    all_data = _load("impulses")
    if not isinstance(all_data, list):
        all_data = []
    all_data.append({
        "date": impulse_date,
        "category": category,
        "description": description,
        "timestamp": datetime.now().isoformat(),
    })
    _save("impulses", all_data)


def get_impulse_stats():
    """统计违规冲动按类别和月份的分布"""
    all_data = _load("impulses")
    if not isinstance(all_data, list):
        all_data = []

    by_category = {}
    by_month = {}

    for item in all_data:
        cat = item.get("category", "未知")
        by_category[cat] = by_category.get(cat, 0) + 1

        d = item.get("date", "")[:7]  # YYYY-MM
        if d:
            by_month[d] = by_month.get(d, 0) + 1

    return {
        "total": len(all_data),
        "by_category": by_category,
        "by_month": dict(sorted(by_month.items())),
        "recent": all_data[-20:] if len(all_data) > 20 else all_data,
    }


# ============================================================
# 归因日志（V2新增：业绩归因基础设施）
# ============================================================
def load_attribution():
    """加载归因日志"""
    return _load("attribution_log")


def save_attribution(day_key, data):
    """保存某日的归因快照"""
    all_data = _load("attribution_log")
    all_data[day_key] = data
    _save("attribution_log", all_data)


def get_attribution_dates():
    """获取所有有归因记录的日期"""
    all_data = _load("attribution_log")
    return sorted(all_data.keys(), reverse=True)


# ============================================================
# 季度再平衡辅助（V2新增）
# ============================================================
REBALANCE_QUARTERS = {
    1: {"start": "01-01", "end": "03-31", "check_date": "03-31"},
    2: {"start": "04-01", "end": "06-30", "check_date": "06-30"},
    3: {"start": "07-01", "end": "09-30", "check_date": "09-30"},
    4: {"start": "10-01", "end": "12-31", "check_date": "12-31"},
}


def get_current_quarter(today=None):
    """返回当前季度信息"""
    if today is None:
        today = date.today()
    q = (today.month - 1) // 3 + 1
    year = today.year
    info = REBALANCE_QUARTERS[q].copy()
    check = f"{year}-{info['check_date']}"
    check_date = date.fromisoformat(check)
    days_until = (check_date - today).days
    return {
        "quarter": q,
        "year": year,
        "check_date": check_date,
        "days_until": days_until,
        "start": f"{year}-{info['start']}",
        "end": f"{year}-{info['end']}",
    }
