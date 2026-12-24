from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import aiosqlite


@dataclass(frozen=True, slots=True)
class SelectionRecord:
    user_id: int
    course_key: str
    course_title: str
    group_key: str
    group_label: str
    time_range: str
    duration_hours: int
    created_at: str


class Database:
    """SQLite (aiosqlite) asosidagi sodda va ishonchli ma'lumotlar bazasi qatlami."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)

    @staticmethod
    def _now_iso() -> str:
        return datetime.now(timezone.utc).isoformat(timespec="seconds")

    async def init(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        async with aiosqlite.connect(self.db_path, timeout=10.0) as db:
            await db.execute("PRAGMA foreign_keys = ON;")
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    full_name TEXT NOT NULL,
                    username TEXT,
                    first_seen_at TEXT NOT NULL,
                    last_seen_at TEXT NOT NULL
                )
                """
            )
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS selections (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    course_key TEXT NOT NULL,
                    course_title TEXT NOT NULL,
                    group_key TEXT NOT NULL,
                    group_label TEXT NOT NULL,
                    time_range TEXT NOT NULL,
                    duration_hours INTEGER NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users (user_id) ON DELETE CASCADE
                )
                """
            )
            await db.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_selections_user_id
                ON selections (user_id, id DESC)
                """
            )
            await db.commit()

    async def upsert_user(
        self,
        user_id: int,
        full_name: str,
        username: str | None = None,
    ) -> None:
        now = self._now_iso()
        async with aiosqlite.connect(self.db_path, timeout=10.0) as db:
            await db.execute(
                """
                INSERT INTO users (user_id, full_name, username, first_seen_at, last_seen_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    full_name = excluded.full_name,
                    username = excluded.username,
                    last_seen_at = excluded.last_seen_at
                """,
                (user_id, full_name, username, now, now),
            )
            await db.commit()

    async def save_selection(
        self,
        *,
        user_id: int,
        full_name: str,
        username: str | None,
        course_key: str,
        course_title: str,
        group_key: str,
        group_label: str,
        time_range: str,
        duration_hours: int,
    ) -> SelectionRecord:
        now = self._now_iso()
        async with aiosqlite.connect(self.db_path, timeout=10.0) as db:
            await db.execute("PRAGMA foreign_keys = ON;")
            await db.execute(
                """
                INSERT INTO users (user_id, full_name, username, first_seen_at, last_seen_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    full_name = excluded.full_name,
                    username = excluded.username,
                    last_seen_at = excluded.last_seen_at
                """,
                (user_id, full_name, username, now, now),
            )
            await db.execute(
                """
                INSERT INTO selections (
                    user_id,
                    course_key,
                    course_title,
                    group_key,
                    group_label,
                    time_range,
                    duration_hours,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    course_key,
                    course_title,
                    group_key,
                    group_label,
                    time_range,
                    duration_hours,
                    now,
                ),
            )
            await db.commit()

        return SelectionRecord(
            user_id=user_id,
            course_key=course_key,
            course_title=course_title,
            group_key=group_key,
            group_label=group_label,
            time_range=time_range,
            duration_hours=duration_hours,
            created_at=now,
        )

    async def get_last_selection(self, user_id: int) -> SelectionRecord | None:
        async with aiosqlite.connect(self.db_path, timeout=10.0) as db:
            cursor = await db.execute(
                """
                SELECT
                    user_id,
                    course_key,
                    course_title,
                    group_key,
                    group_label,
                    time_range,
                    duration_hours,
                    created_at
                FROM selections
                WHERE user_id = ?
                ORDER BY id DESC
                LIMIT 1
                """,
                (user_id,),
            )
            row = await cursor.fetchone()
            await cursor.close()

        if row is None:
            return None

        return SelectionRecord(
            user_id=row[0],
            course_key=row[1],
            course_title=row[2],
            group_key=row[3],
            group_label=row[4],
            time_range=row[5],
            duration_hours=row[6],
            created_at=row[7],
        )

    async def count_selections(self) -> int:
        async with aiosqlite.connect(self.db_path, timeout=10.0) as db:
            cursor = await db.execute("SELECT COUNT(*) FROM selections")
            row = await cursor.fetchone()
            await cursor.close()
        return int(row[0]) if row else 0
