"""
Tests for the minimal CrewAI compatibility patches kept in the fusion build.
"""

from langchain_core.agents import AgentAction, AgentFinish, AgentStep


def test_apply_patches_is_idempotent():
    import compat  # noqa: F401 - trigger patch application
    from compat import crewai_patches

    crewai_patches.apply_patches()
    assert crewai_patches._patched is True

    patched_init = AgentStep.__init__
    crewai_patches.apply_patches()
    assert AgentStep.__init__ is patched_init


def test_agent_step_converts_agent_finish():
    """AgentStep(action=AgentFinish) is converted to a safe AgentAction."""
    import compat  # noqa: F401 - trigger patch application

    finish = AgentFinish(
        return_values={"output": "done"},
        log="Final Answer: done",
    )
    step = AgentStep(action=finish, observation="forced")  # type: ignore[arg-type]
    assert step.action.tool == "Final Answer"
    assert step.action.tool_input == "done"
    assert step.observation == "forced"


def test_agent_step_accepts_agent_action():
    """The safety net must not alter normal AgentAction construction."""
    import compat  # noqa: F401 - trigger patch application

    action = AgentAction(tool="test", tool_input="input", log="log")
    step = AgentStep(action=action, observation="obs")
    assert step.action.tool == "test"
    assert step.observation == "obs"
