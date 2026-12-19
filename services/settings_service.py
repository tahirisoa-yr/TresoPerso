"""Service des paramètres applicatifs (table settings)."""

from __future__ import annotations

from config import DEFAULT_CURRENCY
from database.connection import db_transaction


def get_setting(key: str, default: str | None = None) -> str | None:
    with db_transaction() as conn:
        row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else default


def get_currency() -> str:
    value = get_setting("currency", DEFAULT_CURRENCY)
    return (value or DEFAULT_CURRENCY).strip().upper() or DEFAULT_CURRENCY


def set_setting(key: str, value: str) -> None:
    with db_transaction() as conn:
        conn.execute(
            """
            INSERT INTO settings(key, value, updated_at)
            VALUES (?, ?, datetime('now', 'localtime'))
            ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=datetime('now', 'localtime')
            """,
            (key, value),
        )


def get_all_settings() -> dict[str, str]:
    with db_transaction() as conn:
        rows = conn.execute("SELECT key, value FROM settings ORDER BY key").fetchall()
        return {row["key"]: row["value"] for row in rows}
