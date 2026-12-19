"""Service des opérations récurrentes (revenus/dépenses planifiés)."""

from __future__ import annotations

import calendar
import sqlite3
from datetime import date, timedelta
from typing import Optional

from database.connection import db_transaction
from models.recurring import RecurringOperation
from utils.date_utils import to_iso
from utils.validators import optional_text, require_positive_amount, require_text

VALID_FREQUENCIES = {"daily", "weekly", "monthly", "yearly"}
VALID_TYPES = {"income", "expense"}


def _row_to_recurring(row: sqlite3.Row) -> RecurringOperation:
    keys = set(row.keys())
    return RecurringOperation(
        id=row["id"],
        label=row["label"],
        operation_type=row["operation_type"],
        category_id=row["category_id"],
        account_id=row["account_id"],
        amount=row["amount"],
        frequency=row["frequency"],
        start_date=row["start_date"],
        end_date=row["end_date"],
        next_due_date=row["next_due_date"],
        is_active=bool(row["is_active"]),
        created_at=row["created_at"],
        account_name=row["account_name"] if "account_name" in keys else None,
        category_name=row["category_name"] if "category_name" in keys else None,
    )


def add_interval(d: date, frequency: str) -> date:
    if frequency == "daily":
        return d + timedelta(days=1)
    if frequency == "weekly":
        return d + timedelta(weeks=1)
    if frequency == "monthly":
        month = d.month + 1
        year = d.year + (month - 1) // 12
        month = ((month - 1) % 12) + 1
        day = min(d.day, calendar.monthrange(year, month)[1])
        return date(year, month, day)
    if frequency == "yearly":
        year = d.year + 1
        day = min(d.day, calendar.monthrange(year, d.month)[1])
        return date(year, d.month, day)
    raise ValueError("Fréquence invalide.")


def _ensure_refs(conn: sqlite3.Connection, account_id: int, category_id: Optional[int], op_type: str) -> None:
    acc = conn.execute("SELECT id FROM accounts WHERE id = ?", (account_id,)).fetchone()
    if acc is None:
        raise ValueError("Compte introuvable.")
    if category_id is not None:
        cat = conn.execute("SELECT id, category_type FROM categories WHERE id = ?", (category_id,)).fetchone()
        if cat is None:
            raise ValueError("Catégorie introuvable.")
        if cat["category_type"] != op_type:
            raise ValueError("La catégorie ne correspond pas au type d'opération.")


def list_recurring(*, include_inactive: bool = True) -> list[RecurringOperation]:
    with db_transaction() as conn:
        where = "" if include_inactive else "WHERE r.is_active = 1"
        rows = conn.execute(
            f"""
            SELECT r.*, a.name AS account_name, c.name AS category_name
            FROM recurring_operations r
            JOIN accounts a ON a.id = r.account_id
            LEFT JOIN categories c ON c.id = r.category_id
            {where}
            ORDER BY r.is_active DESC, r.next_due_date ASC, r.id DESC
            """
        ).fetchall()
        return [_row_to_recurring(r) for r in rows]


def get_recurring(recurring_id: int) -> RecurringOperation | None:
    with db_transaction() as conn:
        row = conn.execute(
            """
            SELECT r.*, a.name AS account_name, c.name AS category_name
            FROM recurring_operations r
            JOIN accounts a ON a.id = r.account_id
            LEFT JOIN categories c ON c.id = r.category_id
            WHERE r.id = ?
            """,
            (recurring_id,),
        ).fetchone()
        return _row_to_recurring(row) if row else None


