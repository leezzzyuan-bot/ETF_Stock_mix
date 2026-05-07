"""
SuperSearchTool - 极简版搜索工具（带超时控制）

极简容错逻辑：
1. 先查缓存
2. 尝试 Serper（稳定、快速，带超时）
3. 如果失败，用 DuckDuckGo 兜底（带超时）

超时控制：每个搜索源最多等待15秒
"""

from __future__ import annotations

import logging
import random
import time
from typing import Type, Optional

from pydantic import BaseModel, Field

from tools.base_tool import ProjectBaseTool
from data.cache_manager import get_cache_manager
from utils.timeouts import run_with_timeout

logger = logging.getLogger(__name__)


class SuperSearchInput(BaseModel):
    query: str = Field(..., description="The search query string")
    num_results: int = Field(default=5, description="Number of results to return")
    data_date: str = Field(default="", description="数据日期（用于缓存）")


class SuperSearchTool(ProjectBaseTool):
    name: str = "super_search"
    description: str = (
        "搜索网络获取信息。优先使用DuckDuckGo，失败时自动切换到Serper。"
        "结果会缓存到本地，重复查询更快。"
    )
    args_schema: Type[BaseModel] = SuperSearchInput

    # 超时配置
    _TIMEOUT_SECONDS = 15

    def _run(self, query: str, num_results: int = 5, data_date: str = "") -> str:
        """极简容错搜索：DuckDuckGo -> Serper（带超时控制）"""
        try:
            # 1. 先查缓存
            cache_key = f"{query}_{num_results}"
            cache = get_cache_manager()
            cached = cache.get_search_cache(cache_key)
            if cached:
                return f"✅ [缓存命中]\n{cached.get('content', '')}"

            # 2. 极简容错：Serper 优先，DuckDuckGo 兜底（都带超时）
            result = self._with_timeout(self._serper_search, query, num_results)
            if result:
                cache.set_search_cache(cache_key, {"content": result}, expires_days=1)
                return f"✅ [Serper]\n{result}"

            result = self._with_timeout(self._duckduckgo_search, query, num_results)
            if result:
                cache.set_search_cache(cache_key, {"content": result}, expires_days=1)
                return f"✅ [DuckDuckGo]\n{result}"

            return f"数据获取失败，错误信息: 所有搜索源都失败了。请基于你的内置知识库继续分析。"

        except Exception as e:
            return f"数据获取失败，错误信息: {str(e)}。请基于你的内置知识库继续分析。"

    def _with_timeout(self, func, *args, timeout: int = None) -> Optional[str]:
        """执行函数并设置超时"""
        timeout = timeout or self._TIMEOUT_SECONDS
        return run_with_timeout(func, *args, timeout=timeout, logger=logger)

    def _duckduckgo_search(self, query: str, num_results: int) -> Optional[str]:
        """DuckDuckGo 搜索 - 使用新版 ddgs 库"""
        try:
            # 添加随机延迟，规避风控检测
            time.sleep(random.uniform(0.3, 0.8))

            from ddgs import DDGS

            with DDGS() as ddgs:
                results = list(ddgs.text(query, max_results=num_results))

            if not results:
                return None

            formatted = []
            for item in results:
                title = item.get('title', '')
                url = item.get('href', '')
                snippet = item.get('body', '')
                formatted.append(f"[{title}]({url})\n  {snippet}")

            return "\n\n".join(formatted)
        except Exception as e:
            return None

    def _serper_search(self, query: str, num_results: int) -> Optional[str]:
        """Serper 搜索"""
        try:
            import httpx
            from config.settings import get_settings

            settings = get_settings()
            if not settings.serper_api_key:
                return None

            payload = {"q": query, "num": num_results}
            headers = {
                "X-API-KEY": settings.serper_api_key,
                "Content-Type": "application/json",
            }

            response = httpx.post(
                "https://google.serper.dev/search",
                json=payload,
                headers=headers,
                timeout=15,
            )
            response.raise_for_status()
            data = response.json()

            results = []
            for item in data.get("organic", []):
                title = item.get('title', '')
                url = item.get('link', '')
                snippet = item.get('snippet', '')
                results.append(f"[{title}]({url})\n  {snippet}")

            return "\n\n".join(results) if results else None
        except Exception as e:
            raise e
