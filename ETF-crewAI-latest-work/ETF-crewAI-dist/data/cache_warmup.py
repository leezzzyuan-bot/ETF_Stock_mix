"""
Cache pre-warming module.

Pre-loads macro-economic indicators for popular ETFs so that the
fundamental-analysis agent can read them from the local SQLite cache
instead of making slow network calls on every request.

Typical usage::

    from data.cache_warmup import warmup_macro_cache, warmup_all

    # Warm up everything at application start
    warmup_all()

    # Or selectively warm up macro data only
    warmup_macro_cache()
"""

from __future__ import annotations

import concurrent.futures
import logging
import threading
from datetime import datetime
from typing import List

from data.cache_manager import get_cache_manager

logger = logging.getLogger(__name__)

_POPULAR_INDICATORS: List[str] = ["cpi", "ppi", "gdp", "m2"]

_WARMUP_LOCK = threading.Lock()
_warmed = False


def _fetch_and_cache_indicator(indicator: str) -> bool:
    """Fetch a single macro indicator and write it to the cache.

    Returns True if new data was written, False otherwise.
    """
    cache = get_cache_manager()
    today = datetime.now().strftime("%Y-%m-%d")

    existing = cache.get_macro_cache(indicator, today)
    if existing is not None:
        logger.debug("Warmup: [%s] already cached for %s", indicator, today)
        return False

    try:
        from tools.macro_data_tool import MacroDataTool
        tool = MacroDataTool()
        raw = tool._run(indicator=indicator)
        if raw and not raw.startswith("数据获取失败"):
            cache.set_macro_cache(
                indicator_code=indicator,
                data_date=today,
                data={"content": raw},
                expires_days=1,
            )
            logger.info("Warmup: [%s] cached successfully", indicator)
            return True
        else:
            logger.warning("Warmup: [%s] tool returned no data", indicator)
            return False
    except Exception as exc:
        logger.error("Warmup: [%s] failed - %s", indicator, exc)
        return False


def warmup_macro_cache(indicators: List[str] | None = None) -> int:
    """Pre-warm macro data cache for the given indicators.

    Parameters
    ----------
    indicators:
        List of indicator codes.  Defaults to the four most common ones.

    Returns
    -------
    int
        Number of indicators successfully cached.
    """
    if indicators is None:
        indicators = _POPULAR_INDICATORS

    success_count = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        futures = {
            pool.submit(_fetch_and_cache_indicator, ind): ind
            for ind in indicators
        }
        for future in concurrent.futures.as_completed(futures, timeout=30):
            try:
                if future.result():
                    success_count += 1
            except Exception as exc:
                ind = futures[future]
                logger.error("Warmup: [%s] exception - %s", ind, exc)

    logger.info(
        "Warmup: macro cache complete - %d/%d indicators cached",
        success_count, len(indicators),
    )
    return success_count


def warmup_all() -> int:
    """Pre-warm all caches (macro data, search, etc.).

    Safe to call multiple times; subsequent calls are no-ops within
    the same process unless *force* is True.

    Returns
    -------
    int
        Total number of items successfully cached.
    """
    global _warmed

    with _WARMUP_LOCK:
        if _warmed:
            logger.debug("Warmup: already warmed, skipping")
            return 0
        _warmed = True

    total = warmup_macro_cache()
    logger.info("Warmup: all caches warmed - %d items cached", total)
    return total


def reset_warmup_state() -> None:
    """Reset the warmup guard so the next call to ``warmup_all`` runs again."""
    global _warmed
    with _WARMUP_LOCK:
        _warmed = False
