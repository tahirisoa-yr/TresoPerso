"""Gestion de la connexion SQLite et initialisation de la base."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from config import DB_PATH, SCHEMA_PATH, ensure_runtime_dirs


def _configure_connection(conn: sqlite3.Connection) -> None:
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA synchronous = NORMAL;")


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    """Retourne une nouvelle connexion SQLite configurée."""
    ensure_runtime_dirs()
    path = db_path or DB_PATH
    conn = sqlite3.connect(path, detect_types=sqlite3.PARSE_DECLTYPES)
    _configure_connection(conn)
    return conn


@contextmanager
def db_transaction(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    """Context manager transactionnel.

    - Ouvre une connexion.
    - COMMIT si aucune exception.
    - ROLLBACK en cas d'exception.
    - Ferme la connexion à la fin.
    """
    conn = get_connection(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path | None = None, schema_path: Path | None = None) -> None:
    """Initialise la base de données en appliquant le schéma SQL."""
    ensure_runtime_dirs()
    path = db_path or DB_PATH
    schema = schema_path or SCHEMA_PATH

    if not schema.exists():
        raise FileNotFoundError(f"Schéma SQL introuvable: {schema}")

    schema_sql = schema.read_text(encoding="utf-8")
    conn = get_connection(path)
    try:
        conn.executescript(schema_sql)
        conn.commit()
    finally:
        conn.close()
