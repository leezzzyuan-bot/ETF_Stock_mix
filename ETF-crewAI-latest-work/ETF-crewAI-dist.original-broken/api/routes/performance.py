"""业绩归因 API"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from backend.utils.dashboard_import import dm
from tools.recommendation_tracker import get_tracker

router = APIRouter()

class PerfData(BaseModel):
    total_value: float; total_cost: float; total_pnl: float; total_pnl_pct: float
    period_return: float; win_rate: float; avg_return: float
    max_return: float; min_return: float
    total_recommendations: int; tracked_recommendations: int
    disclaimer: str = "⚠️ 业绩数据仅供参考，不构成投资建议。"

@router.get("/api/performance")
async def get_performance(days: int = 30):
    try:
        s = dm.get_portfolio_summary(); ts = get_tracker().get_performance_summary(days)
        return PerfData(total_value=s.get("total_value",0), total_cost=s.get("total_cost",0),
            total_pnl=s.get("total_profit_loss",0), total_pnl_pct=s.get("total_profit_loss_pct",0),
            period_return=ts.get("avg_return",0), win_rate=ts.get("win_rate",0),
            avg_return=ts.get("avg_return",0), max_return=ts.get("max_return",0),
            min_return=ts.get("min_return",0), total_recommendations=ts.get("total",0),
            tracked_recommendations=ts.get("tracked",0))
    except Exception as e: raise HTTPException(status_code=500, detail=str(e))
