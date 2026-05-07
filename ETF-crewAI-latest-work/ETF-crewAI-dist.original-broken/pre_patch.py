"""
Pre-patch for CrewAI db_storage_path.

CrewAI's rag.chromadb.constants calls db_storage_path() at module
import time, which tries to create ~/Library/Application Support/ETF-crewAI.
In sandboxed environments this path may not be writable.

This module sets CREWAI_STORAGE_DIR to a writable project-local path
BEFORE any crewai import happens.

Import this as the very first thing in your application::

    import compat.pre_patch  # noqa: F401 — must be first!
"""

import logging
import os
from pathlib import Path

logger = logging.getLogger(__name__)


def _apply_pre_patch() -> None:
    fallback_dir = Path(__file__).resolve().parent.parent / "data" / "crewai_storage"
    fallback_dir.mkdir(parents=True, exist_ok=True)

    os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")
    os.environ.setdefault("OTEL_SDK_DISABLED", "true")
    os.environ.setdefault("OTEL_TRACES_EXPORTER", "none")
    os.environ.setdefault("OTEL_METRICS_EXPORTER", "none")
    os.environ.setdefault("OTEL_LOGS_EXPORTER", "none")
    os.environ["CREWAI_STORAGE_DIR"] = str(fallback_dir)
    os.environ["CREWAI_DB_STORAGE_PATH"] = str(fallback_dir)
    logger.info("CREWAI_STORAGE_DIR set to: %s", fallback_dir)


_apply_pre_patch()
