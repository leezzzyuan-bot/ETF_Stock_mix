#!/usr/bin/env python3
"""
stock-analysis-docs 自动化分析管道
每日收盘后执行：获取数据 → 6大模块分析 → 生成报告 → Git推送

数据层: 复用 ETF-crewAI 的共享数据服务 (shared_data_service.py)
依赖: 需要在 ETF-crewAI 融合项目的 Python 环境中运行

用法:
  cd /path/to/ETF-crewAI-dist
  source .venv/bin/activate
  python3 stock-analysis-docs/daily_analysis.py
  
  # 指定日期（补分析）
  python3 daily_analysis.py --date 2026-05-05
  
  # 仅测试不推送
  python3 daily_analysis.py --dry-run
"""

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

# ========== 路径配置 ==========
PROJECT_ROOT = Path(__file__).resolve().parent
REPORTS_DIR = PROJECT_ROOT / "daily-reports"
THEMATIC_DIR = PROJECT_ROOT / "thematic-reports"

# ETF-crewAI 项目路径（共享数据层）。默认使用当前分发包父目录，也可通过
# ETF_CREWAI_ROOT 环境变量覆盖，方便 WorkBuddy/Open Claw 调度。
ETF_CREWAI_ROOT = Path(os.environ.get("ETF_CREWAI_ROOT", PROJECT_ROOT.parent)).resolve()
ETF_CREWAI_VENV_PYTHON = ETF_CREWAI_ROOT / ".venv" / "bin" / "python3"

# 确保能导入共享数据层
if str(ETF_CREWAI_ROOT) not in sys.path:
    sys.path.insert(0, str(ETF_CREWAI_ROOT))


def get_target_date():
    """获取分析目标日期（上一个交易日）"""
    today = datetime.now()
    if today.weekday() == 0:     # 周一 → 上周五
        return today - timedelta(days=3)
    elif today.weekday() == 5:   # 周六 → 周五
        return today - timedelta(days=1)
    elif today.weekday() == 6:   # 周日 → 周五
        return today - timedelta(days=2)
    else:
        return today - timedelta(days=1)


def fetch_market_data(date_str):
    """使用共享数据层（ETF-crewAI的成熟数据工具）获取市场数据"""
    print(f"📡 获取 {date_str} 市场数据（共享数据层）...")

    # 导入共享数据层
    try:
        from tools.shared_data_service import get_a_spot_data
    except ImportError:
        print("  ⚠️ 共享数据层不可用，降级为直接使用 AKShare")
        return _fetch_fallback(date_str)

    # 使用共享数据层获取A股全量行情
    df_spot = get_a_spot_data()
    if df_spot is None or df_spot.empty:
        print("  ⚠️ 共享数据层获取失败，降级处理")
        return _fetch_fallback(date_str)

    print(f"  ✅ 全量行情: {len(df_spot)} 只股票")

    data = {
        "date": date_str,
        "total_stocks": len(df_spot),
        "top_gainers": [],
        "top_losers": [],
        "volume_leaders": [],
        "industry_stats": {},
        "data_source": "shared_data_service (AKShare)",
    }

    # 涨幅TOP20
    top20_cols = ["代码", "名称", "最新价", "涨跌幅", "成交量", "成交额", "市盈率-动态", "市净率"]
    top20 = df_spot.nlargest(20, "涨跌幅").reindex(columns=top20_cols)
    for _, row in top20.iterrows():
        data["top_gainers"].append(
            {
                "code": row["代码"],
                "name": row["名称"],
                "price": row["最新价"],
                "change_pct": row["涨跌幅"],
                "volume": row["成交量"],
                "turnover": row["成交额"],
                "pe": row["市盈率-动态"] if "市盈率-动态" in row else None,
                "pb": row["市净率"] if "市净率" in row else None,
            }
        )

    # 跌幅TOP10
    bottom10 = df_spot.nsmallest(10, "涨跌幅").reindex(
        columns=["代码", "名称", "最新价", "涨跌幅", "成交量", "成交额"]
    )
    for _, row in bottom10.iterrows():
        data["top_losers"].append(
            {
                "code": row["代码"],
                "name": row["名称"],
                "price": row["最新价"],
                "change_pct": row["涨跌幅"],
            }
        )

    # 成交额TOP10
    vol10 = df_spot.nlargest(10, "成交额").reindex(columns=["代码", "名称", "成交额", "涨跌幅"])
    for _, row in vol10.iterrows():
        data["volume_leaders"].append(
            {
                "code": row["代码"],
                "name": row["名称"],
                "turnover": row["成交额"],
                "change_pct": row["涨跌幅"],
            }
        )

    # 行业分布统计
    if "所属行业" in df_spot.columns:
        industry_spot = df_spot[df_spot["涨跌幅"] > 0]
        industry = industry_spot.groupby("所属行业").size()
        data["industry_stats"] = industry.nlargest(10).to_dict()

    # 保存原始数据
    data_file = PROJECT_ROOT / "data" / f"market_data_{date_str}.json"
    data_file.parent.mkdir(exist_ok=True)
    with open(data_file, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, default=str)
    print(f"  ✅ 数据已保存: {data_file}")

    return data


