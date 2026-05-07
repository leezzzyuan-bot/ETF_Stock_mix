"""
Writing task — produces polished content based on research output.

This task expects the output of a preceding research task as context.
"""

from __future__ import annotations

from crewai import Task

from tasks.base_task import BaseTaskFactory


def create_writing_task(
    topic: str,
    format: str = "article",
    agent=None,
    context: list[Task] | None = None,
) -> Task:
    """Create a writing task.

    Parameters
    ----------
    topic:
        The subject to write about.
    format:
        Output format — e.g. "article", "report", "blog_post", "summary".
    agent:
        The agent (e.g. Writer) that will execute this task.
    context:
        Upstream tasks (typically the research task).
    """
    format_guidance = {
        "article": "well-structured article with an engaging introduction, body sections, and a conclusion",
        "report": "formal report with executive summary, methodology, findings, and recommendations",
        "blog_post": "conversational blog post with headings, bullet points, and actionable takeaways",
        "summary": "concise summary with key findings and their implications",
    }

    guidance = format_guidance.get(format, format_guidance["article"])

    return BaseTaskFactory.create(
        description=(
            f"Based on the research findings provided, write a {guidance} "
            f"on the topic: **{topic}**\n\n"
            "Requirements:\n"
            "1. Build upon the research — do not introduce unsupported claims\n"
            "2. Maintain a consistent tone throughout\n"
            "3. Use clear headings and logical paragraph structure\n"
            "4. Cite sources from the research where appropriate\n"
            "5. Ensure the content is engaging and accessible to the target audience\n"
            "6. Save the final content using the file_write tool"
        ),
        expected_output=(
            f"A polished {format} that is well-structured, factually accurate, "
            "and written in a clear, engaging style. The content should be "
            "complete and ready for review."
        ),
        agent=agent,
        output_file=f"{format}_output.md",
        context=context,
    )
