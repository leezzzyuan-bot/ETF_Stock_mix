"""Tests for the base task factory."""

import pytest
from unittest.mock import patch, MagicMock

from tasks.base_task import BaseTaskFactory


def test_create_task_with_defaults():
    """Task creation should not fail with minimal arguments."""
    with patch("tasks.base_task.OUTPUT_DIR", MagicMock()):
        task = BaseTaskFactory.create(
            description="Test description",
            expected_output="Test expected output",
        )
        assert task.description == "Test description"


def test_create_task_with_output_file():
    """Task should accept a relative output file path."""
    from pathlib import Path
    with patch("tasks.base_task.OUTPUT_DIR", Path("/fake/output")):
        with patch("tasks.base_task.Task") as mock_task_cls:
            BaseTaskFactory.create(
                description="Test",
                expected_output="Test",
                output_file="subdir/result.md",
            )
            call_kwargs = mock_task_cls.call_args.kwargs
            assert call_kwargs["output_file"] == "output/subdir/result.md"
