"""Tests for the base agent factory."""

import pytest
from unittest.mock import patch, MagicMock

from agents.base_agent import BaseAgentFactory


def test_create_agent_with_defaults():
    """Agent creation should not fail with minimal arguments."""
    with patch("agents.base_agent.get_settings") as mock_settings:
        mock_settings.return_value = MagicMock(
            openai_model_name="gpt-4o",
            openai_api_key="test-key",
            verbose=False,
        )
        agent = BaseAgentFactory.create(
            role="Test Agent",
            goal="Test goal",
            backstory="Test backstory",
        )
        assert agent.role == "Test Agent"
        assert agent.goal == "Test goal"
