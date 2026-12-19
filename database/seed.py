"""Données initiales optionnelles.

ATTENTION: ce module ne doit être utilisé que sur demande explicite.
Il ne contient aucune donnée financière fictive.
"""

from __future__ import annotations

import sqlite3

from config import DEFAULT_EXPENSE_CATEGORIES, DEFAULT_INCOME_CATEGORIES


def seed_default_categories(conn: sqlite3.Connection) -> dict[str, int]:
    """Insère les catégories par défaut si absentes.

    Retourne le nombre de catégories insérées par type.
    """
    inserted = {"income": 0, "expense": 0}

    for name in DEFAULT_INCOME_CATEGORIES:
        cur = conn.execute(
            """
            INSERT OR IGNORE INTO categories(name, category_type, description)
            VALUES (?, 'income', NULL)
            """,
            (name,),
        )
        inserted["income"] += cur.rowcount

    for name in DEFAULT_EXPENSE_CATEGORIES:
        cur = conn.execute(
            """
            INSERT OR IGNORE INTO categories(name, category_type, description)
            VALUES (?, 'expense', NULL)
            """,
            (name,),
        )
        inserted["expense"] += cur.rowcount

    return inserted
