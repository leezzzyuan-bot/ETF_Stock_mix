"""
API 请求/响应数据模型
"""

from pydantic import BaseModel, Field, validator
from typing import Optional, Literal


class AnalyzeRequest(BaseModel):
    """分析请求模型"""
    etf_code: str = Field(..., description="ETF代码（如 513180）")
    risk_level: Literal["保守", "稳健", "中等", "积极", "激进"] = Field(
        default="中等",
        description="用户风险等级"
    )
    investment_horizon: Literal["短期（1个月内）", "中期（1-3个月）", "长期（3个月以上）"] = Field(
        default="中期（1-3个月）",
        description="投资期限"
    )
    enhanced: bool = Field(
        default=False,
        description="是否启用增强模式（含巴菲特基本面检查）"
    )

    @validator('etf_code')
    def validate_etf_code(cls, v):
        """验证 ETF 代码格式"""
        v = v.strip()
        if not v:
            raise ValueError("ETF代码不能为空")
        if len(v) == 6 and v.isdigit():
            return v
        raise ValueError("ETF代码必须是6位数字")


class AnalyzeResponse(BaseModel):
    """分析响应模型（非流式）"""
    task_id: str
    status: Literal["completed", "failed"]
    result: str


class StreamChunk(BaseModel):
    """流式输出分块"""
    task_id: str
    phase: str
    phase_description: str
    content: str
    is_final: bool = False
    error: Optional[str] = None