def create_recurring(
    *,
    label: str,
    operation_type: str,
    account_id: int,
    amount: int,
    frequency: str,
    start_date: str,
    end_date: Optional[str] = None,
    next_due_date: Optional[str] = None,
    category_id: Optional[int] = None,
    is_active: bool = True,
) -> int:
    label = require_text(label, "Libellé", max_length=200)
    if operation_type not in VALID_TYPES:
        raise ValueError("Type d'opération invalide.")
    if frequency not in VALID_FREQUENCIES:
        raise ValueError("Fréquence invalide.")
    amount = require_positive_amount(int(amount), "Montant")
    start_iso = to_iso(start_date)
    end_iso = to_iso(end_date) if end_date else None
    next_iso = to_iso(next_due_date) if next_due_date else start_iso
    if end_iso and next_iso > end_iso:
        raise ValueError("La prochaine échéance dépasse la date de fin.")

    with db_transaction() as conn:
        _ensure_refs(conn, account_id, category_id, operation_type)
        cur = conn.execute(
            """
            INSERT INTO recurring_operations(
                label, operation_type, category_id, account_id, amount, frequency,
                start_date, end_date, next_due_date, is_active
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (label, operation_type, category_id, account_id, amount, frequency, start_iso, end_iso, next_iso, int(is_active)),
        )
        return int(cur.lastrowid)


def update_recurring(
    recurring_id: int,
    *,
    label: str,
    operation_type: str,
    account_id: int,
    amount: int,
    frequency: str,
    start_date: str,
    end_date: Optional[str] = None,
    next_due_date: Optional[str] = None,
    category_id: Optional[int] = None,
    is_active: bool = True,
) -> None:
    label = require_text(label, "Libellé", max_length=200)
    if operation_type not in VALID_TYPES:
        raise ValueError("Type d'opération invalide.")
    if frequency not in VALID_FREQUENCIES:
        raise ValueError("Fréquence invalide.")
    amount = require_positive_amount(int(amount), "Montant")
    start_iso = to_iso(start_date)
    end_iso = to_iso(end_date) if end_date else None
    next_iso = to_iso(next_due_date) if next_due_date else start_iso
    if end_iso and next_iso > end_iso:
        raise ValueError("La prochaine échéance dépasse la date de fin.")

    with db_transaction() as conn:
        row = conn.execute("SELECT id FROM recurring_operations WHERE id = ?", (recurring_id,)).fetchone()
        if row is None:
            raise ValueError("Opération récurrente introuvable.")
        _ensure_refs(conn, account_id, category_id, operation_type)
        conn.execute(
            """
            UPDATE recurring_operations
            SET label=?, operation_type=?, category_id=?, account_id=?, amount=?, frequency=?,
                start_date=?, end_date=?, next_due_date=?, is_active=?
            WHERE id=?
            """,
            (label, operation_type, category_id, account_id, amount, frequency, start_iso, end_iso, next_iso, int(is_active), recurring_id),
        )


def set_recurring_active(recurring_id: int, active: bool) -> None:
    with db_transaction() as conn:
        row = conn.execute("SELECT id FROM recurring_operations WHERE id = ?", (recurring_id,)).fetchone()
        if row is None:
            raise ValueError("Opération récurrente introuvable.")
        conn.execute("UPDATE recurring_operations SET is_active=? WHERE id=?", (int(active), recurring_id))


def delete_recurring(recurring_id: int) -> None:
    with db_transaction() as conn:
        row = conn.execute("SELECT id FROM recurring_operations WHERE id = ?", (recurring_id,)).fetchone()
        if row is None:
            raise ValueError("Opération récurrente introuvable.")
        conn.execute("DELETE FROM recurring_operations WHERE id = ?", (recurring_id,))


def generate_due_operations(until_date: str | None = None) -> dict[str, int]:
    """Génère les transactions dues pour les opérations récurrentes actives.

    Idempotent grâce à l'index unique (recurring_operation_id, scheduled_date).
    Retourne le nombre d'opérations créées et ignorées.
    """
    limit_iso = to_iso(until_date) if until_date else date.today().isoformat()
    created = 0
    skipped = 0

    with db_transaction() as conn:
        recs = conn.execute(
            """
            SELECT * FROM recurring_operations
            WHERE is_active = 1 AND next_due_date <= ?
            ORDER BY next_due_date ASC, id ASC
            """,
            (limit_iso,),
        ).fetchall()

        for rec in recs:
            next_due = date.fromisoformat(rec["next_due_date"])
            end_iso = rec["end_date"]
            end_d = date.fromisoformat(end_iso) if end_iso else None
            limit_d = date.fromisoformat(limit_iso)

            # Générer toutes les échéances en retard jusqu'à la limite
            guard = 0
            while next_due <= limit_d and (end_d is None or next_due <= end_d):
                guard += 1
                if guard > 5000:
                    raise RuntimeError("Boucle de génération anormalement longue.")
                scheduled = next_due.isoformat()
                try:
                    cur = conn.execute(
                        """
                        INSERT OR IGNORE INTO transactions(
                            account_id, category_id, transaction_type, label, amount,
                            transaction_date, description, transfer_group_id,
                            recurring_operation_id, scheduled_date
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, NULL, ?, ?)
                        """,
                        (
                            rec["account_id"],
                            rec["category_id"],
                            rec["operation_type"],
                            rec["label"],
                            rec["amount"],
                            scheduled,
                            f"Généré automatiquement (échéance {scheduled})",
                            rec["id"],
                            scheduled,
                        ),
                    )
                    if cur.rowcount > 0:
                        created += 1
                    else:
                        skipped += 1
                except sqlite3.IntegrityError:
                    skipped += 1

                next_due = add_interval(next_due, rec["frequency"])

            # Mettre à jour la prochaine échéance
            conn.execute(
                "UPDATE recurring_operations SET next_due_date = ? WHERE id = ?",
                (next_due.isoformat(), rec["id"]),
            )

            # Désactiver si dépassé la date de fin
            if end_d is not None and next_due > end_d:
                conn.execute("UPDATE recurring_operations SET is_active = 0 WHERE id = ?", (rec["id"],))

    return {"created": created, "skipped": skipped}
