
import sqlite3
from pathlib import Path
from datetime import datetime, timezone


class HistoryManager:
    """Manage Nexa AI search history using SQLite."""

    def __init__(self):
        self.project_root = Path(__file__).resolve().parent.parent
        self.data_dir = self.project_root / "data"
        self.db_path = self.data_dir / "nexa.db"

        self.data_dir.mkdir(parents=True, exist_ok=True)

        self.create_table()

    def connect(self):
        return sqlite3.connect(self.db_path)

    def create_table(self):
        """Create history table if it does not exist."""

        with self.connect() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS search_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    query TEXT NOT NULL,
                    result_count INTEGER DEFAULT 0,
                    created_at TEXT NOT NULL
                )
            """)

    def add(self, query, result_count=0):
        """Save a search query."""

        query = str(query).strip()

        if not query:
            return False

        if not isinstance(result_count, int) or result_count < 0:
            raise ValueError("result_count must be a non-negative integer")

        created_at = datetime.now(timezone.utc).isoformat()

        with self.connect() as connection:
            connection.execute(
                """
                INSERT INTO search_history
                (query, result_count, created_at)
                VALUES (?, ?, ?)
                """,
                (query, result_count, created_at)
            )

        return True

    def get_all(self, limit=20):
        """Return the latest searches."""

        if not isinstance(limit, int) or limit < 1:
            raise ValueError("limit must be a positive integer")

        with self.connect() as connection:
            cursor = connection.execute(
                """
                SELECT id, query, result_count, created_at
                FROM search_history
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,)
            )

            return cursor.fetchall()

    def delete(self, history_id):
        """Delete one history record."""

        with self.connect() as connection:
            cursor = connection.execute(
                "DELETE FROM search_history WHERE id = ?",
                (history_id,)
            )

            return cursor.rowcount > 0

    def clear(self):
        """Delete all search history."""

        with self.connect() as connection:
            connection.execute("DELETE FROM search_history")

    def show(self, limit=20):
        """Display search history."""

        records = self.get_all(limit)

        print("\n========== NEXA AI HISTORY ==========")

        if not records:
            print("No search history found.")

        for record in records:
            history_id, query, count, created_at = record

            print(f"\nID: {history_id}")
            print(f"Query: {query}")
            print(f"Results: {count}")
            print(f"Date: {created_at}")

        print("\n=====================================")


if __name__ == "__main__":
    history = HistoryManager()

    history.add(
        "Nexa AI History Manager test",
        5
    )

    history.show()
