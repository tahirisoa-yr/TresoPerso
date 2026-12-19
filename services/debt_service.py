"""Service de gestion des dettes et créances."""

from __future__ import annotations

import sqlite3
from datetime import date
from typing import Optional

from database.connection import db_transaction
from models.debt import Debt, DebtPayment
from services.transaction_service import create_transaction
from utils.date_utils import to_iso
from utils.validators import optional_text, require_positive_amount, require_text

VALID_TYPES = {"payable", "receivable"}
VALID_STATUSES = {"active", "paid", "cancelled", "late"}


def _effective_status(status: str, due_date: Optional[str], remaining: int) -> str:
    if status == "cancelled":
        return "cancelled"
    if remaining <= 0:
        return "paid"
    if due_date:
        try:
            if date.fromisoformat(due_date) < date.today():
                return "late"
        except ValueError:
            pass
    if status == "paid":
        return "active"  # incohérent, mais on corrige
    return "active"


def _row_to_debt(row: sqlite3.Row) -> Debt:
    remaining = max(int(row["initial_amount"]) - int(row["paid_amount"] or 0), 0)
    status = _effective_status(row["status"], row["due_date"], remaining)
    return Debt(
        id=row["id"],
        person_name=row["person_name"],
        debt_type=row["debt_type"],
        initial_amount=row["initial_amount"],
        interest_rate=float(row["interest_rate"] or 0),
        start_date=row["start_date"],
        due_date=row["due_date"],
        description=row["description"],
        status=status,
        created_at=row["created_at"],
        paid_amount=int(row["paid_amount"] or 0),
    )


def _row_to_payment(row: sqlite3.Row) -> DebtPayment:
    keys = set(row.keys())
    return DebtPayment(
        id=row["id"],
        debt_id=row["debt_id"],
        account_id=row["account_id"],
        amount=row["amount"],
        payment_date=row["payment_date"],
        transaction_id=row["transaction_id"],
        description=row["description"],
        created_at=row["created_at"],
        account_name=row["account_name"] if "account_name" in keys else None,
    )


def list_debts(*, debt_type: Optional[str] = None, include_closed: bool = True) -> list[Debt]:
    params: list = []
    conditions: list[str] = []
    if debt_type:
        if debt_type not in VALID_TYPES:
            raise ValueError("Type de dette invalide.")
        conditions.append("d.debt_type = ?")
        params.append(debt_type)
    if not include_closed:
        conditions.append("d.status NOT IN ('paid', 'cancelled')")
    where = f"WHERE {' AND '.join(conditions)}" if conditions else ""

    with db_transaction() as conn:
        rows = conn.execute(
            f"""
            SELECT d.*, COALESCE(SUM(p.amount), 0) AS paid_amount
            FROM debts d
            LEFT JOIN debt_payments p ON p.debt_id = d.id
            {where}
            GROUP BY d.id
            ORDER BY CASE WHEN d.status IN ('active','late') THEN 0 ELSE 1 END,
                     d.due_date IS NULL, d.due_date ASC, d.id DESC
            """,
            tuple(params),
        ).fetchall()
        debts = [_row_to_debt(r) for r in rows]
        # Persister le statut calculé (late/paid) si changé
        for d in debts:
            # On met à jour seulement late/paid dérivés de active
            conn.execute("UPDATE debts SET status = ? WHERE id = ? AND status != 'cancelled'", (d.status, d.id))
        return debts


def get_debt(debt_id: int) -> Debt | None:
    with db_transaction() as conn:
        row = conn.execute(
            """
            SELECT d.*, COALESCE(SUM(p.amount), 0) AS paid_amount
            FROM debts d
            LEFT JOIN debt_payments p ON p.debt_id = d.id
            WHERE d.id = ?
            GROUP BY d.id
            """,
            (debt_id,),
        ).fetchone()
        if row is None:
            return None
        debt = _row_to_debt(row)
        conn.execute("UPDATE debts SET status = ? WHERE id = ? AND status != 'cancelled'", (debt.status, debt.id))
        return debt


