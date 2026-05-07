"""
Pytest conftest — pre-patch CrewAI db_storage_path before any imports.

CrewAI 0.203.2 calls db_storage_path() during package initialization,
which tries to create ~/Library/Application Support/ETF-crewAI.
In sandboxed environments this fails with PermissionError.

This conftest patches the crewai source file BEFORE crewai is imported.
"""

import logging
import sys
from pathlib import Path

logger = logging.getLogger(__name__)


def _find_and_patch_crewai_paths():
    """Find crewai paths.py and patch it before crewai is imported."""
    import site
    import os

    fallback_dir = Path(__file__).resolve().parent / "data" / "crewai_db"
    fallback_dir.mkdir(parents=True, exist_ok=True)

    for site_dir in site.getsitepackages():
        paths_file = Path(site_dir) / "crewai" / "utilities" / "paths.py"
        if paths_file.exists():
            content = paths_file.read_text()
            if "data/crewai_db" in content:
                logger.info("crewai paths.py already patched")
                return

            patched = content.replace(
                "data_dir = appdirs.user_data_dir(appname, appauthor)",
                f'data_dir = "{fallback_dir}"  # patched by conftest.py',
            )
            paths_file.write_text(patched)
            logger.info("Patched crewai paths.py at %s -> %s", paths_file, fallback_dir)
            return

    logger.warning("Could not find crewai paths.py to patch")


def pytest_configure(config):
    """Patch crewai before any test imports."""
    target_dir = Path.home() / "Library" / "Application Support" / "ETF-crewAI"
    try:
        target_dir.mkdir(parents=True, exist_ok=True)
    except (PermissionError, OSError):
        pass

    if "crewai" not in sys.modules:
        try:
            _find_and_patch_crewai_paths()
        except Exception as e:
            logger.warning("Failed to patch crewai paths: %s", e)
