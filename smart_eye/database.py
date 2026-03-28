import sqlite3
from contextlib import contextmanager
from datetime import date, timedelta
from pathlib import Path
from typing import Generator

from smart_eye.config import DB_PATH


class Database:
    def __init__(self, db_path: Path = DB_PATH) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    @contextmanager
    def _connect(self) -> Generator[sqlite3.Connection, None, None]:
        conn = sqlite3.connect(self.db_path)
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _initialize(self) -> None:
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL
                )
                """
            )
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS screen_time (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT NOT NULL,
                    start_time TEXT NOT NULL,
                    end_time TEXT NOT NULL,
                    duration INTEGER NOT NULL
                )
                """
            )
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS break_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    break_time TEXT NOT NULL,
                    duration INTEGER NOT NULL,
                    status TEXT NOT NULL
                )
                """
            )
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS daily_summaries (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT NOT NULL UNIQUE,
                    screen_seconds INTEGER NOT NULL,
                    breaks_taken INTEGER NOT NULL,
                    breaks_skipped INTEGER NOT NULL
                )
                """
            )
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS webcam_usage (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT NOT NULL,
                    start_time TEXT NOT NULL,
                    end_time TEXT NOT NULL,
                    duration INTEGER NOT NULL
                )
                """
            )

    def log_screen_session(self, day: str, start_time: str, end_time: str, duration: int) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO screen_time(date, start_time, end_time, duration) VALUES(?, ?, ?, ?)",
                (day, start_time, end_time, duration),
            )

    def log_break(self, break_time: str, duration: int, status: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO break_logs(break_time, duration, status) VALUES(?, ?, ?)",
                (break_time, duration, status),
            )

    def update_daily_summary(self, day: str, screen_seconds: int, breaks_taken: int, breaks_skipped: int) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO daily_summaries(date, screen_seconds, breaks_taken, breaks_skipped)
                VALUES(?, ?, ?, ?)
                ON CONFLICT(date) DO UPDATE SET
                    screen_seconds=excluded.screen_seconds,
                    breaks_taken=excluded.breaks_taken,
                    breaks_skipped=excluded.breaks_skipped
                """,
                (day, screen_seconds, breaks_taken, breaks_skipped),
            )

    def log_webcam_usage(self, day: str, start_time: str, end_time: str, duration: int) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO webcam_usage(date, start_time, end_time, duration) VALUES(?, ?, ?, ?)",
                (day, start_time, end_time, duration),
            )

    def fetch_daily_last_days(self, days: int = 7) -> list[tuple[str, int, int, int]]:
        with self._connect() as conn:
            cursor = conn.execute(
                """
                SELECT date, screen_seconds, breaks_taken, breaks_skipped
                FROM daily_summaries
                ORDER BY date DESC
                LIMIT ?
                """,
                (days,),
            )
            rows = cursor.fetchall()
        return list(reversed(rows))

    def get_today_screen_seconds(self) -> int:
        today = date.today().isoformat()
        with self._connect() as conn:
            cursor = conn.execute(
                "SELECT COALESCE(SUM(duration), 0) FROM screen_time WHERE date = ?",
                (today,),
            )
            value = cursor.fetchone()[0]
        return int(value)

    def get_screen_period_totals(self) -> dict[str, int]:
        return self._get_period_totals("screen_time")

    def get_webcam_period_totals(self) -> dict[str, int]:
        return self._get_period_totals("webcam_usage")

    def _get_period_totals(self, table_name: str) -> dict[str, int]:
        today = date.today()
        today_iso = today.isoformat()
        week_start = (today - timedelta(days=today.weekday())).isoformat()
        month_start = today.replace(day=1).isoformat()

        with self._connect() as conn:
            daily = self._sum_for_range(conn, table_name, today_iso, today_iso)
            weekly = self._sum_for_range(conn, table_name, week_start, today_iso)
            monthly = self._sum_for_range(conn, table_name, month_start, today_iso)

        return {
            "daily": daily,
            "weekly": weekly,
            "monthly": monthly,
        }

    @staticmethod
    def _sum_for_range(conn: sqlite3.Connection, table_name: str, start_date: str, end_date: str) -> int:
        cursor = conn.execute(
            f"SELECT COALESCE(SUM(duration), 0) FROM {table_name} WHERE date BETWEEN ? AND ?",
            (start_date, end_date),
        )
        value = cursor.fetchone()[0]
        return int(value)

    def fetch_webcam_last_days(self, days: int = 7) -> list[tuple[str, int]]:
        with self._connect() as conn:
            cursor = conn.execute(
                """
                SELECT date, COALESCE(SUM(duration), 0) as webcam_seconds
                FROM webcam_usage
                GROUP BY date
                ORDER BY date DESC
                LIMIT ?
                """,
                (days,),
            )
            rows = cursor.fetchall()
        return list(reversed(rows))
