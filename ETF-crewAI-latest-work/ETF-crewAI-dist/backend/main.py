"""
FastAPI 后端主入口 v2.0
"""

import logging
import threading

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import compat  # noqa: F401 — apply CrewAI Pydantic V2 compatibility patches

from backend.api.routes import analyze_router
from backend.api.routes.signals import router as signals_router
from backend.api.routes.positions import router as positions_router
from backend.api.routes.trade import router as trade_router
from backend.api.routes.risk import router as risk_router
from backend.api.routes.performance import router as performance_router
from backend.api.routes.thresholds import router as thresholds_router

_logger = logging.getLogger(__name__)

app = FastAPI(
    title="ETF 量化分析 API",
    description="基于 CrewAI 的 ETF 投资分析后端服务",
    version="2.0.0",
)

# 安全加固: CORS 限制为本地开发地址
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost", "http://127.0.0.1"],
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册所有路由
app.include_router(analyze_router)
app.include_router(signals_router)
app.include_router(positions_router)
app.include_router(trade_router)
app.include_router(risk_router)
app.include_router(performance_router)
app.include_router(thresholds_router)


@app.on_event("startup")
async def _startup_cache_warmup():
    """Pre-warm macro data cache and start LLM health monitor."""
    def _warm():
        try:
            from data.cache_warmup import warmup_all
            count = warmup_all()
            _logger.info("Startup cache warmup: %d items cached", count)
        except Exception as exc:
            _logger.error("Startup cache warmup failed: %s", exc)

    threading.Thread(target=_warm, daemon=True, name="cache-warmup").start()

    try:
        from monitoring.llm_monitor import get_llm_monitor
        monitor = get_llm_monitor()
        monitor.start()
        _logger.info("LLM health monitor started")
    except Exception as exc:
        _logger.error("LLM monitor start failed: %s", exc)


@app.on_event("shutdown")
async def _shutdown_monitor():
    try:
        from monitoring.llm_monitor import get_llm_monitor
        get_llm_monitor().stop()
    except Exception:
        pass


@app.get("/")
async def root():
    return {"message": "ETF 量化分析 API v2.0", "docs": "/docs"}


if __name__ == "__main__":
    uvicorn.run(
        "backend.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
