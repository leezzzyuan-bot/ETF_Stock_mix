"""
推荐追踪系统 (Recommendation Tracker)

功能:
1. 记录每次推荐（标的、价格、日期、来源、理由）
2. 跟踪推荐后N天的实际收益率
3. 策略有效性分析（胜率、平均收益、最大回撤）
4. 支持 stock-analysis-docs 和 ETF-crewAI 两个项目的推荐追踪

数据库: SQLite (recommendation_tracker.db)
"""

from __future__ import annotations

import json
import logging
import sqlite3
import threading
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

import pandas as pd

logger = logging.getLogger(__name__)

# 数据库路径
DB_PATH = Path(__file__).resolve().parent.parent / "data" / "recommendation_tracker.db"


class RecommendationTracker:
    """推荐追踪器"""

    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self.db_path = str(DB_PATH)
        self._conn = None
        self._init_db()
        self._initialized = True

    @property
    def conn(self) -> sqlite3.Connection:
        if self._conn is None:
            self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
            self._conn.execute("PRAGMA journal_mode=WAL;")
        return self._conn

    def _init_db(self):
        """初始化数据库表"""
        with self._lock:
            c = self.conn.cursor()
            # 推荐记录表
            c.execute("""
                CREATE TABLE IF NOT EXISTS recommendations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT NOT NULL,
                    source TEXT NOT NULL,
                    code TEXT NOT NULL,
                    name TEXT NOT NULL,
                    price REAL,
                    action TEXT NOT NULL,
                    reason TEXT,
                    confidence TEXT,
                    created_at TEXT NOT NULL
                )
            """)
            # 收益率跟踪表
            c.execute("""
                CREATE TABLE IF NOT EXISTS performance (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    rec_id INTEGER NOT NULL,
                    check_date TEXT NOT NULL,
                    current_price REAL,
                    return_pct REAL,
                    days_held INTEGER,
                    FOREIGN KEY (rec_id) REFERENCES recommendations(id)
                )
            """)
            self.conn.commit()

    def add_recommendation(
        self,
        code: str,
        name: str,
        price: float,
        action: str,
        source: str = "stock-analysis-docs",
        reason: str = "",
        confidence: str = "中",
        date: str | None = None,
    ) -> int:
        """添加推荐记录"""
        date = date or datetime.now().strftime("%Y-%m-%d")
        created = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self._lock:
            c = self.conn.cursor()
            c.execute("""
                INSERT INTO recommendations (date, source, code, name, price, action, reason, confidence, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (date, source, code, name, price, action, reason, confidence, created))
            self.conn.commit()
            return c.lastrowid

    def update_performance(self, rec_id: int):
        """更新推荐收益率（从AKShare获取最新价格）"""
        # 获取推荐记录
        rec = self.get_recommendation(rec_id)
        if not rec:
            return

        # 获取最新价格
        try:
            from tools.shared_data_service import get_etf_data, get_a_spot_data
            latest_price = None
            if rec["source"] == "ETF-crewAI":
                df = get_etf_data(rec["code"], days=5)
                if df is not None and not df.empty:
                    latest_price = float(df.iloc[-1].get("收盘价", 0))
            else:
                df = get_a_spot_data()
                if df is not None:
                    row = df[df["代码"] == rec["code"]]
                    if not row.empty:
                        latest_price = float(row.iloc[0].get("最新价", 0))

            if latest_price and rec["price"] > 0:
                return_pct = (latest_price - rec["price"]) / rec["price"] * 100
                days_held = (datetime.now() - datetime.strptime(rec["date"], "%Y-%m-%d")).days
                check_date = datetime.now().strftime("%Y-%m-%d")

                with self._lock:
                    c = self.conn.cursor()
                    c.execute("""
                        INSERT INTO performance (rec_id, check_date, current_price, return_pct, days_held)
                        VALUES (?, ?, ?, ?, ?)
                    """, (rec_id, check_date, latest_price, return_pct, days_held))
                    self.conn.commit()

                logger.info("推荐 #%d (%s) 收益率更新: %.2f%% (%d天)", rec_id, rec["code"], return_pct, days_held)
        except Exception as e:
            logger.warning("更新推荐收益率失败 #%d: %s", rec_id, e)

    def get_recommendation(self, rec_id: int) -> dict | None:
        """获取推荐记录"""
        c = self.conn.cursor()
        c.execute("SELECT * FROM recommendations WHERE id = ?", (rec_id,))
        row = c.fetchone()
        if row:
            cols = [d[0] for d in c.description]
            return dict(zip(cols, row))
        return None

    def get_all_recommendations(
        self,
        source: str | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
        limit: int = 100,
    ) -> pd.DataFrame:
        """获取推荐列表"""
        query = "SELECT * FROM recommendations WHERE 1=1"
        params = []
        if source:
            query += " AND source = ?"
            params.append(source)
        if start_date:
            query += " AND date >= ?"
            params.append(start_date)
        if end_date:
            query += " AND date <= ?"
            params.append(end_date)
        query += " ORDER BY date DESC LIMIT ?"
        params.append(limit)

        return pd.read_sql_query(query, self.conn, params=params)

    def get_performance_summary(
        self,
        source: str | None = None,
        days: int = 30,
    ) -> dict:
        """获取策略有效性摘要"""
        start = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
        query = """
            SELECT r.code, r.name, r.price, r.date, r.action, r.source,
                   p.current_price, p.return_pct, p.days_held, p.check_date
            FROM recommendations r
            LEFT JOIN performance p ON r.id = p.rec_id
            WHERE r.date >= ?
        """
        params = [start]
        if source:
            query += " AND r.source = ?"
            params.append(source)
        query += " ORDER BY r.date DESC"

        df = pd.read_sql_query(query, self.conn, params=params)

        if df.empty:
            return {"total": 0, "win_rate": 0, "avg_return": 0, "data": df}

        # 统计
        valid = df[df["return_pct"].notna()]
        total = len(valid)
        wins = (valid["return_pct"] > 0).sum() if total > 0 else 0
        win_rate = wins / total * 100 if total > 0 else 0
        avg_return = valid["return_pct"].mean() if total > 0 else 0
        max_return = valid["return_pct"].max() if total > 0 else 0
        min_return = valid["return_pct"].min() if total > 0 else 0

        return {
            "total": len(df),
            "tracked": total,
            "win_rate": round(win_rate, 1),
            "avg_return": round(avg_return, 2),
            "max_return": round(max_return, 2),
            "min_return": round(min_return, 2),
            "period_days": days,
            "data": df,
        }

    def update_all_performance(self):
        """更新所有活跃推荐的收益率"""
        c = self.conn.cursor()
        c.execute("SELECT id FROM recommendations ORDER BY date DESC LIMIT 50")
        rec_ids = [row[0] for row in c.fetchall()]
        for rid in rec_ids:
            self.update_performance(rid)

    def generate_report(self, days: int = 30) -> str:
        """生成追踪报告"""
        summary = self.get_performance_summary(days=days)

        lines = [
            f"📊 推荐追踪报告 · 近{days}天",
            f"{'='*40}",
            f"总推荐数: {summary['total']}",
            f"有跟踪数据: {summary['tracked']}",
            f"胜率: {summary['win_rate']}%",
            f"平均收益: {summary['avg_return']:+.2f}%",
            f"最佳: {summary['max_return']:+.2f}%",
            f"最差: {summary['min_return']:+.2f}%",
        ]

        if not summary["data"].empty:
            lines.append(f"\n{'─'*40}")
            lines.append("最近推荐TOP10:")
            for _, row in summary["data"].head(10).iterrows():
                ret = f"{row['return_pct']:+.2f}%" if pd.notna(row.get("return_pct")) else "待跟踪"
                lines.append(f"  {row['date']} {row['name']}({row['code']}) {ret} ({row.get('action','')})")

        return "\n".join(lines)


# 全局追踪器
tracker = RecommendationTracker()


def get_tracker() -> RecommendationTracker:
    """获取全局追踪器实例"""
    return tracker
