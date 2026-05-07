"""
Tests for the LLM health monitor (monitoring.llm_monitor).
"""

from __future__ import annotations

import time
from unittest.mock import patch, MagicMock

import pytest

from monitoring.llm_monitor import LLMMonitor, HealthCheckResult, MonitorStatus


class TestHealthCheckResult:
    def test_defaults(self):
        r = HealthCheckResult()
        assert r.healthy is True
        assert r.latency_ms == 0.0
        assert r.error == ""


class TestMonitorStatus:
    def test_defaults(self):
        s = MonitorStatus()
        assert s.healthy is True
        assert s.consecutive_failures == 0


class TestLLMMonitor:
    def test_get_status_returns_dict(self):
        monitor = LLMMonitor()
        status = monitor.get_status()
        assert isinstance(status, dict)
        assert "healthy" in status
        assert "latency_ms" in status
        assert "consecutive_failures" in status

    def test_update_status_healthy(self):
        monitor = LLMMonitor()
        result = HealthCheckResult(healthy=True, latency_ms=100.0, timestamp=time.time())
        monitor._update_status(result)
        assert monitor._status.healthy is True
        assert monitor._status.consecutive_failures == 0
        assert monitor._status.total_checks == 1

    def test_update_status_failure_increments(self):
        monitor = LLMMonitor()
        result = HealthCheckResult(healthy=False, error="timeout", timestamp=time.time())
        monitor._update_status(result)
        assert monitor._status.consecutive_failures == 1
        assert monitor._status.total_failures == 1

    def test_consecutive_failures_triggers_unhealthy(self):
        monitor = LLMMonitor()
        monitor._FAILURE_THRESHOLD = 2  # type: ignore[assignment]
        for _ in range(2):
            result = HealthCheckResult(healthy=False, error="err", timestamp=time.time())
            monitor._update_status(result)
        assert monitor._status.healthy is False

    def test_healthy_result_resets_failures(self):
        monitor = LLMMonitor()
        monitor._status.consecutive_failures = 3
        result = HealthCheckResult(healthy=True, latency_ms=50.0, timestamp=time.time())
        monitor._update_status(result)
        assert monitor._status.consecutive_failures == 0
        assert monitor._status.healthy is True

    def test_start_and_stop(self):
        monitor = LLMMonitor()
        monitor._CHECK_INTERVAL = 1  # type: ignore[assignment]
        with patch.object(monitor, "_perform_check", return_value=HealthCheckResult(healthy=True)):
            monitor.start()
            time.sleep(0.3)
            monitor.stop()
        assert monitor._thread is not None
        assert not monitor._thread.is_alive()

    def test_check_now(self):
        monitor = LLMMonitor()
        with patch.object(monitor, "_perform_check") as mock_check:
            mock_check.return_value = HealthCheckResult(healthy=True, latency_ms=200.0)
            result = monitor.check_now()
            assert result.healthy is True
            assert result.latency_ms == 200.0
