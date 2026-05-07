"""Small timeout helper for blocking third-party data APIs."""

from __future__ import annotations

import concurrent.futures
import logging
from collections.abc import Callable
from typing import TypeVar

T = TypeVar("T")


def run_with_timeout(
    func: Callable[..., T],
    *args,
    timeout: int,
    logger: logging.Logger | None = None,
) -> T | None:
    """Run a blocking callable without letting the caller hang indefinitely."""
    executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
    future = executor.submit(func, *args)
    try:
        return future.result(timeout=timeout)
    except concurrent.futures.TimeoutError:
        future.cancel()
        if logger:
            logger.warning("Timed out after %ss: %s", timeout, getattr(func, "__name__", func))
        return None
    except Exception as exc:
        if logger:
            logger.debug(
                "Timed callable failed: %s - %s",
                getattr(func, "__name__", func),
                exc,
                exc_info=True,
            )
        return None
    finally:
        executor.shutdown(wait=False, cancel_futures=True)