def _fetch_fallback(date_str):
    """降级方案：直接使用AKShare"""
    try:
        import akshare as ak
        df_spot = ak.stock_zh_a_spot_em()
        data = {
            "date": date_str,
            "total_stocks": len(df_spot),
            "top_gainers": [],
            "top_losers": [],
            "volume_leaders": [],
            "industry_stats": {},
            "data_source": "akshare_fallback",
        }
        top20 = df_spot.nlargest(20, "涨跌幅").reindex(
            columns=["代码", "名称", "最新价", "涨跌幅", "成交量", "成交额"]
        )
        for _, row in top20.iterrows():
            data["top_gainers"].append({
                "code": row["代码"], "name": row["名称"], "price": row["最新价"],
                "change_pct": row["涨跌幅"], "volume": row["成交量"],
                "turnover": row["成交额"], "pe": None, "pb": None,
            })
        # 跌幅、成交额...
        bottom10 = df_spot.nsmallest(10, "涨跌幅").reindex(columns=["代码", "名称", "最新价", "涨跌幅"])
        for _, row in bottom10.iterrows():
            data["top_losers"].append({
                "code": row["代码"], "name": row["名称"],
                "price": row["最新价"], "change_pct": row["涨跌幅"],
            })
        vol10 = df_spot.nlargest(10, "成交额").reindex(columns=["代码", "名称", "成交额", "涨跌幅"])
        for _, row in vol10.iterrows():
            data["volume_leaders"].append({
                "code": row["代码"], "name": row["名称"],
                "turnover": row["成交额"], "change_pct": row["涨跌幅"],
            })
        return data
    except Exception as e:
        print(f"  ❌ 降级方案也失败: {e}")
        return None


