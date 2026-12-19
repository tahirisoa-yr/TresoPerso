"""Migrations de schéma simples pour TrésoPerso.

Le schéma de base est appliqué via schema.sql (idempotent). Ce module permet
d'ajouter des migrations incrémentales lors des évolutions futures.
"""

from __future__ import annotations

import sqlite3

# Liste ordonnée de migrations: (version, description, sql)
MIGRATIONS: list[tuple[int, str, str]] = [
    # Exemple futur:
    # (1, "Ajout colonne X", "ALTER TABLE accounts ADD COLUMN ...;"),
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
    for version, description, sql in MIGRATIONS:
        if version <= current:
            continue
        conn.executescript(sql)
        conn.execute(
            "INSERT INTO schema_version(version, description) VALUES (?, ?)",
            (version, description),
        )
        applied.append(version)
    return applied
