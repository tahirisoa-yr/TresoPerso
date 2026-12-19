"""Service de gestion des budgets."""

from __future__ import annotations

import calendar
import sqlite3
from typing import Optional

from database.connection import db_transaction
from models.budget import Budget
from utils.validators import require_positive_amount


def _month_bounds(year: int, month: int) -> tuple[str, str]:
    last_day = calendar.monthrange(year, month)[1]
    return f"{year:04d}-{month:02d}-01", f"{year:04d}-{month:02d}-{last_day:02d}"


def _row_to_budget(row: sqlite3.Row) -> Budget:
    keys = set(row.keys())
    return Budget(
        id=row["id"],
        category_id=row["category_id"],
        amount=row["amount"],
        month=row["month"],
        year=row["year"],
        category_name=row["category_name"] if "category_name" in keys else None,
        spent_amount=int(row["spent_amount"] or 0) if "spent_amount" in keys else 0,
    )


def _compute_spent(conn: sqlite3.Connection, *, category_id: Optional[int], month: int, year: int) -> int:
    start, end = _month_bounds(year, month)
    if category_id is None:
        row = conn.execute(
            """
            SELECT COALESCE(SUM(amount), 0) AS spent
            FROM transactions
            WHERE transaction_type = 'expense'
              AND transaction_date >= ? AND transaction_date <= ?
            """,
            (start, end),
        ).fetchone()
    else:
        row = conn.execute(
            """
            SELECT COALESCE(SUM(amount), 0) AS spent
            FROM transactions
            WHERE transaction_type = 'expense'
              AND category_id = ?
              AND transaction_date >= ? AND transaction_date <= ?
            """,
            (category_id, start, end),
        ).fetchone()
    return int(row["spent"] or 0)


def list_budgets(*, month: int, year: int) -> list[Budget]:
    with db_transaction() as conn:
        rows = conn.execute(
            """
            SELECT b.*, c.name AS category_name
            FROM budgets b
            LEFT JOIN categories c ON c.id = b.category_id
            WHERE b.month = ? AND b.year = ?
            ORDER BY CASE WHEN b.category_id IS NULL THEN 0 ELSE 1 END, c.name COLLATE NOCASE
            """,
            (month, year),
        ).fetchall()
        result: list[Budget] = []
        for row in rows:
            spent = _compute_spent(conn, category_id=row["category_id"], month=month, year=year)
            b = _row_to_budget(row)
            b.spent_amount = spent
            result.append(b)
        return result


def get_budget(budget_id: int) -> Budget | None:
    with db_transaction() as conn:
        row = conn.execute(
            """
            SELECT b.*, c.name AS category_name
            FROM budgets b
            LEFT JOIN categories c ON c.id = b.category_id
            WHERE b.id = ?
            """,
            (budget_id,),
        ).fetchone()
        if row is None:
            return None
        b = _row_to_budget(row)
        b.spent_amount = _compute_spent(conn, category_id=b.category_id, month=b.month, year=b.year)
        return b


def create_budget(*, category_id: Optional[int], amount: int, month: int, year: int) -> int:
    amount = require_positive_amount(int(amount), "Montant du budget")
    month = int(month)
    year = int(year)
    if month < 1 or month > 12:
        raise ValueError("Mois invalide.")
    if year < 2000:
        raise ValueError("Année invalide.")

    with db_transaction() as conn:
        if category_id is not None:
            cat = conn.execute("SELECT id, category_type FROM categories WHERE id = ?", (category_id,)).fetchone()
            if cat is None:
                raise ValueError("Catégorie introuvable.")
            if cat["category_type"] != "expense":
                raise ValueError("Le budget ne peut être associé qu'à une catégorie de dépense.")

        existing = conn.execute(
            """
            SELECT id FROM budgets
            WHERE month = ? AND year = ? AND ((category_id = ?) OR (category_id IS NULL AND ? IS NULL))
            """,
            (month, year, category_id, category_id),
        ).fetchone()
        if existing:
            raise ValueError("Un budget existe déjà pour cette catégorie/période.")

        cur = conn.execute(
            "INSERT INTO budgets(category_id, amount, month, year) VALUES (?, ?, ?, ?)",
            (category_id, amount, month, year),
        )
        return int(cur.lastrowid)


def update_budget(budget_id: int, *, category_id: Optional[int], amount: int, month: int, year: int) -> None:
    amount = require_positive_amount(int(amount), "Montant du budget")
    month = int(month)
    year = int(year)
    if month < 1 or month > 12:
        raise ValueError("Mois invalide.")
    if year < 2000:
        raise ValueError("Année invalide.")

    with db_transaction() as conn:
        row = conn.execute("SELECT id FROM budgets WHERE id = ?", (budget_id,)).fetchone()
        if row is None:
            raise ValueError("Budget introuvable.")
        if category_id is not None:
            cat = conn.execute("SELECT id, category_type FROM categories WHERE id = ?", (category_id,)).fetchone()
            if cat is None:
                raise ValueError("Catégorie introuvable.")
            if cat["category_type"] != "expense":
                raise ValueError("Le budget ne peut être associé qu'à une catégorie de dépense.")

        existing = conn.execute(
            """
            SELECT id FROM budgets
            WHERE month = ? AND year = ? AND ((category_id = ?) OR (category_id IS NULL AND ? IS NULL)) AND id != ?
            """,
            (month, year, category_id, category_id, budget_id),
        ).fetchone()
        if existing:
            raise ValueError("Un budget existe déjà pour cette catégorie/période.")

        conn.execute(
            "UPDATE budgets SET category_id=?, amount=?, month=?, year=? WHERE id=?",
            (category_id, amount, month, year, budget_id),
        )


def delete_budget(budget_id: int) -> None:
    with db_transaction() as conn:
        row = conn.execute("SELECT id FROM budgets WHERE id = ?", (budget_id,)).fetchone()
        if row is None:
            raise ValueError("Budget introuvable.")
        conn.execute("DELETE FROM budgets WHERE id = ?", (budget_id,))