def generate_daily_report(data, date_str):
    """生成每日分析报告"""
    print(f"📝 生成 {date_str} 每日分析报告...")

    year, month, _ = date_str.split("-")
    daily_dir = PROJECT_ROOT / year / f"{year}-{month}" / "daily-reports"
    daily_dir.mkdir(parents=True, exist_ok=True)

    report_file = daily_dir / f"{date_str}-涨跌幅排行.md"

    # 构建报告内容
    lines = []
    lines.append(f"# 📊 涨跌幅排行榜分析报告")
    lines.append(f"")
    lines.append(f"**日期**: {date_str}")
    lines.append(f"**分析师**: 🦞 小龙虾 (AI自动生成)")
    lines.append(f"**数据来源**: AKShare / 东方财富")
    lines.append(f"**更新时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"")
    lines.append(f"---")
    lines.append(f"")
    lines.append(f"## 🔥 今日核心发现")
    lines.append(f"")

    if data["top_gainers"]:
        top1 = data["top_gainers"][0]
        lines.append(
            f"1. **{top1['name']} ({top1['code']})** - 涨幅 **{top1['change_pct']:+.2f}%**，现价 ¥{top1['price']}"
        )
        if len(data["top_gainers"]) > 1:
            top2 = data["top_gainers"][1]
            lines.append(
                f"2. **{top2['name']} ({top2['code']})** - 涨幅 **{top2['change_pct']:+.2f}%**，现价 ¥{top2['price']}"
            )
        if len(data["top_gainers"]) > 2:
            top3 = data["top_gainers"][2]
            lines.append(
                f"3. **{top3['name']} ({top3['code']})** - 涨幅 **{top3['change_pct']:+.2f}%**，现价 ¥{top3['price']}"
            )

    lines.append(f"")
    lines.append(f"---")
    lines.append(f"")
    lines.append(f"## 📈 涨幅排行 TOP20")
    lines.append(f"")
    lines.append(
        f"| 排名 | 代码 | 名称 | 现价 | 涨跌幅 | 成交额(亿) | PE | PB | 备注 |"
    )
    lines.append(f"|------|------|------|------|--------|-----------|-----|-----|------|")

    for i, s in enumerate(data["top_gainers"], 1):
        pe = f"{s['pe']:.1f}" if s["pe"] and s["pe"] > 0 else "N/A"
        pb = f"{s['pb']:.2f}" if s["pb"] and s["pb"] > 0 else "N/A"
        turnover_yi = f"{s['turnover'] / 1e8:.1f}" if s["turnover"] else "N/A"
        remark = ""
        if s["pe"] and s["pe"] > 200:
            remark = "⚠️高PE"
        elif s["pe"] and s["pe"] < 0:
            remark = "🔴亏损"
        lines.append(
            f"| {i} | {s['code']} | {s['name']} | ¥{s['price']} | {s['change_pct']:+.2f}% | {turnover_yi} | {pe} | {pb} | {remark} |"
        )

    lines.append(f"")
    lines.append(f"---")
    lines.append(f"")
    lines.append(f"## 📉 跌幅排行 TOP10（避坑参考）")
    lines.append(f"")
    lines.append(f"| 排名 | 代码 | 名称 | 现价 | 涨跌幅 |")
    lines.append(f"|------|------|------|------|--------|")

    for i, s in enumerate(data["top_losers"], 1):
        lines.append(f"| {i} | {s['code']} | {s['name']} | ¥{s['price']} | {s['change_pct']:+.2f}% |")

    lines.append(f"")
    lines.append(f"---")
    lines.append(f"")
    lines.append(f"## 💰 成交额排行 TOP10")
    lines.append(f"")
    lines.append(f"| 排名 | 代码 | 名称 | 成交额(亿) | 涨跌幅 |")
    lines.append(f"|------|------|------|-----------|--------|")

    for i, s in enumerate(data["volume_leaders"], 1):
        turnover_yi = f"{s['turnover'] / 1e8:.1f}" if s["turnover"] else "N/A"
        lines.append(
            f"| {i} | {s['code']} | {s['name']} | {turnover_yi} | {s['change_pct']:+.2f}% |"
        )

    lines.append(f"")
    lines.append(f"---")
    lines.append(f"")
    lines.append(f"## 📊 行业分布（涨幅>0）")
    lines.append(f"")

    if data.get("industry_stats"):
        for industry, count in list(data["industry_stats"].items())[:10]:
            bar = "█" * min(count, 20)
            lines.append(f"- {industry}: {bar} ({count}只)")
    else:
        lines.append(f"- 暂无行业分类数据")

    lines.append(f"")
    lines.append(f"---")
    lines.append(f"")
    lines.append(f"## ⚠️ 风险提示")
    lines.append(f"")
    lines.append(f"1. 以上数据来自东方财富实时行情，**不构成投资建议**")
    lines.append(f"2. 涨幅过大（>20%）的个股注意追高风险")
    lines.append(f"3. PE>200倍或PE为负的标的需特别谨慎")
    lines.append(f"4. 请结合巴菲特15项checklist进行基本面验证")
    lines.append(f"")
    lines.append(f"---")
    lines.append(f"")
    lines.append(f"*🤖 由小龙虾AI自动生成于 {datetime.now().strftime('%Y-%m-%d %H:%M')}*")
    lines.append(f"*⚠️ 免责声明：本报告仅供参考，不构成投资建议。股市有风险，入市需谨慎。*")

    # 写入文件
    report_content = "\n".join(lines)
    with open(report_file, "w", encoding="utf-8") as f:
        f.write(report_content)

    print(f"  ✅ 报告已生成: {report_file}")
    return report_file


def generate_notification_summary(data, date_str, report_file):
    """生成微信推送摘要"""
    top3 = data["top_gainers"][:3]
    lines = []
    lines.append(f"📊 每日股市分析已完成（{date_str}）\n")
    lines.append(f"🔥 今日核心发现：")

    for i, s in enumerate(top3, 1):
        pe_info = f"PE={s['pe']:.0f}" if s["pe"] and s["pe"] > 0 else ""
        lines.append(
            f"{i}. {s['name']}({s['code']}) +{s['change_pct']:.2f}% ¥{s['price']} {pe_info}"
        )

    # 统计
    up_count = len([s for s in data["top_gainers"] if s["change_pct"] > 0])
    lines.append(f"\n📈 上涨: {up_count}只 | 📉 下跌: {data['total_stocks'] - up_count}只")
    lines.append(f"\n📄 完整报告: {report_file}")
    lines.append(f"\n⚠️ 免责声明：以上分析仅供参考，不构成投资建议")

    return "\n".join(lines)


def git_commit_push(date_str):
    """Git提交推送"""
    try:
        subprocess.run(["git", "add", "."], cwd=PROJECT_ROOT, check=True)
        subprocess.run(
            ["git", "commit", "-m", f"📊 {date_str}: 每日市场分析 (AKShare自动生成)"],
            cwd=PROJECT_ROOT,
            check=True,
        )
        subprocess.run(["git", "push"], cwd=PROJECT_ROOT, check=True)
        print("  ✅ Git推送成功")
        return True
    except subprocess.CalledProcessError as e:
        print(f"  ⚠️ Git操作失败: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(description="每日股市分析管道")
    parser.add_argument("--date", type=str, help="分析日期 (YYYY-MM-DD)，默认上一交易日")
    parser.add_argument("--dry-run", action="store_true", help="仅生成报告，不推送")
    args = parser.parse_args()

    date_str = args.date or get_target_date().strftime("%Y-%m-%d")
    print(f"🚀 启动每日分析管道: {date_str}")
    print(f"   项目目录: {PROJECT_ROOT}")
    print(f"   模式: {'仅生成(不推送)' if args.dry_run else '完整流程'}")
    print()

    # 1. 获取数据
    try:
        data = fetch_market_data(date_str)
    except Exception as e:
        print(f"❌ 数据获取失败: {e}")
        sys.exit(1)

    # 2. 生成报告
    try:
        report_file = generate_daily_report(data, date_str)
    except Exception as e:
        print(f"❌ 报告生成失败: {e}")
        sys.exit(1)

    # 3. Git推送
    if not args.dry_run:
        git_commit_push(date_str)
    else:
        print("  ⏭️ 跳过Git推送 (dry-run模式)")

    # 4. 生成通知摘要
    summary = generate_notification_summary(data, date_str, report_file)
    print()
    print("=" * 60)
    print("📱 微信推送摘要:")
    print("=" * 60)
    print(summary)
    print("=" * 60)

    # 保存摘要供自动化任务读取
    summary_file = PROJECT_ROOT / "data" / f"notification_{date_str}.txt"
    with open(summary_file, "w", encoding="utf-8") as f:
        f.write(summary)

    print(f"\n✅ 分析完成! 报告: {report_file}")


if __name__ == "__main__":
    main()