def create_debt(
    *,
    person_name: str,
    debt_type: str,
    initial_amount: int,
    start_date: str,
    due_date: Optional[str] = None,
    interest_rate: float = 0.0,
    description: Optional[str] = None,
    status: str = "active",
) -> int:
    person_name = require_text(person_name, "Nom", max_length=120)
    if debt_type not in VALID_TYPES:
        raise ValueError("Type de dette invalide.")
    initial_amount = require_positive_amount(int(initial_amount), "Montant initial")
    start_iso = to_iso(start_date)
    due_iso = to_iso(due_date) if due_date else None
    description = optional_text(description, max_length=1000)
    if status not in VALID_STATUSES:
        raise ValueError("Statut invalide.")
    try:
        interest_rate = float(interest_rate)
    except (TypeError, ValueError):
        raise ValueError("Taux d'intérêt invalide.")
    if interest_rate < 0:
        raise ValueError("Le taux d'intérêt ne peut pas être négatif.")

    with db_transaction() as conn:
        cur = conn.execute(
            """
            INSERT INTO debts(person_name, debt_type, initial_amount, interest_rate, start_date, due_date, description, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (person_name, debt_type, initial_amount, interest_rate, start_iso, due_iso, description, status),
        )
        return int(cur.lastrowid)


def update_debt(
    debt_id: int,
    *,
    person_name: str,
    debt_type: str,
    initial_amount: int,
    start_date: str,
    due_date: Optional[str] = None,
    interest_rate: float = 0.0,
    description: Optional[str] = None,
    status: str = "active",
) -> None:
    person_name = require_text(person_name, "Nom", max_length=120)
    if debt_type not in VALID_TYPES:
        raise ValueError("Type de dette invalide.")
    initial_amount = require_positive_amount(int(initial_amount), "Montant initial")
    start_iso = to_iso(start_date)
    due_iso = to_iso(due_date) if due_date else None
    description = optional_text(description, max_length=1000)
    if status not in VALID_STATUSES:
        raise ValueError("Statut invalide.")
    try:
        interest_rate = float(interest_rate)
    except (TypeError, ValueError):
        raise ValueError("Taux d'intérêt invalide.")
    if interest_rate < 0:
        raise ValueError("Le taux d'intérêt ne peut pas être négatif.")

    with db_transaction() as conn:
        row = conn.execute("SELECT id FROM debts WHERE id = ?", (debt_id,)).fetchone()
        if row is None:
            raise ValueError("Dette introuvable.")
        conn.execute(
            """
            UPDATE debts
            SET person_name=?, debt_type=?, initial_amount=?, interest_rate=?, start_date=?, due_date=?, description=?, status=?
            WHERE id=?
            """,
            (person_name, debt_type, initial_amount, interest_rate, start_iso, due_iso, description, status, debt_id),
        )


def delete_debt(debt_id: int) -> None:
    with db_transaction() as conn:
        row = conn.execute("SELECT id FROM debts WHERE id = ?", (debt_id,)).fetchone()
        if row is None:
            raise ValueError("Dette introuvable.")
        pay = conn.execute("SELECT 1 FROM debt_payments WHERE debt_id = ? LIMIT 1", (debt_id,)).fetchone()
        if pay:
            raise ValueError("Impossible de supprimer une dette qui possède des remboursements.")
        conn.execute("DELETE FROM debts WHERE id = ?", (debt_id,))


def add_payment(
    *,
    debt_id: int,
    account_id: int,
    amount: int,
    payment_date: str,
    description: Optional[str] = None,
    category_id: Optional[int] = None,
) -> int:
    """Enregistre un remboursement et crée la transaction financière liée."""
    amount = require_positive_amount(int(amount), "Montant")
    payment_iso = to_iso(payment_date)
    description = optional_text(description, max_length=500)

    with db_transaction() as conn:
        row = conn.execute(
            """
            SELECT d.*, COALESCE(SUM(p.amount), 0) AS paid_amount
            FROM debts d
            LEFT JOIN debt_payments p ON p.debt_id = d.id
            WHERE d.id = ?
            GROUP BY d.id
            """,
            (debt_id,),
        ).fetchone()
        if row is None:
            raise ValueError("Dette introuvable.")
        if row["status"] == "cancelled":
            raise ValueError("Cette dette est annulée.")

        remaining = int(row["initial_amount"]) - int(row["paid_amount"] or 0)
        if amount > remaining:
            from services.settings_service import get_currency

            raise ValueError(f"Le montant dépasse le solde restant ({remaining} {get_currency()}).")

        tx_type = "expense" if row["debt_type"] == "payable" else "income"
        label = (
            f"Remboursement dette - {row['person_name']}"
            if row["debt_type"] == "payable"
            else f"Encaissement créance - {row['person_name']}"
        )
        tx_id = create_transaction(
            account_id=account_id,
            transaction_type=tx_type,
            label=label,
            amount=amount,
            transaction_date=payment_iso,
            category_id=category_id,
            description=description,
            conn=conn,
        )

        cur = conn.execute(
            """
            INSERT INTO debt_payments(debt_id, account_id, amount, payment_date, transaction_id, description)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (debt_id, account_id, amount, payment_iso, tx_id, description),
        )
        payment_id = int(cur.lastrowid)

        new_paid = int(row["paid_amount"] or 0) + amount
        new_remaining = int(row["initial_amount"]) - new_paid
        new_status = _effective_status("active", row["due_date"], new_remaining)
        conn.execute("UPDATE debts SET status = ? WHERE id = ?", (new_status, debt_id))
        return payment_id


def list_payments(debt_id: int) -> list[DebtPayment]:
    with db_transaction() as conn:
        rows = conn.execute(
            """
            SELECT p.*, a.name AS account_name
            FROM debt_payments p
            JOIN accounts a ON a.id = p.account_id
            WHERE p.debt_id = ?
            ORDER BY p.payment_date DESC, p.id DESC
            """,
            (debt_id,),
        ).fetchall()
        return [_row_to_payment(r) for r in rows]
