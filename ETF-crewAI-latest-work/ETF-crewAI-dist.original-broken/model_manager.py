"""
Model Manager - 多厂商模型自由切换

支持多种 LLM 厂商的统一切换管理：
- LONGCAT (美团)
- DEEPSEEK
- OPENAI
- ANTHROPIC (Claude)
- AZURE
- KIMI
- ZHIPU

使用方式：
1. 在 .env 中设置 ACTIVE_MODEL = '厂商名'
2. 配置对应厂商的 API Key 和 BaseURL
3. 所有 Agent 将自动使用配置的模型

Usage::

    from model_manager import ModelManager

    # 获取当前激活的模型
    llm = ModelManager.get_active_llm()

    # 切换模型
    ModelManager.set_active_model('DEEPSEEK')
"""

from __future__ import annotations

from typing import Optional
from functools import lru_cache

from crewai.llm import LLM

from config.settings import AppSettings, get_settings


class ModelConfig:
    """模型配置类"""

    def __init__(
        self,
        name: str,
        api_key: str,
        base_url: str,
        model_name: str,
        description: str = "",
    ):
        self.name = name
        self.api_key = api_key
        self.base_url = base_url
        self.model_name = model_name
        self.description = description

    def to_dict(self):
        return {
            "name": self.name,
            "api_key": self.api_key[:8] + "..." if self.api_key else "",
            "base_url": self.base_url,
            "model_name": self.model_name,
            "description": self.description,
        }


