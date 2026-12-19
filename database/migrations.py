"""Migrations de schéma simples pour TrésoPerso.

Le schéma de base est appliqué via schema.sql (idempotent). Ce module permet
d'ajouter des migrations incrémentales lors des évolutions futures.
"""

from __future__ import annotations

import sqlite3
from typing import Callable


def _migration_1(conn: sqlite3.Connection) -> None:
    """Ajout du lien de récurrence sur les transactions (idempotent)."""
    cols = {row["name"] for row in conn.execute("PRAGMA table_info(transactions)").fetchall()}
    if "recurring_operation_id" not in cols:
        conn.execute(
            "ALTER TABLE transactions ADD COLUMN recurring_operation_id INTEGER REFERENCES recurring_operations(id) ON DELETE SET NULL"
        )
    if "scheduled_date" not in cols:
        conn.execute("ALTER TABLE transactions ADD COLUMN scheduled_date TEXT")
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_transactions_recurring ON transactions(recurring_operation_id)"
    )
    conn.execute(
        """
        CREATE UNIQUE INDEX IF NOT EXISTS idx_transactions_recurring_occurrence
        ON transactions(recurring_operation_id, scheduled_date)
        WHERE recurring_operation_id IS NOT NULL AND scheduled_date IS NOT NULL
        """
    )


def _migration_2(conn: sqlite3.Connection) -> None:
    """Historique des mouvements d'épargne."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS savings_movements (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            goal_id        INTEGER NOT NULL,
            movement_type  TEXT NOT NULL CHECK (movement_type IN ('deposit', 'withdraw')),
            amount         INTEGER NOT NULL CHECK (amount > 0),
            movement_date  TEXT NOT NULL,
            account_id     INTEGER,
            transfer_group_id TEXT,
            note           TEXT,
            created_at     TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
            FOREIGN KEY (goal_id) REFERENCES savings_goals(id) ON DELETE CASCADE,
            FOREIGN KEY (account_id) REFERENCES accounts(id) ON DELETE SET NULL
        )
        """
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_savings_movements_goal ON savings_movements(goal_id, movement_date)")


# Liste ordonnée de migrations: (version, description, sql|callable)
MIGRATIONS: list[tuple[int, str, str | Callable[[sqlite3.Connection], None]]] = [
    (1, "Ajout du lien de récurrence sur les transactions", _migration_1),
    (2, "Ajout de l'historique des mouvements d'épargne", _migration_2),
]


def _ensure_schema_version_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS schema_version (
            version     INTEGER PRIMARY KEY,
            description TEXT NOT NULL,
            applied_at  TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
        )
        """
    )


def current_version(conn: sqlite3.Connection) -> int:
    _ensure_schema_version_table(conn)
    row = conn.execute("SELECT COALESCE(MAX(version), 0) AS v FROM schema_version").fetchone()
    return int(row["v"])


def apply_migrations(conn: sqlite3.Connection) -> list[int]:
    """Applique les migrations manquantes. Retourne les versions appliquées."""
    _ensure_schema_version_table(conn)
    applied: list[int] = []
    current = current_version(conn)
    for version, description, action in MIGRATIONS:
        if version <= current:
            continue
        if callable(action):
            action(conn)
        else:
            conn.executescript(action)
        conn.execute(
            "INSERT INTO schema_version(version, description) VALUES (?, ?)",
            (version, description),
        )
        applied.append(version)
    return applied
