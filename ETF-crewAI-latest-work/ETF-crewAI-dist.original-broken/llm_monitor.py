"""
LLM Service Health Monitor

Periodically checks whether the active LLM endpoint is reachable and
responsive.  When the service degrades, the monitor logs warnings and
can optionally trigger a model failover.

Usage::

    from monitoring.llm_monitor import LLMMonitor

    monitor = LLMMonitor()
    monitor.start()          # starts background health checks

    # Query current status at any time
    status = monitor.get_status()
    # {"healthy": True, "latency_ms": 342, "consecutive_failures": 0, ...}
"""

from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass, field
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class HealthCheckResult:
    healthy: bool = True
    latency_ms: float = 0.0
    error: str = ""
    timestamp: float = 0.0


@dataclass
class MonitorStatus:
    healthy: bool = True
    latency_ms: float = 0.0
    consecutive_failures: int = 0
    total_checks: int = 0
    total_failures: int = 0
    last_check: float = 0.0
    last_error: str = ""
    model_name: str = ""
    base_url: str = ""


class LLMMonitor:
    """Background health monitor for the active LLM service."""

    _CHECK_INTERVAL: int = 120
    _FAILURE_THRESHOLD: int = 3
    _REQUEST_TIMEOUT: int = 10

    def __init__(self):
        self._status = MonitorStatus()
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._run_loop, daemon=True, name="llm-monitor"
        )
        self._thread.start()
        logger.info("LLM Monitor started (interval=%ds)", self._CHECK_INTERVAL)

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=5)
        logger.info("LLM Monitor stopped")

    def get_status(self) -> dict:
        s = self._status
        return {
            "healthy": s.healthy,
            "latency_ms": round(s.latency_ms, 1),
            "consecutive_failures": s.consecutive_failures,
            "total_checks": s.total_checks,
            "total_failures": s.total_failures,
            "last_check": s.last_check,
            "last_error": s.last_error,
            "model_name": s.model_name,
            "base_url": s.base_url,
        }

    def check_now(self) -> HealthCheckResult:
        return self._perform_check()

    def _run_loop(self) -> None:
        while not self._stop_event.is_set():
            result = self._perform_check()
            self._update_status(result)
            self._stop_event.wait(timeout=self._CHECK_INTERVAL)

    def _perform_check(self) -> HealthCheckResult:
        try:
            from model_manager import ModelManager

            model_name = ModelManager.get_active_model_name()
            api_key, base_url, model = ModelManager._load_api_credentials(model_name)

            self._status.model_name = model_name
            self._status.base_url = base_url

            if not api_key:
                return HealthCheckResult(
                    healthy=False,
                    error=f"API key not configured for {model_name}",
                    timestamp=time.time(),
                )

            import httpx

            t0 = time.monotonic()
            resp = httpx.post(
                f"{base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": model,
                    "messages": [{"role": "user", "content": "ping"}],
                    "max_tokens": 1,
                },
                timeout=self._REQUEST_TIMEOUT,
            )
            latency = (time.monotonic() - t0) * 1000

            if resp.status_code == 200:
                return HealthCheckResult(
                    healthy=True, latency_ms=latency, timestamp=time.time()
                )
            else:
                return HealthCheckResult(
                    healthy=False,
                    error=f"HTTP {resp.status_code}",
                    latency_ms=latency,
                    timestamp=time.time(),
                )

        except httpx.TimeoutException:
            return HealthCheckResult(
                healthy=False,
                error="Request timed out",
                timestamp=time.time(),
            )
        except Exception as exc:
            return HealthCheckResult(
                healthy=False,
                error=str(exc)[:200],
                timestamp=time.time(),
            )

    def _update_status(self, result: HealthCheckResult) -> None:
        self._status.last_check = result.timestamp
        self._status.total_checks += 1
        self._status.latency_ms = result.latency_ms

        if result.healthy:
            self._status.healthy = True
            self._status.consecutive_failures = 0
            self._status.last_error = ""
            logger.info(
                "LLM Monitor: %s healthy (%.0fms)",
                self._status.model_name,
                result.latency_ms,
            )
        else:
            self._status.consecutive_failures += 1
            self._status.total_failures += 1
            self._status.last_error = result.error
            logger.warning(
                "LLM Monitor: %s unhealthy - %s (failures: %d)",
                self._status.model_name,
                result.error,
                self._status.consecutive_failures,
            )

            if self._status.consecutive_failures >= self._FAILURE_THRESHOLD:
                self._status.healthy = False
                logger.error(
                    "LLM Monitor: %s marked UNHEALTHY after %d consecutive failures",
                    self._status.model_name,
                    self._status.consecutive_failures,
                )


_monitor_instance: Optional[LLMMonitor] = None


def get_llm_monitor() -> LLMMonitor:
    global _monitor_instance
    if _monitor_instance is None:
        _monitor_instance = LLMMonitor()
    return _monitor_instance
