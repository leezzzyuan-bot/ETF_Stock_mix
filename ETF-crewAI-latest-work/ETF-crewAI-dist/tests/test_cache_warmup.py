"""
Tests for the cache warmup module (data.cache_warmup).
"""

from __future__ import annotations

import threading
from unittest.mock import MagicMock, patch

import pytest

from data.cache_warmup import (
    warmup_macro_cache,
    warmup_all,
    reset_warmup_state,
    _POPULAR_INDICATORS,
)


class TestWarmupMacroCache:
    @patch("data.cache_warmup._fetch_and_cache_indicator")
    def test_warmup_succeeds(self, mock_fetch):
        mock_fetch.return_value = True
        count = warmup_macro_cache(["cpi", "ppi"])
        assert count == 2
        assert mock_fetch.call_count == 2

    @patch("data.cache_warmup._fetch_and_cache_indicator")
    def test_warmup_partial_failure(self, mock_fetch):
        mock_fetch.side_effect = [True, False]
        count = warmup_macro_cache(["cpi", "ppi"])
        assert count == 1

    @patch("data.cache_warmup._fetch_and_cache_indicator")
    def test_warmup_default_indicators(self, mock_fetch):
        mock_fetch.return_value = True
        count = warmup_macro_cache()
        assert mock_fetch.call_count == len(_POPULAR_INDICATORS)
        assert count == len(_POPULAR_INDICATORS)


class TestWarmupAll:
    def setup_method(self):
        reset_warmup_state()

    @patch("data.cache_warmup.warmup_macro_cache")
    def test_warmup_all_calls_macro(self, mock_macro):
        mock_macro.return_value = 3
        count = warmup_all()
        assert count == 3
        mock_macro.assert_called_once()

    @patch("data.cache_warmup.warmup_macro_cache")
    def test_warmup_all_idempotent(self, mock_macro):
        mock_macro.return_value = 2
        warmup_all()
        warmup_all()
        assert mock_macro.call_count == 1

    @patch("data.cache_warmup.warmup_macro_cache")
    def test_reset_allows_rerun(self, mock_macro):
        mock_macro.return_value = 1
        warmup_all()
        reset_warmup_state()
        warmup_all()
        assert mock_macro.call_count == 2
