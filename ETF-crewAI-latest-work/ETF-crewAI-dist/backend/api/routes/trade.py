"""交易执行 API"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Literal
from datetime import datetime
from backend.utils.dashboard_import import dm

router = APIRouter()

class TradeReq(BaseModel):
    code: str; name: str; action: Literal["买入", "卖出"]
    shares: float = Field(gt=0); price: float = Field(gt=0); amount: float = Field(gt=0)
    reason: str = ""; date: str = ""

class TradeRec(BaseModel):
    id: int; code: str; name: str; action: str; shares: float; price: float
    amount: float; reason: str; date: str; created_at: str

@router.post("/api/trade")
async def execute_trade(t: TradeReq):
    try:
        trades = dm.load_trades()
        rec = {"id": len(trades)+1, **t.dict(), "date": t.date or datetime.now().strftime("%Y-%m-%d"), "created_at": datetime.now().isoformat()}
        trades.append(rec); dm.save_trades(trades)
        return {"status": "ok", "trade": TradeRec(**rec)}
    except Exception as e: raise HTTPException(status_code=500, detail=str(e))

@router.get("/api/trades")
async def get_trades(limit: int = 50):
    ts = dm.load_trades(); return {"trades": ts[-limit:], "total": len(ts)}
