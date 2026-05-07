"""策略信号推导 API"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from backend.utils.dashboard_import import dashboard_config as dc, strategy_engine as se

router = APIRouter()

class SignalRequest(BaseModel):
    us_bond_10y: float = Field(..., ge=0, le=10)
    cn_bond_10y: float = Field(..., ge=0, le=5)
    pmi_last: float = Field(..., ge=40, le=55)
    pmi_prev: float = Field(..., ge=40, le=55)
    relative_strength: str = "unknown"
    southbound: str = "unknown"
    fed_policy: str = "维持不变"
    tech_earnings_crash: bool = False
    policy_stimulus: bool = False
    dxy: float = 104.0
    iopv_warning: bool = False

class ETFSignal(BaseModel):
    code: str; name: str; team: str; action: str; direction: str
    emoji: str; detail: str; is_veto: bool = False; is_override: bool = False

class SignalResponse(BaseModel):
    signals: list[ETFSignal]; market_summary: str; risk_level: str
    disclaimer: str = "⚠️ 以上信号仅供参考，不构成投资建议。"


def _normalize_relative_strength(value: str) -> str:
    mapping = {
        "强势": "outperform",
        "跑赢A500": "outperform",
        "弱势": "underperform_2w",
        "连续2周跑输": "underperform_2w",
        "连续4周跑输": "underperform_4w",
        "连续6周跑输": "underperform_6w",
        "震荡": "unknown",
    }
    return mapping.get(value, value)


def _normalize_southbound(value: str) -> str:
    mapping = {
        "净流入": "inflow_policy",
        "连续流入+政策利好": "inflow_policy",
        "净流出": "outflow_tight",
        "连续流出+监管收紧": "outflow_tight",
        "连续3日净流出": "outflow_3d",
        "平衡": "unknown",
    }
    return mapping.get(value, value)


@router.post("/api/signals", response_model=SignalResponse)
async def derive_signals(req: SignalRequest):
    try:
        obs = {"us_bond_10y": req.us_bond_10y, "cn_bond_10y": req.cn_bond_10y,
               "pmi_last": req.pmi_last, "pmi_prev": req.pmi_prev,
               "pmi_delta": round(req.pmi_last - req.pmi_prev, 2),
               "pmi_consec_above_50": req.pmi_last >= 50 and req.pmi_prev >= 50,
               "relative_strength": _normalize_relative_strength(req.relative_strength),
               "southbound": _normalize_southbound(req.southbound),
               "fed_policy": req.fed_policy, "tech_earnings_crash": req.tech_earnings_crash,
               "policy_stimulus": req.policy_stimulus, "dxy": req.dxy, "iopv_warning": req.iopv_warning}
        signals = []
        for etf in dc.ETF_LIST:
            r = se.get_active_rule(etf["code"], obs) or {}
            if req.iopv_warning and not r.get("is_veto"):
                r = {
                    "action": "禁买",
                    "direction": "禁买",
                    "emoji": "🚫",
                    "detail": "IOPV溢价超过0.5%，全标的硬性禁买",
                    "is_veto": True,
                }
            signals.append(ETFSignal(code=etf["code"], name=etf["name"], team=etf["team"],
                action=r.get("action","观望"), direction=r.get("direction","不动"),
                emoji=r.get("emoji","👀"), detail=r.get("detail",""),
                is_veto=r.get("is_veto",False), is_override=r.get("is_override",False)))
        parts = []
        if req.us_bond_10y > 4.3: parts.append(f"美债{req.us_bond_10y}%>4.3%强压制")
        elif req.us_bond_10y < 4.0: parts.append(f"美债{req.us_bond_10y}%<4.0%宽松")
        if req.pmi_last >= 50 and req.pmi_prev >= 50:
            d = req.pmi_last - req.pmi_prev
            parts.append(f"PMI连续2月≥50({'过热' if d>0.5 else '温和复苏'},{d:+.2f})")
        risk = "高" if (req.tech_earnings_crash or req.iopv_warning) else ("中" if any(s.is_veto for s in signals) else "低")
        return SignalResponse(signals=signals, market_summary=" | ".join(parts) if parts else "市场状态平稳", risk_level=risk)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
