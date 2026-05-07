"""风控熔断 API"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from backend.utils.dashboard_import import dm, dashboard_config as dc

router = APIRouter()

class CB(BaseModel):
    level: str; label: str; triggered: bool; message: str

class RiskStatus(BaseModel):
    circuit_breaker: CB; iopv_warning: bool; tech_crash: bool; policy_stimulus: bool
    position_warnings: list[str]; risk_rules: dict
    disclaimer: str = "⚠️ 风控数据仅供参考，不构成投资建议。"

@router.get("/api/risk")
async def get_risk():
    try:
        obs = dm.load_observations()
        cb = CB(level="none", label="正常", triggered=False, message="正常运行")
        if obs.get("tech_earnings_crash") or obs.get("iopv_warning"):
            cb = CB(level="label1", label="一级熔断", triggered=True, message="禁止开仓")
        warns = []
        for code, pos in dm.load_positions().items():
            if pos.get("deviation", 0) > 5: warns.append(f"{code} 偏离{pos['deviation']:+.1f}%")
            if pos.get("profit_loss_pct", 0) < -10: warns.append(f"{code} 亏损{pos['profit_loss_pct']:.1f}%")
        return RiskStatus(circuit_breaker=cb, iopv_warning=obs.get("iopv_warning",False),
            tech_crash=obs.get("tech_earnings_crash",False), policy_stimulus=obs.get("policy_stimulus",False),
            position_warnings=warns, risk_rules=dc.RISK_RULES)
    except Exception as e: raise HTTPException(status_code=500, detail=str(e))
