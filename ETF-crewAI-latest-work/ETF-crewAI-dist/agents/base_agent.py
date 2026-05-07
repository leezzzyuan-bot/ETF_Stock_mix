"""
Base agent factory.

Provides a standardised way to create CrewAI ``Agent`` instances with
project-wide defaults (LLM model, verbose flag, memory, etc.).

使用 ModelManager 实现多厂商模型自由切换：
- 支持 LONGCAT, DEEPSEEK, OPENAI, ANTHROPIC, AZURE, KIMI, ZHIPU
- 通过 .env 中的 ACTIVE_MODEL 变量切换
- 所有 Agent 初始化时自动使用当前激活的模型

容错处理机制：
- 自动处理模型输出格式不规范的情况
- 提供降级方案防止系统崩溃

Usage::

    from agents.base_agent import BaseAgentFactory

    agent = BaseAgentFactory.create(
        role="Data Analyst",
        goal="Analyse datasets and produce summary reports",
        backstory="You are a senior data analyst with 10 years of experience...",
        tools=[some_tool],
    )
"""

from __future__ import annotations

import re
from typing import Any, Sequence

from crewai import Agent

from config.settings import get_settings
from model_manager import ModelManager


class ToolCallParser:
    """工具调用解析器 - 处理模型输出格式不规范的情况

    增强版：支持多种格式（中英文、ReAct、Function Calling），
    并提供降级处理防止解析失败导致 AgentAction 创建异常。
    """

    KNOWN_TOOLS = frozenset([
        "hybrid_search", "super_search", "macro_data", "etf_data",
        "file_read", "technical_analysis",
    ])

    ACTION_PATTERN = re.compile(
        r"Action\s*\d*\s*[：:]\s*([^\n]+)",
        re.IGNORECASE,
    )
    ACTION_INPUT_PATTERN = re.compile(
        r"Action\s+\d*\s*Input\s*\d*\s*[：:]\s*(.+?)(?=\nAction|\Z)",
        re.IGNORECASE | re.DOTALL,
    )
    THOUGHT_PATTERN = re.compile(
        r"(?:Thought|思考)\s*[：:]\s*(.+?)(?=\nAction|\Z)",
        re.IGNORECASE | re.DOTALL,
    )
    FUNCTION_CALL_PATTERN = re.compile(
        r"(?:function_call|tool_call)\s*[：:]\s*\{(.+?)\}",
        re.IGNORECASE | re.DOTALL,
    )

    @classmethod
    def parse_tool_call(cls, text: str) -> dict | None:
        """解析模型输出中的工具调用

        Returns:
            dict: {"thought": str, "tool": str, "input": str} 或 None
        """
        try:
            action_match = cls.ACTION_PATTERN.search(text)
            if action_match:
                tool_name = action_match.group(1).strip().strip("'\"")

                input_match = cls.ACTION_INPUT_PATTERN.search(text)
                tool_input = input_match.group(1).strip().strip("'\"") if input_match else ""

                thought_match = cls.THOUGHT_PATTERN.search(text)
                thought = thought_match.group(1).strip() if thought_match else ""

                if tool_name:
                    return {
                        "thought": thought,
                        "tool": tool_name,
                        "input": tool_input,
                    }

            result = cls._try_fuzzy_match(text)
            if result:
                return result

            return None

        except Exception:
            return None

    @classmethod
    def _try_fuzzy_match(cls, text: str) -> dict | None:
        """模糊匹配：当标准解析失败时，尝试从文本中提取工具调用"""
        text_lower = text.lower()
        for tool_name in cls.KNOWN_TOOLS:
            if tool_name in text_lower:
                idx = text_lower.find(tool_name)
                after = text[idx + len(tool_name):].strip()

                match = re.search(r"[\(\[\"'](.+?)[\)\]\"']", after)
                tool_input = match.group(1) if match else after[:80].split("\n")[0].strip()

                return {
                    "thought": "模糊匹配提取工具调用",
                    "tool": tool_name,
                    "input": tool_input,
                }
        return None

    @classmethod
    def validate_tool_call(cls, tool_call: dict, available_tools: list) -> bool:
        """验证工具调用是否有效"""
        if not tool_call or "tool" not in tool_call or "input" not in tool_call:
            return False

        tool_names = [t.name for t in available_tools]
        return tool_call["tool"] in tool_names

    @classmethod
    def fix_tool_call(cls, text: str, available_tools: list) -> str:
        """尝试修复不规范的工具调用格式"""
        parsed = cls.parse_tool_call(text)

        if parsed:
            return (
                f"Thought: {parsed.get('thought', '分析任务')}\n"
                f"Action: {parsed['tool']}\n"
                f"Action Input: {parsed['input']}"
            )

        tool_names = [t.name for t in available_tools]
        for tool_name in tool_names:
            if tool_name.lower() in text.lower():
                params_start = text.lower().find(tool_name.lower()) + len(tool_name)
                params_text = text[params_start:].strip()

                match = re.search(r"[\(\[](.+?)[\)\]]", params_text)
                tool_input = match.group(1) if match else params_text[:50]

                return f"Thought: 分析任务\nAction: {tool_name}\nAction Input: {tool_input}"

        return text


