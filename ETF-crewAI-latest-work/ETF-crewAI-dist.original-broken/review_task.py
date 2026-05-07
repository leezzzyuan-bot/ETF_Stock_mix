"""
Review task — evaluates content quality and provides actionable feedback.

This is typically the final task in a content pipeline.
"""

from __future__ import annotations

from crewai import Task

from tasks.base_task import BaseTaskFactory


def create_review_task(
    criteria: str | None = None,
    agent=None,
    context: list[Task] | None = None,
) -> Task:
    """Create a review task.

    Parameters
    ----------
    criteria:
        Optional additional review criteria.
    agent:
        The agent (e.g. Reviewer) that will execute this task.
    context:
        Upstream tasks (typically the writing task).
    """
    extra_criteria = ""
    if criteria:
        extra_criteria = f"\n\nAdditional criteria to evaluate:\n{criteria}"

    return BaseTaskFactory.create(
        description=(
            "Review the content produced by the writer. Evaluate it on:\n"
            "1. **Factual Accuracy** — Are all claims supported by the research?\n"
            "2. **Completeness** — Does it cover all key aspects of the topic?\n"
            "3. **Clarity & Structure** — Is it well-organized and easy to follow?\n"
            "4. **Tone & Style** — Is the tone appropriate and consistent?\n"
            "5. **Actionability** — Can the reader derive clear value from it?"
            f"{extra_criteria}\n\n"
            "Provide a structured review with:\n"
            "- Overall assessment (APPROVED / NEEDS_REVISION)\n"
            "- Score for each criterion (1-5)\n"
            "- Specific issues found (with locations)\n"
            "- Actionable suggestions for improvement"
        ),
        expected_output=(
            "A structured review report containing an overall assessment, "
            "per-criterion scores, identified issues, and improvement suggestions. "
            "Format as a markdown document."
        ),
        agent=agent,
        output_file="review_output.md",
        context=context,
    )
