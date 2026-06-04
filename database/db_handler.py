"""Асинхронний обробник SQLite через aiosqlite."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import aiosqlite


class DatabaseHandler:
    """Керує підключенням до БД та виконанням запитів."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self._connection: aiosqlite.Connection | None = None

    async def connect(self) -> None:
        """Відкриває з'єднання та створює необхідні таблиці."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._connection = await aiosqlite.connect(self.db_path)
        self._connection.row_factory = aiosqlite.Row
        await self._create_tables()

    async def close(self) -> None:
        """Закриває з'єднання з базою даних."""
        if self._connection is not None:
            await self._connection.close()
            self._connection = None

    async def _create_tables(self) -> None:
        """Створює таблиці, якщо вони ще не існують."""
        assert self._connection is not None

        await self._connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS warns (
                user_id   INTEGER NOT NULL,
                guild_id  INTEGER NOT NULL,
                count     INTEGER NOT NULL DEFAULT 0,
                reason    TEXT,
                PRIMARY KEY (user_id, guild_id)
            );
            """
        )
        await self._connection.commit()

    @property
    def connection(self) -> aiosqlite.Connection:
        """Повертає активне з'єднання або кидає помилку."""
        if self._connection is None:
            raise RuntimeError("База даних не підключена. Спочатку викличте connect().")
        return self._connection

    async def get_warns(self, user_id: int, guild_id: int) -> dict[str, Any] | None:
        """Отримує запис попереджень для користувача на сервері."""
        cursor = await self.connection.execute(
            """
            SELECT user_id, guild_id, count, reason
            FROM warns
            WHERE user_id = ? AND guild_id = ?
            """,
            (user_id, guild_id),
        )
        row = await cursor.fetchone()
        await cursor.close()
        return dict(row) if row else None

    async def get_warn_count(self, user_id: int, guild_id: int) -> int:
        """Повертає кількість попереджень користувача на сервері."""
        record = await self.get_warns(user_id, guild_id)
        return int(record["count"]) if record else 0

    async def add_warn(self, user_id: int, guild_id: int, reason: str) -> int:
        """
        Додає попередження користувачу.
        Повертає нову загальну кількість варнів.
        """
        existing = await self.get_warns(user_id, guild_id)

        if existing:
            new_count = int(existing["count"]) + 1
            await self.connection.execute(
                """
                UPDATE warns
                SET count = ?, reason = ?
                WHERE user_id = ? AND guild_id = ?
                """,
                (new_count, reason, user_id, guild_id),
            )
        else:
            new_count = 1
            await self.connection.execute(
                """
                INSERT INTO warns (user_id, guild_id, count, reason)
                VALUES (?, ?, ?, ?)
                """,
                (user_id, guild_id, new_count, reason),
            )

        await self.connection.commit()
        return new_count

    async def reset_warns(self, user_id: int, guild_id: int) -> None:
        """Скидає попередження користувача на сервері."""
        await self.connection.execute(
            "DELETE FROM warns WHERE user_id = ? AND guild_id = ?",
            (user_id, guild_id),
        )
        await self.connection.commit()