class BaseAgentFactory:
    """Factory that applies project defaults to every agent."""

    _settings = get_settings()

    @classmethod
    def _default_llm(cls) -> Any:
        """Return the project-wide default LLM instance.

        使用 ModelManager 获取当前激活的模型实例。
        模型配置由 .env 中的 ACTIVE_MODEL 变量控制。
        """
        return ModelManager.get_active_llm(temperature=0.3)

    @classmethod
    def create(
        cls,
        role: str,
        goal: str,
        backstory: str,
        tools: Sequence[Any] | None = None,
        llm: Any | str | None = None,
        verbose: bool | None = None,
        allow_delegation: bool = False,
        max_iter: int | None = None,  # 从配置读取默认值，支持覆盖
        max_rpm: int | None = None,
        step_callback: Any | None = None,  # Step Callback 函数，用于实现思维链透明化
        **kwargs,
    ) -> Agent:
        """Create an ``Agent`` with project defaults applied.

        Parameters
        ----------
        role:
            The agent's role (e.g. "Senior Researcher").
        goal:
            What the agent aims to achieve.
        backstory:
            Rich context that shapes the agent's behaviour.
        tools:
            Iterable of tool instances the agent may use.
        llm:
            Override the default LLM (instance, model string, or None for default).
            支持直接传入模型名称字符串（如 'DEEPSEEK'）自动切换。
        verbose:
            Override project default verbose setting.
        allow_delegation:
            Whether this agent can delegate tasks to other agents.
        max_iter:
            Maximum iterations the agent will perform.
            默认值从配置文件读取，确保量化分析阶段能够完整执行。
        max_rpm:
            Maximum requests per minute (rate limiting).
        step_callback:
            Callback function invoked at each step of agent execution.
            Used for thinking chain visualization.
        **kwargs:
            Additional keyword arguments forwarded to ``Agent()``.
        """
        # 处理 LLM 参数
        resolved_llm = llm
        if llm is None:
            resolved_llm = cls._default_llm()
        elif isinstance(llm, str):
            # 支持直接传入模型名称字符串
            resolved_llm = ModelManager.get_llm_by_name(llm)

        resolved_verbose = verbose if verbose is not None else cls._settings.verbose
        
        # 处理 max_iter 参数：优先使用传入值，否则从配置读取，默认值为5
        resolved_max_iter = max_iter if max_iter is not None else getattr(cls._settings, 'agent_max_iter', 5)

        tool_list = list(tools) if tools else []

        # 添加容错处理相关的配置
        agent_kwargs = {
            "role": role,
            "goal": goal,
            "backstory": backstory,
            "tools": tool_list,
            "llm": resolved_llm,
            "verbose": resolved_verbose,
            "allow_delegation": allow_delegation,
            "max_iter": resolved_max_iter,
            "max_rpm": max_rpm,
        }

        # 添加 step_callback 参数（如果提供）
        if step_callback is not None:
            agent_kwargs["step_callback"] = step_callback

        # 添加额外的参数
        agent_kwargs.update(kwargs)

        try:
            agent = Agent(**agent_kwargs)
            return agent

        except Exception as e:
            import logging
            _logger = logging.getLogger(__name__)
            _logger.error("创建 Agent 失败: %s", e, exc_info=True)

            fallback_kwargs = {
                "role": role,
                "goal": goal,
                "backstory": backstory,
                "tools": tool_list,
                "llm": resolved_llm,
                "verbose": resolved_verbose,
                "allow_delegation": allow_delegation,
                "max_iter": resolved_max_iter,
            }
            if step_callback is not None:
                fallback_kwargs["step_callback"] = step_callback

            try:
                return Agent(**fallback_kwargs)
            except Exception as fallback_err:
                _logger.error("降级创建 Agent 也失败: %s", fallback_err, exc_info=True)
                raise RuntimeError(f"Agent 创建失败: {e}") from e