class ModelManager:
    """多厂商模型管理器"""

    # 支持的模型列表
    SUPPORTED_MODELS = {
        "LONGCAT": ModelConfig(
            name="LONGCAT",
            api_key="",
            base_url="https://api.longcat.chat/openai",
            model_name="LongCat-Flash-Thinking",
            description="美团 LongCat (免费测试首选)",
        ),
        "DEEPSEEK": ModelConfig(
            name="DEEPSEEK",
            api_key="",
            base_url="https://api.deepseek.com/v1",
            model_name="deepseek-v4-pro",
            description="DeepSeek V4 Pro (高性能模型)",
        ),
        "OPENAI": ModelConfig(
            name="OPENAI",
            api_key="",
            base_url="https://api.openai.com/v1",
            model_name="gpt-4o",
            description="OpenAI GPT-4o",
        ),
        "ANTHROPIC": ModelConfig(
            name="ANTHROPIC",
            api_key="",
            base_url="https://api.anthropic.com/v1",
            model_name="claude-3-5-sonnet-20241022",
            description="Anthropic Claude 3.5",
        ),
        "AZURE": ModelConfig(
            name="AZURE",
            api_key="",
            base_url="",
            model_name="",
            description="Azure OpenAI",
        ),
        "KIMI": ModelConfig(
            name="KIMI",
            api_key="",
            base_url="https://api.moonshot.cn/v1",
            model_name="moonshot-v1-8k",
            description="Moonshot Kimi",
        ),
        "ZHIPU": ModelConfig(
            name="ZHIPU",
            api_key="",
            base_url="https://open.bigmodel.cn/api/paas/v4",
            model_name="glm-4",
            description="智谱 GLM-4",
        ),
    }

    # 默认模型
    DEFAULT_MODEL = "LONGCAT"

    # LLM 客户端配置
    REQUEST_TIMEOUT = 120  # 请求超时时间（秒），Flash-Thinking 模型需要更长时间
    MAX_RETRIES = 2        # 最大重试次数

    @classmethod
    def get_active_model_name(cls) -> str:
        """获取当前激活的模型名称"""
        settings = get_settings()
        return getattr(settings, "active_model", cls.DEFAULT_MODEL).upper()

    @classmethod
    def get_model_config(cls, model_name: Optional[str] = None) -> ModelConfig:
        """获取指定模型的配置"""
        if model_name is None:
            model_name = cls.get_active_model_name()

        model_name = model_name.upper()

        if model_name not in cls.SUPPORTED_MODELS:
            available = ", ".join(cls.SUPPORTED_MODELS.keys())
            raise ValueError(
                f"不支持的模型: {model_name}\n可用模型: {available}"
            )

        return cls.SUPPORTED_MODELS[model_name]

    @classmethod
    def _load_api_credentials(cls, model_name: str) -> tuple[str, str, str]:
        """从设置中加载 API 凭证

        Returns:
            tuple: (api_key, base_url, model_name)
        """
        settings = get_settings()
        model_name = model_name.upper()

        if model_name == "LONGCAT":
            api_key = getattr(settings, "longcat_api_key", "") or settings.openai_api_key
            base_url = getattr(settings, "longcat_base_url", "") or "https://api.longcat.chat/openai"
            model = getattr(settings, "longcat_model_name", "") or "longcat-pro-32k"
            return api_key, base_url, model

        elif model_name == "DEEPSEEK":
            api_key = getattr(settings, "deepseek_api_key", "") or settings.openai_api_key
            base_url = getattr(settings, "deepseek_base_url", "") or "https://api.deepseek.com/v1"
            model = getattr(settings, "deepseek_model_name", "") or "deepseek-v4-pro"
            return api_key, base_url, model

        elif model_name == "OPENAI":
            api_key = settings.openai_api_key
            base_url = "https://api.openai.com/v1"
            model = settings.openai_model_name or "gpt-4o"
            return api_key, base_url, model

        elif model_name == "ANTHROPIC":
            api_key = getattr(settings, "anthropic_api_key", "") or ""
            base_url = "https://api.anthropic.com/v1"
            model = getattr(settings, "anthropic_model_name", "") or "claude-3-5-sonnet-20241022"
            return api_key, base_url, model

        elif model_name == "AZURE":
            api_key = getattr(settings, "azure_api_key", "") or ""
            base_url = getattr(settings, "azure_base_url", "") or ""
            model = getattr(settings, "azure_model_name", "") or ""
            return api_key, base_url, model

        elif model_name == "KIMI":
            api_key = getattr(settings, "kimi_api_key", "") or ""
            base_url = "https://api.moonshot.cn/v1"
            model = getattr(settings, "kimi_model_name", "") or "moonshot-v1-8k"
            return api_key, base_url, model

        elif model_name == "ZHIPU":
            api_key = getattr(settings, "zhipu_api_key", "") or ""
            base_url = "https://open.bigmodel.cn/api/paas/v4"
            model = getattr(settings, "zhipu_model_name", "") or "glm-4"
            return api_key, base_url, model

        else:
            raise ValueError(f"不支持的模型: {model_name}")

    @staticmethod
    def _to_litellm_model(provider: str, model: str) -> str:
        """将内部模型名转换为 LiteLLM 兼容格式。

        LiteLLM 需要 provider/model_name 格式来识别非标准厂商。
        """
        if provider in ("LONGCAT", "DEEPSEEK", "KIMI", "ZHIPU"):
            return f"openai/{model}"
        return model

    @classmethod
    @lru_cache(maxsize=1)
    def get_active_llm(cls, temperature: float = 0.3) -> LLM:
        """获取当前激活模型的 LLM 实例

        Parameters:
            temperature: 模型温度参数，默认 0.3

        Returns:
            LLM: 配置好的 CrewAI LLM 实例
        """
        model_name = cls.get_active_model_name()
        api_key, base_url, model = cls._load_api_credentials(model_name)

        if not api_key:
            raise ValueError(
                f"模型 {model_name} 的 API Key 未配置！\n"
                f"请在 .env 中设置 {model_name}_API_KEY"
            )

        litellm_model = cls._to_litellm_model(model_name, model)

        return LLM(
            model=litellm_model,
            api_key=api_key,
            base_url=base_url,
            temperature=temperature,
            timeout=cls.REQUEST_TIMEOUT,
        )

    @classmethod
    def get_llm_by_name(cls, model_name: str, temperature: float = 0.3) -> LLM:
        """获取指定模型的 LLM 实例

        Parameters:
            model_name: 模型名称（如 'LONGCAT', 'DEEPSEEK'）
            temperature: 模型温度参数

        Returns:
            LLM: 配置好的 CrewAI LLM 实例
        """
        model_name = model_name.upper()
        api_key, base_url, model = cls._load_api_credentials(model_name)

        if not api_key:
            raise ValueError(
                f"模型 {model_name} 的 API Key 未配置！\n"
                f"请在 .env 中设置 {model_name}_API_KEY"
            )

        litellm_model = cls._to_litellm_model(model_name, model)

        return LLM(
            model=litellm_model,
            api_key=api_key,
            base_url=base_url,
            temperature=temperature,
            timeout=cls.REQUEST_TIMEOUT,
        )

    @classmethod
    def set_active_model(cls, model_name: str) -> None:
        """设置当前激活的模型（仅影响当前进程）"""
        model_name = model_name.upper()
        if model_name not in cls.SUPPORTED_MODELS:
            available = ", ".join(cls.SUPPORTED_MODELS.keys())
            raise ValueError(
                f"不支持的模型: {model_name}\n可用模型: {available}"
            )
        import os
        os.environ["ACTIVE_MODEL"] = model_name
        cls.get_active_llm.cache_clear()

    @classmethod
    def list_available_models(cls) -> list[dict]:
        """列出所有支持的模型及其配置状态"""
        settings = get_settings()
        result = []

        for name, config in cls.SUPPORTED_MODELS.items():
            api_key, _, _ = cls._load_api_credentials(name)
            is_configured = bool(api_key)

            result.append({
                "name": name,
                "description": config.description,
                "model_name": config.model_name,
                "base_url": config.base_url,
                "is_default": name == cls.DEFAULT_MODEL,
                "is_active": name == cls.get_active_model_name(),
                "is_configured": is_configured,
            })

        return result

    @classmethod
    def print_model_status(cls) -> None:
        """打印当前模型状态"""
        print("=" * 60)
        print("🤖 模型管理器状态")
        print("=" * 60)

        active_model = cls.get_active_model_name()
        print(f"\n📌 当前激活模型: {active_model}")
        print(f"📌 默认模型: {cls.DEFAULT_MODEL}")
        print(f"📌 请求超时: {cls.REQUEST_TIMEOUT}秒")
        print(f"📌 最大重试: {cls.MAX_RETRIES}次")
        print()

        print("支持的模型列表:")
        for info in cls.list_available_models():
            status = "✅" if info["is_configured"] else "❌"
            active = "◀" if info["is_active"] else " "
            default = "⭐" if info["is_default"] else " "

            print(
                f"  {status} [{active}{default}] {info['name']}: "
                f"{info['description']}"
            )
            if info["is_active"]:
                print(f"      模型: {info['model_name']}")

        print()
        print("使用示例:")
        print("  # 切换到 DeepSeek")
        print("  ModelManager.set_active_model('DEEPSEEK')")
        print()
        print("  # 获取 DeepSeek 的 LLM 实例")
        print("  llm = ModelManager.get_llm_by_name('DEEPSEEK')")
        print("=" * 60)
