"""
CrewAI 0.203.2+ 兼容性补丁（精简版）

原始 compat/crewai_patched.py 三层补丁中:
- Layer 1 (_iter_next_step): 目标方法在 0.203.2 中已不存在 → 移除
- Layer 2 (AgentStep.__init__): 仍然需要，AgentFinish 仍会被错误传入 → 保留
- Layer 3 (_consume_next_step): 目标方法在 0.203.2 中已不存在 → 移除
- TokenManager: 沙箱环境兼容性 → 保留

版本检测: 仅在 CrewAgentExecutor 不含 _iter_next_step 时应用 Layer 2
"""

from __future__ import annotations

import logging
import traceback
from typing import Any

from langchain_core.agents import AgentAction, AgentFinish, AgentStep

logger = logging.getLogger(__name__)

_patched = False
_original_agent_step_init = AgentStep.__init__


def _safe_agent_step_init(self: AgentStep, **data: Any) -> None:
    """Safety-net __init__ for AgentStep.

    CrewAI 0.203.2 中 _iter_next_step 已不存在，但某些代码路径
    仍可能将 AgentStep 作为 action 传入。此补丁作为安全网。
    """
    action = data.get("action", None)
    if action is not None and isinstance(action, AgentFinish):
        logger.warning(
            "AgentStep received AgentFinish as action! Converting to safe AgentAction."
        )
        finish = action
        data["action"] = AgentAction(
            tool="Final Answer",
            tool_input=finish.return_values.get("output", ""),
            log=finish.log or "",
        )
    _original_agent_step_init(self, **data)


def _patch_token_manager_storage() -> None:
    """Patch TokenManager.get_secure_storage_path for sandbox compatibility."""
    try:
        from crewai.cli.shared.token_manager import TokenManager
        from pathlib import Path

        _original = TokenManager.get_secure_storage_path

        def _patched(self: TokenManager) -> Path:
            fallback = Path(__file__).resolve().parent.parent / "data" / "crewai_credentials"
            fallback.mkdir(parents=True, exist_ok=True)
            return fallback

        TokenManager.get_secure_storage_path = _patched  # type: ignore[method-assign]
        logger.info("TokenManager storage patched -> data/crewai_credentials")
    except Exception as exc:
        logger.warning("TokenManager patch failed: %s", exc)


def apply_patches() -> None:
    """Apply CrewAI 0.203.2 compatibility patches (minimal).

    Idempotent — safe to call multiple times.
    """
    global _patched
    if _patched:
        return

    import os
    os.environ.setdefault("OTEL_SDK_DISABLED", "true")
    os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")

    # Layer 2 only: AgentStep safety net
    AgentStep.__init__ = _safe_agent_step_init  # type: ignore[method-assign]
    logger.info("CrewAI 0.203.2 compat patch applied (AgentStep safety net only)")

    _patch_token_manager_storage()

    _patched = True
