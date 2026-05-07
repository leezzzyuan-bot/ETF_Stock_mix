"""
Application settings loaded from environment variables.

All configuration is centralised here so that agents, tasks, crews,
and tools can import a single source of truth.
"""

from __future__ import annotations

from pathlib import Path
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


# ── Project paths ──────────────────────────────────────────────
PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = PROJECT_ROOT / "config"
AGENTS_DIR = PROJECT_ROOT / "agents"
TASKS_DIR = PROJECT_ROOT / "tasks"
TOOLS_DIR = PROJECT_ROOT / "tools"
CREWS_DIR = PROJECT_ROOT / "crews"
PIPELINES_DIR = PROJECT_ROOT / "pipelines"
MEMORY_DIR = PROJECT_ROOT / "memory"
OUTPUT_DIR = PROJECT_ROOT / "output"
LOG_DIR = PROJECT_ROOT / "logs"


# ── Settings model ─────────────────────────────────────────────
class AppSettings(BaseSettings):
    """Application-wide settings.  Values are read from .env / env vars."""

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # -- Active Model Selector --
    active_model: str = Field(
        default="LONGCAT",
        description="当前激活的模型: LONGCAT, DEEPSEEK, OPENAI, ANTHROPIC, AZURE, KIMI, ZHIPU"
    )

    # -- LLM (OpenAI compatible) --
    openai_api_key: str = Field(default="", description="OpenAI API key")
    openai_model_name: str = Field(default="gpt-4o", description="Default LLM model")

    # -- LONGCAT (美团) --
    longcat_api_key: str = Field(default="", description="美团 LongCat API Key")
    longcat_base_url: str = Field(
        default="https://api.longcat.chat/openai",
        description="美团 LongCat Base URL"
    )
    longcat_model_name: str = Field(
        default="longcat-pro-32k",
        description="美团 LongCat 模型名"
    )

    # -- DEEPSEEK --
    deepseek_api_key: str = Field(default="", description="DeepSeek API Key")
    deepseek_base_url: str = Field(
        default="https://api.deepseek.com/v1",
        description="DeepSeek Base URL"
    )
    deepseek_model_name: str = Field(
        default="deepseek-ai/deepseek-v4-pro",
        description="DeepSeek 模型名 (支持: deepseek-chat, deepseek-ai/deepseek-v4-pro)"
    )

    # -- ANTHROPIC --
    anthropic_api_key: str = Field(default="", description="Anthropic API Key")
    anthropic_model_name: str = Field(
        default="claude-3-5-sonnet-20241022",
        description="Anthropic 模型名"
    )

    # -- AZURE --
    azure_api_key: str = Field(default="", description="Azure API Key")
    azure_base_url: str = Field(default="", description="Azure Base URL")
    azure_model_name: str = Field(default="", description="Azure 模型名")

    # -- KIMI --
    kimi_api_key: str = Field(default="", description="Moonshot Kimi API Key")
    kimi_model_name: str = Field(
        default="moonshot-v1-8k",
        description="Kimi 模型名"
    )

    # -- ZHIPU --
    zhipu_api_key: str = Field(default="", description="智谱 GLM API Key")
    zhipu_model_name: str = Field(
        default="glm-4",
        description="智谱模型名"
    )

    # -- Tools --
    serper_api_key: str = Field(default="", description="Serper.dev API key for web search")

    # -- Runtime --
    log_level: str = Field(default="INFO", description="Logging level")
    verbose: bool = Field(default=False, description="CrewAI verbose mode")
    
    # -- Agent Configuration --
    agent_max_iter: int = Field(
        default=5,
        description="Agent最大迭代次数，用于控制ReAct思考循环，确保量化分析阶段能够完整执行"
    )


@lru_cache(maxsize=1)
def get_settings() -> AppSettings:
    """Return a cached singleton of application settings."""
    return AppSettings()
