"""Service de gestion des catégories."""

from __future__ import annotations

import sqlite3
from typing import Optional

from database.connection import db_transaction
from models.category import Category
from utils.validators import optional_text, require_text

VALID_CATEGORY_TYPES = {"income", "expense"}


def _row_to_category(row: sqlite3.Row) -> Category:
    return Category(
        id=row["id"],
        name=row["name"],
        category_type=row["category_type"],
        description=row["description"],
    )


def list_categories(*, category_type: Optional[str] = None) -> list[Category]:
    with db_transaction() as conn:
        params: tuple = ()
        where = ""
        if category_type:
            if category_type not in VALID_CATEGORY_TYPES:
                raise ValueError("Type de catégorie invalide.")
            where = "WHERE category_type = ?"
            params = (category_type,)
        rows = conn.execute(
            f"""
            SELECT id, name, category_type, description
            FROM categories
            {where}
            ORDER BY category_type ASC, name COLLATE NOCASE ASC
            """,
            params,
        ).fetchall()
        return [_row_to_category(r) for r in rows]


def get_category(category_id: int) -> Category | None:
    with db_transaction() as conn:
        row = conn.execute(
            "SELECT id, name, category_type, description FROM categories WHERE id = ?",
            (category_id,),
        ).fetchone()
        return _row_to_category(row) if row else None


def create_category(*, name: str, category_type: str, description: Optional[str] = None) -> int:
    name = require_text(name, "Nom de la catégorie", max_length=100)
    if category_type not in VALID_CATEGORY_TYPES:
        raise ValueError("Type de catégorie invalide.")
    description = optional_text(description, max_length=300)

    with db_transaction() as conn:
        duplicate = conn.execute(
            "SELECT id FROM categories WHERE lower(name) = lower(?) AND category_type = ?",
            (name, category_type),
        ).fetchone()
        if duplicate:
            raise ValueError("Cette catégorie existe déjà pour ce type.")

        cur = conn.execute(
            "INSERT INTO categories(name, category_type, description) VALUES (?, ?, ?)",
            (name, category_type, description),
        )
        return int(cur.lastrowid)


def update_category(category_id: int, *, name: str, category_type: str, description: Optional[str] = None) -> None:
    name = require_text(name, "Nom de la catégorie", max_length=100)
    if category_type not in VALID_CATEGORY_TYPES:
        raise ValueError("Type de catégorie invalide.")
    description = optional_text(description, max_length=300)

    with db_transaction() as conn:
        row = conn.execute("SELECT id FROM categories WHERE id = ?", (category_id,)).fetchone()
        if row is None:
            raise ValueError("Catégorie introuvable.")

        duplicate = conn.execute(
            """
            SELECT id FROM categories
            WHERE lower(name) = lower(?) AND category_type = ? AND id != ?
            """,
            (name, category_type, category_id),
        ).fetchone()
        if duplicate:
            raise ValueError("Une autre catégorie avec ce nom existe déjà pour ce type.")

        conn.execute(
            "UPDATE categories SET name = ?, category_type = ?, description = ? WHERE id = ?",
            (name, category_type, description, category_id),
        )


def delete_category(category_id: int, *, force: bool = False) -> None:
    """Supprime une catégorie.

    Par défaut, refuse si la catégorie est référencée.
    """
    with db_transaction() as conn:
        row = conn.execute("SELECT id FROM categories WHERE id = ?", (category_id,)).fetchone()
        if row is None:
            raise ValueError("Catégorie introuvable.")

        if not force:
            for table, label in [
                ("transactions", "transactions"),
                ("recurring_operations", "opérations récurrentes"),
                ("budgets", "budgets"),
            ]:
                ref = conn.execute(
                    f"SELECT 1 FROM {table} WHERE category_id = ? LIMIT 1",
                    (category_id,),
                ).fetchone()
                if ref:
                    raise ValueError(
                        f"Impossible de supprimer cette catégorie car elle est utilisée par des {label}."
                    )

        conn.execute("DELETE FROM categories WHERE id = ?", (category_id,))
