"""持仓管理 API"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from datetime import datetime
from backend.utils.dashboard_import import dm

router = APIRouter()

class PositionUpdate(BaseModel):
    code: str; shares: float; cost_price: float

@router.get("/api/positions")
async def get_positions():
    try: return dm.get_portfolio_summary()
    except Exception as e: raise HTTPException(status_code=500, detail=str(e))

@router.post("/api/positions")
async def update_position(up: PositionUpdate):
    try:
        pos = dm.load_positions()
        pos[up.code] = {"code": up.code, "shares": up.shares, "cost_price": up.cost_price, "updated_at": datetime.now().isoformat()}
        dm.save_positions(pos)
        return {"status": "ok", "code": up.code}
    except Exception as e: raise HTTPException(status_code=500, detail=str(e))
