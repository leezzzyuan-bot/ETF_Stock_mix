"""
ETF 分析 API 路由
"""

import json
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from typing import AsyncGenerator

from backend.schemas.analyze import AnalyzeRequest, StreamChunk
from backend.core.crew_runner import CrewRunner

router = APIRouter()


async def analyze_stream(request: AnalyzeRequest) -> AsyncGenerator[str, None]:
    """流式分析 ETF 数据"""
    crew_runner = CrewRunner()
    enhanced = getattr(request, "enhanced", False)

    async for chunk in crew_runner.run_stream(
        etf_code=request.etf_code,
        risk_level=request.risk_level,
        investment_horizon=request.investment_horizon,
        enhanced=enhanced,
    ):
        yield f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n"


@router.post("/api/analyze", response_class=StreamingResponse)
async def analyze_etf(request: AnalyzeRequest):
    """
    分析 ETF 投资价值（SSE 流式响应）
    
    请求参数：
    - etf_code: ETF代码（6位数字）
    - risk_level: 风险等级（保守/稳健/中等/积极/激进）
    - investment_horizon: 投资期限
    
    返回：
    SSE 流式输出，每帧包含：
    - task_id: 任务ID
    - phase: 当前阶段
    - phase_description: 阶段描述
    - content: 内容片段
    - is_final: 是否为最终结果
    - error: 错误信息（如有）
    """
    try:
        return StreamingResponse(
            analyze_stream(request),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "Access-Control-Allow-Origin": "*",
            }
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/api/health")
async def health_check():
    """健康检查接口"""
    return {"status": "ok", "service": "ETF Analyzer API"}


@router.get("/api/monitor/llm")
async def llm_monitor_status():
    """LLM 服务健康状态"""
    try:
        from monitoring.llm_monitor import get_llm_monitor
        return get_llm_monitor().get_status()
    except Exception as exc:
        return {"healthy": False, "error": str(exc)}
