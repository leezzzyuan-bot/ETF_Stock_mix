from compat.pre_patch import _apply_pre_patch  # noqa: F401 — must be first, before any crewai import
from compat.crewai_patches import apply_patches

apply_patches()
