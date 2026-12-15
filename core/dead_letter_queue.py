
import json
import sqlite3

from pathlib import Path
from datetime import datetime, timezone
from contextlib import contextmanager


class DeadLetterQueue:
    """Persistent SQLite queue for updates that repeatedly fail."""

    def __init__(self, db_path="data/dead_letters.db"):
        self.db_path = str(db_path)

        Path(self.db_path).parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self._initialize()

    @contextmanager
    def _connection(self):
        connection = sqlite3.connect(self.db_path)

        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def _initialize(self):
        with self._connection() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS dead_letters (
                    update_id INTEGER PRIMARY KEY,
                    payload TEXT NOT NULL,
                    attempts INTEGER NOT NULL,
                    error TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)

    def add(self, update_id, payload, attempts, error):
        if (
            isinstance(update_id, bool)
            or not isinstance(update_id, int)
        ):
            raise ValueError("update_id must be an integer.")

        if (
            isinstance(attempts, bool)
            or not isinstance(attempts, int)
            or attempts < 1
        ):
            raise ValueError("attempts must be a positive integer.")

        serialized = json.dumps(
            payload,
            ensure_ascii=False
        )

        created_at = datetime.now(
            timezone.utc
        ).isoformat()

        with self._connection() as connection:
            connection.execute("""
                INSERT INTO dead_letters (
                    update_id,
                    payload,
                    attempts,
                    error,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(update_id)
                DO UPDATE SET
                    payload = excluded.payload,
                    attempts = excluded.attempts,
                    error = excluded.error
            """, (
                update_id,
                serialized,
                attempts,
                str(error)[:1000],
                created_at
            ))

    def get(self, update_id):
        with self._connection() as connection:
            row = connection.execute("""
                SELECT update_id, payload, attempts, error, created_at
                FROM dead_letters
                WHERE update_id = ?
            """, (update_id,)).fetchone()

        if row is None:
            return None

        return {
            "update_id": row[0],
            "payload": json.loads(row[1]),
            "attempts": row[2],
            "error": row[3],
            "created_at": row[4]
        }

    def list_items(self, limit=100):
        if (
            isinstance(limit, bool)
            or not isinstance(limit, int)
            or limit < 1
        ):
            raise ValueError("limit must be positive.")

        with self._connection() as connection:
            rows = connection.execute("""
                SELECT update_id, payload, attempts, error, created_at
                FROM dead_letters
                ORDER BY created_at ASC
                LIMIT ?
            """, (limit,)).fetchall()

        return [
            {
                "update_id": row[0],
                "payload": json.loads(row[1]),
                "attempts": row[2],
                "error": row[3],
                "created_at": row[4]
            }
            for row in rows
        ]

    def remove(self, update_id):
        with self._connection() as connection:
            cursor = connection.execute("""
                DELETE FROM dead_letters
                WHERE update_id = ?
            """, (update_id,))

            return cursor.rowcount > 0

    def count(self):
        with self._connection() as connection:
            row = connection.execute(
                "SELECT COUNT(*) FROM dead_letters"
            ).fetchone()

        return row[0]

    def clear(self):
        with self._connection() as connection:
            connection.execute(
                "DELETE FROM dead_letters"
            )
