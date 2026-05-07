"""
Pipelines package.

A pipeline orchestrates one or more crews, manages shared memory,
and handles input/output plumbing between stages.
"""

from pipelines.base_pipeline import BasePipeline  # noqa: F401
from pipelines.content_pipeline import ContentPipeline  # noqa: F401
