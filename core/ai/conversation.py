
import sqlite3

from pathlib import Path
from datetime import datetime, timezone
from contextlib import closing
from typing import List, Optional


class ConversationManager:
    """Manage isolated and persistent AI conversations using SQLite."""

    def __init__(
        self,
        db_path: Optional[str] = None,
        max_messages: int = 20,
        history_enabled: bool = True
    ):

        if (
            not isinstance(max_messages, int)
            or isinstance(max_messages, bool)
            or max_messages < 1
        ):
            raise ValueError(
                "max_messages must be a positive integer."
            )

        if not isinstance(history_enabled, bool):
            raise TypeError(
                "history_enabled must be a boolean."
            )

        self.project_root = Path(__file__).resolve().parents[2]

        self.db_path = (
            Path(db_path)
            if db_path
            else self.project_root / "data" / "nexa.db"
        )

        self.db_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.max_messages = max_messages
        self.history_enabled = history_enabled

        self.create_table()

    # ======================================
    # DATABASE CONNECTION
    # ======================================

    def connect(self):

        return sqlite3.connect(
            str(self.db_path),
            timeout=10
        )

    # ======================================
    # DATABASE INITIALIZATION
    # ======================================

    def create_table(self):

        with closing(self.connect()) as connection:

            with connection:

                connection.execute("""
                    CREATE TABLE IF NOT EXISTS ai_messages (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id TEXT NOT NULL,
                        role TEXT NOT NULL,
                        content TEXT NOT NULL,
                        created_at TEXT NOT NULL
                    )
                """)

                connection.execute("""
                    CREATE INDEX IF NOT EXISTS
                    idx_ai_messages_user_id
                    ON ai_messages(user_id, id)
                """)

    # ======================================
    # INPUT VALIDATION
    # ======================================

    @staticmethod
    def _validate_user_id(user_id):

        if (
            not isinstance(user_id, str)
            or not user_id.strip()
        ):
            raise ValueError("Invalid user ID.")

        return user_id.strip()

    @staticmethod
    def _validate_message(role, content):

        if not isinstance(role, str):
            raise ValueError(
                "Role must be a string."
            )

        if role not in ("user", "assistant"):
            raise ValueError(
                "Role must be user or assistant."
            )

        if (
            not isinstance(content, str)
            or not content.strip()
        ):
            raise ValueError(
                "Message content cannot be empty."
            )

        return content.strip()

    # ======================================
    # ADD SINGLE MESSAGE
    # ======================================

    def add_message(
        self,
        user_id: str,
        role: str,
        content: str
    ) -> bool:

        user_id = self._validate_user_id(user_id)

        content = self._validate_message(
            role,
            content
        )

        if not self.history_enabled:
            return False

        created_at = datetime.now(
            timezone.utc
        ).isoformat()

        with closing(self.connect()) as connection:

            with connection:

                connection.execute(
                    """
                    INSERT INTO ai_messages
                    (user_id, role, content, created_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        user_id,
                        role,
                        content,
                        created_at
                    )
                )

                self._enforce_message_limit(
                    connection,
                    user_id
                )

        return True

    # ======================================
    # ADD COMPLETE EXCHANGE
    # ======================================

    def add_exchange(
        self,
        user_id: str,
        user_message: str,
        assistant_message: str
    ) -> bool:

        user_id = self._validate_user_id(user_id)

        user_message = self._validate_message(
            "user",
            user_message
        )

        assistant_message = self._validate_message(
            "assistant",
            assistant_message
        )

        if not self.history_enabled:
            return False

        created_at = datetime.now(
            timezone.utc
        ).isoformat()

        with closing(self.connect()) as connection:

            with connection:

                connection.executemany(
                    """
                    INSERT INTO ai_messages
                    (user_id, role, content, created_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    [
                        (
                            user_id,
                            "user",
                            user_message,
                            created_at
                        ),
                        (
                            user_id,
                            "assistant",
                            assistant_message,
                            created_at
                        )
                    ]
                )

                self._enforce_message_limit(
                    connection,
                    user_id
                )

        return True

    # ======================================
    # MESSAGE LIMIT
    # ======================================

    def _enforce_message_limit(
        self,
        connection,
        user_id
    ):

        connection.execute(
            """
            DELETE FROM ai_messages
            WHERE user_id = ?
            AND id NOT IN (
                SELECT id
                FROM ai_messages
                WHERE user_id = ?
                ORDER BY id DESC
                LIMIT ?
            )
            """,
            (
                user_id,
                user_id,
                self.max_messages
            )
        )

    # ======================================
    # GET HISTORY
    # ======================================

    def get_history(
        self,
        user_id: str
    ) -> List[dict]:

        if (
            not isinstance(user_id, str)
            or not user_id.strip()
        ):
            return []

        if not self.history_enabled:
            return []

        with closing(self.connect()) as connection:

            cursor = connection.execute(
                """
                SELECT role, content, created_at
                FROM (
                    SELECT id, role, content, created_at
                    FROM ai_messages
                    WHERE user_id = ?
                    ORDER BY id DESC
                    LIMIT ?
                )
                ORDER BY id ASC
                """,
                (
                    user_id.strip(),
                    self.max_messages
                )
            )

            rows = cursor.fetchall()
            cursor.close()

        return [
            {
                "role": role,
                "content": content,
                "created_at": created_at
            }
            for role, content, created_at in rows
        ]

    # ======================================
    # CLEAR USER HISTORY
    # ======================================

    def clear_history(
        self,
        user_id: str
    ) -> bool:

        if (
            not isinstance(user_id, str)
            or not user_id.strip()
        ):
            return False

        with closing(self.connect()) as connection:

            with connection:

                cursor = connection.execute(
                    """
                    DELETE FROM ai_messages
                    WHERE user_id = ?
                    """,
                    (user_id.strip(),)
                )

                deleted = cursor.rowcount
                cursor.close()

        return deleted > 0

    # ======================================
    # CLEAR ALL HISTORY
    # ======================================

    def clear_all(self) -> None:

        with closing(self.connect()) as connection:

            with connection:

                connection.execute(
                    "DELETE FROM ai_messages"
                )

    # ======================================
    # HISTORY SETTINGS
    # ======================================

    def set_history_enabled(
        self,
        enabled: bool
    ) -> None:

        if not isinstance(enabled, bool):
            raise TypeError(
                "enabled must be a boolean."
            )

        self.history_enabled = enabled
