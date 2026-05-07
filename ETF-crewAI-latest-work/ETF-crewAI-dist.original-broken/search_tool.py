"""
Hybrid Search Tool with Failover Mechanism（带超时控制）

优先使用 Serper 搜索（稳定、快速），Serper 不可用时切换到
DuckDuckGo（免费，无需 API Key）。

故障转移策略：
1. 第一次尝试: Serper（需要 SERPER_API_KEY，稳定可靠）
2. 如果失败: DuckDuckGo (免费，无需API Key)
3. 如果 DuckDuckGo 也失败: 再次尝试 Serper
4. 如果全部失败: 返回明确的错误信息

超时控制：每个搜索源最多等待15秒
"""

from __future__ import annotations

import concurrent.futures
import random
import time
from typing import Type, Optional

from pydantic import BaseModel, Field

from tools.base_tool import ProjectBaseTool


class HybridSearchInput(BaseModel):
    """Schema for the hybrid search tool input."""

    query: str = Field(..., description="The search query string")
    num_results: int = Field(default=5, description="Number of results to return")


class HybridSearchTool(ProjectBaseTool):
    """Hybrid search tool with failover mechanism.
    
    优先使用 DuckDuckGo 搜索，失败时自动切换到 Serper，
    如果 Serper 也失败，再次尝试 DuckDuckGo。
    """

    name: str = "hybrid_search"
    description: str = (
        "Search the web for current information using multiple search engines. "
        "Provides failover mechanism for reliable search results. "
        "Provide a clear search query and optionally specify the number of results."
    )
    args_schema: Type[BaseModel] = HybridSearchInput
    
    # 重试延迟（秒）
    _retry_delay: int = 0
    # 超时配置（秒）
    _TIMEOUT_SECONDS: int = 15

    def _run(self, query: str, num_results: int = 5) -> str:
        """Execute the search with failover mechanism and timeout control."""
        try:
            errors = []

            result = self._with_timeout(self._try_serper, query, num_results)
            if result is not None:
                return result
            errors.append("Serper")

            result = self._with_timeout(self._try_duckduckgo, query, num_results)
            if result is not None:
                return result
            errors.append("DuckDuckGo")

            time.sleep(self._retry_delay)
            result = self._with_timeout(self._try_serper, query, num_results)
            if result is not None:
                return result
            errors.append("Serper(重试)")

            return f"数据获取失败，错误信息: 所有搜索源({', '.join(errors)})均无法获取数据。请基于你的内置知识库继续分析。"

        except Exception as e:
            return f"数据获取失败，错误信息: {str(e)}。请基于你的内置知识库继续分析。"

    def _with_timeout(self, func, *args, timeout: int = None) -> Optional[str]:
        """执行函数并设置超时"""
        timeout = timeout or self._TIMEOUT_SECONDS
        try:
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
                future = executor.submit(func, *args)
                try:
                    return future.result(timeout=timeout)
                except concurrent.futures.TimeoutError:
                    future.cancel()
                    return None
        except Exception:
            return None

    def _try_duckduckgo(self, query: str, num_results: int) -> Optional[str]:
        """尝试使用 DuckDuckGo 搜索 - 使用新版 ddgs 库"""
        try:
            from datetime import datetime, timedelta
            
            # 添加随机延迟，规避风控检测
            time.sleep(random.uniform(0.3, 0.8))

            from ddgs import DDGS

            with DDGS() as ddgs:
                results = list(ddgs.text(query, max_results=num_results * 2))  # 获取双倍结果用于过滤

            if not results:
                return None

            # 过滤过期数据（只保留最近一年的内容）
            filtered_results = []
            one_year_ago = datetime.now() - timedelta(days=365)
            
            for item in results:
                title = item.get('title', 'No title')
                url = item.get('href', '')
                snippet = item.get('body', 'No snippet')
                
                # 检查标题和摘要中的日期
                if self._is_recent_content(title, snippet, one_year_ago):
                    filtered_results.append(f"[{title}]({url})\n  {snippet}")
                
                # 达到目标数量就停止
                if len(filtered_results) >= num_results:
                    break

            if not filtered_results:
                # 如果过滤后没有结果，返回所有原始结果
                for item in results[:num_results]:
                    title = item.get('title', 'No title')
                    url = item.get('href', '')
                    snippet = item.get('body', 'No snippet')
                    filtered_results.append(f"[{title}]({url})\n  {snippet}")

            return "\n\n".join(filtered_results)

        except Exception as e:
            return None
    
    def _is_recent_content(self, title: str, snippet: str, cutoff_date) -> bool:
        """检查内容是否为近期内容"""
        import re
        
        # 匹配常见的日期格式
        date_patterns = [
            r'(\d{4})[-/年](\d{1,2})[-/月](\d{1,2})',  # YYYY-MM-DD, YYYY/MM/DD, YYYY年MM月DD日
            r'(\d{4})[-/年](\d{1,2})[-/月]',           # YYYY-MM, YYYY/MM, YYYY年MM月
            r'(\d{4})年',                                # YYYY年
        ]
        
        content = f"{title} {snippet}"
        
        for pattern in date_patterns:
            matches = re.findall(pattern, content)
            for match in matches:
                try:
                    if len(match) == 3:
                        year, month, day = int(match[0]), int(match[1]), int(match[2])
                        content_date = datetime(year, month, day)
                    elif len(match) == 2:
                        year, month = int(match[0]), int(match[1])
                        content_date = datetime(year, month, 1)
                    else:
                        year = int(match[0])
                        content_date = datetime(year, 1, 1)
                    
                    if content_date >= cutoff_date:
                        return True
                except:
                    continue
        
        # 如果没有找到明确日期，默认认为是近期的
        return True

    def _try_serper(self, query: str, num_results: int) -> Optional[str]:
        """尝试使用 Serper 搜索"""
        try:
            import httpx
            from config import get_settings
            
            settings = get_settings()
            if not settings.serper_api_key:
                return None  # Serper 未配置
            
            payload = {
                "q": query,
                "num": num_results,
            }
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
                title = item.get('title', 'No title')
                url = item.get('link', '')
                snippet = item.get('snippet', 'No snippet')
                results.append(f"[{title}]({url})\n  {snippet}")
            
            if not results:
                return None
            
            # 包含知识图谱（如果有）
            kg = data.get("knowledgeGraph")
            if kg:
                results.insert(0, f"📊 Knowledge Graph: {kg.get('description', '')}")
            
            return "\n\n".join(results)
            
        except Exception as e:
            return None


# 为了向后兼容，保留 WebSearchTool 别名
class WebSearchTool(HybridSearchTool):
    """Web search tool (alias for HybridSearchTool)"""
    pass
