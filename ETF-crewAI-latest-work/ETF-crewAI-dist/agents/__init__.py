"""
Agents package.

Each agent is defined in its own module and should:
  1. Inherit configuration conventions from ``BaseAgentFactory``
  2. Declare a clear role, goal, and backstory
  3. Accept optional ``tools`` and ``llm`` overrides
"""

from agents.base_agent import BaseAgentFactory  # noqa: F401
