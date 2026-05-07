"""
Logging utilities.

Call ``setup_logging()`` once at application start (from ``main.py``).
All modules should obtain a logger via ``logging.getLogger(__name__)``.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

from config.settings import LOG_DIR, get_settings


def setup_logging() -> None:
    """Configure root logger with console + file handlers."""
    settings = get_settings()
    log_level = settings.log_level.upper()

    LOG_DIR.mkdir(parents=True, exist_ok=True)
    log_file = LOG_DIR / "app.log"

    fmt = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
    datefmt = "%Y-%m-%d %H:%M:%S"
    formatter = logging.Formatter(fmt, datefmt=datefmt)

    # -- Console handler --
    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(formatter)

    # -- File handler (rotating) --
    from logging.handlers import RotatingFileHandler

    file_handler = RotatingFileHandler(
        log_file, maxBytes=5 * 1024 * 1024, backupCount=3, encoding="utf-8"
    )
    file_handler.setFormatter(formatter)

    # -- Root logger --
    root = logging.getLogger()
    root.setLevel(log_level)
    root.addHandler(console)
    root.addHandler(file_handler)

    logging.getLogger(__name__).debug("Logging initialised (level=%s, file=%s)", log_level, log_file)
