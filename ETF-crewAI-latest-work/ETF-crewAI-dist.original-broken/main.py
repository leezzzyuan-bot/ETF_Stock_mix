#!/usr/bin/env python3
"""
CrewAI Multi-Agent Framework — Entry Point.

Run from the project root::

    python main.py --topic "AI trends in 2026"

Or with options::

    python main.py --topic "AI trends in 2026" --format report --process hierarchical --verbose

For ETF analysis::

    python main.py --etf-test
"""

from __future__ import annotations

import argparse
import sys

# Ensure the project root is on sys.path so that package imports work
# even when the script is invoked directly (``python main.py``).
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import compat  # noqa: F401 — apply CrewAI Pydantic V2 compatibility patches


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="CrewAI Multi-Agent Collaboration Framework",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python main.py --topic 'Quantum computing basics'\n"
            "  python main.py --topic 'Climate change' --format report\n"
            "  python main.py --topic 'LLM agents' --process hierarchical --verbose\n"
            "  python main.py --etf-test  # 测试ETF投资分析团队\n"
        ),
    )
    parser.add_argument(
        "--topic", "-t",
        type=str,
        required=False,
        help="The topic for the content pipeline.",
    )
    parser.add_argument(
        "--format", "-f",
        type=str,
        default="article",
        choices=["article", "report", "blog_post", "summary"],
        help="Output format (default: article).",
    )
    parser.add_argument(
        "--process", "-p",
        type=str,
        default="sequential",
        choices=["sequential", "hierarchical"],
        help="Crew process mode (default: sequential).",
    )
    parser.add_argument(
        "--criteria", "-c",
        type=str,
        default=None,
        help="Additional review criteria for the reviewer agent.",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose logging and CrewAI output.",
    )
    parser.add_argument(
        "--etf-test",
        action="store_true",
        help="Run ETF investment analysis team test (overrides other options).",
    )

    return parser.parse_args()


def run_etf_test():
    """运行ETF投资分析团队测试"""
    print("=" * 80)
    print("🎯 ETF投资分析团队测试")
    print("=" * 80)
    print()
    print("测试参数:")
    print("  目标ETF: 513180")
    print("  用户风险偏好: 激进型")
    print("  投资期限: 定投3年")
    print("=" * 80)
    print()

    try:
        from crews.etf_crew import create_etf_crew

        # 创建ETF分析团队
        crew = create_etf_crew(
            topic="513180",
            user_risk_level="激进型",
            investment_horizon="定投3年",
            process_mode="sequential",
        )

        print("🚀 启动ETF投资分析流程...")
        print("=" * 80)
        print()

        # 执行分析（verbose已在Crew创建时设置）
        print("🔍 调试模式已启用 - 将显示Agent思考过程")
        print("-" * 80)
        result = crew.kickoff()

        print()
        print("=" * 80)
        print("📊 最终投资策略报告")
        print("=" * 80)
        print()
        print(result)
        print()
        print("=" * 80)
        print("✅ ETF投资分析完成")
        print("=" * 80)

    except Exception as e:
        print(f"❌ 执行失败: {e}")
        import traceback
        traceback.print_exc()


def main() -> None:
    args = parse_args()

    # 检查是否运行ETF测试
    if args.etf_test:
        run_etf_test()
        return

    # 如果没有指定topic且不是ETF测试，显示帮助
    if not args.topic:
        parser = argparse.ArgumentParser()
        parser.print_help()
        print("\n💡 使用 --etf-test 运行ETF投资分析团队测试")
        return

    # ── 1. Initialise logging ─────────────────────────────────
    from utils.logger import setup_logging
    from config import get_settings

    setup_logging()
    settings = get_settings()

    if args.verbose:
        import logging
        logging.getLogger().setLevel(logging.DEBUG)
        settings.verbose = True

    logger = logging.getLogger(__name__)
    logger.info("Starting CrewAI Multi-Agent Framework")
    logger.info("Topic: '%s' | Format: %s | Process: %s", args.topic, args.format, args.process)

    # ── 2. Create and run the pipeline ─────────────────────────
    from pipelines.content_pipeline import ContentPipeline
    from memory import MemoryStore

    memory = MemoryStore()
    pipeline = ContentPipeline(memory=memory)

    results = pipeline.execute(
        topic=args.topic,
        content_format=args.format,
        review_criteria=args.criteria,
        process_mode=args.process,
    )

    # ── 3. Display results ─────────────────────────────────────
    print("\n" + "=" * 60)
    print("PIPELINE RESULTS")
    print("=" * 60)

    final = results.get("final_result", "")
    print(f"\n{final}")

    # Print section summaries
    for key in ("research", "content", "review"):
        if key in results and results[key]:
            section_title = key.upper()
            preview = results[key][:500]
            print(f"\n--- {section_title} (preview) ---")
            print(f"{preview}...")
            if len(results[key]) > 500:
                print(f"  [{len(results[key])} chars total]")

    print("\n" + "=" * 60)
    print("Pipeline completed. Check the output/ directory for saved files.")
    print("=" * 60)


if __name__ == "__main__":
    main()
