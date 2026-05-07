"""
Content Crew — research → analyse → write → review pipeline.

Demonstrates the full agent collaboration flow:
  1. **Researcher** gathers information on a topic.
  2. **DataAnalyst** extracts key data insights and statistics.
  3. **Writer** produces content based on research and data analysis.
  4. **Reviewer** evaluates and provides feedback.

Usage::

    from crews.content_crew import create_content_crew

    crew = create_content_crew(topic="AI trends in 2026")
    result = crew.kickoff()
    print(result)
"""

from __future__ import annotations

import logging

from crewai import Crew

from agents.researcher import create_researcher
from agents.data_analyst import create_data_analyst
from agents.writer import create_writer
from agents.reviewer import create_reviewer
from tasks.research_task import create_research_task
from tasks.data_analysis_task import create_data_analysis_task
from tasks.writing_task import create_writing_task
from tasks.review_task import create_review_task
from crews.base_crew import BaseCrewFactory

logger = logging.getLogger(__name__)


def create_content_crew(
    topic: str,
    content_format: str = "article",
    review_criteria: str | None = None,
    process_mode: str = "sequential",
) -> Crew:
    """Build the content production crew.

    Parameters
    ----------
    topic:
        The subject the crew will work on.
    content_format:
        Output format for the writing task (``article``, ``report``,
        ``blog_post``, ``summary``).
    review_criteria:
        Optional extra criteria for the reviewer.
    process_mode:
        ``"sequential"`` (default) or ``"hierarchical"``.

    Returns
    -------
    Crew
        A fully configured Crew instance ready to execute.
    """
    # ── 1. Create agents ───────────────────────────────────────
    researcher = create_researcher()
    data_analyst = create_data_analyst()
    writer = create_writer()
    reviewer = create_reviewer()

    logger.info(
        "Agents created: %s, %s, %s, %s",
        researcher.role,
        data_analyst.role,
        writer.role,
        reviewer.role,
    )

    # ── 2. Create tasks (chained via context) ─────────────────
    research_task = create_research_task(topic=topic, agent=researcher)

    data_analysis_task = create_data_analysis_task(
        topic=topic,
        agent=data_analyst,
        context=[research_task],
    )

    writing_task = create_writing_task(
        topic=topic,
        format=content_format,
        agent=writer,
        context=[research_task, data_analysis_task],
    )

    review_task = create_review_task(
        criteria=review_criteria,
        agent=reviewer,
        context=[writing_task],
    )

    logger.info(
        "Tasks created: %s → %s → %s → %s",
        "Research",
        "DataAnalysis",
        "Writing",
        "Review",
    )

    # ── 3. Assemble crew ──────────────────────────────────────
    from crewai import Process as P

    process = P.sequential if process_mode == "sequential" else P.hierarchical

    crew = BaseCrewFactory.create(
        name="ContentCrew",
        agents=[researcher, data_analyst, writer, reviewer],
        tasks=[research_task, data_analysis_task, writing_task, review_task],
        process=process,
    )

    logger.info("Crew 'ContentCrew' assembled (process=%s)", process_mode)
    return crew
