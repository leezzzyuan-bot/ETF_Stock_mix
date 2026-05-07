"""阈值速查 API"""
from fastapi import APIRouter
from backend.utils.dashboard_import import dashboard_config as dc

router = APIRouter()

@router.get("/api/thresholds")
async def get_thresholds():
    return {"strategy_rules": dc.STRATEGY_RULES, "indicators": dc.INDICATORS,
            "risk_rules": dc.RISK_RULES, "etf_list": dc.ETF_LIST,
            "disclaimer": "⚠️ 阈值规则仅供参考，不构成投资建议。"}
