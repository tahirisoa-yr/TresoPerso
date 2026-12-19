"""Service de gestion de l'épargne."""

from __future__ import annotations

import sqlite3
from typing import Optional

from database.connection import db_transaction
from models.saving import SavingsGoal, SavingsMovement
from services.transaction_service import create_transfer
from utils.date_utils import to_iso
from utils.validators import optional_text, require_positive_amount, require_text

VALID_STATUSES = {"active", "completed", "cancelled"}


def _row_to_goal(row: sqlite3.Row) -> SavingsGoal:
    keys = set(row.keys())
    return SavingsGoal(
        id=row["id"],
        name=row["name"],
        target_amount=row["target_amount"],
        current_amount=row["current_amount"],
        account_id=row["account_id"],
        start_date=row["start_date"],
        deadline=row["deadline"],
        description=row["description"],
        status=row["status"],
        created_at=row["created_at"],
        account_name=row["account_name"] if "account_name" in keys else None,
    )


def _row_to_movement(row: sqlite3.Row) -> SavingsMovement:
    keys = set(row.keys())
    return SavingsMovement(
        id=row["id"],
        goal_id=row["goal_id"],
        movement_type=row["movement_type"],
        amount=row["amount"],
        movement_date=row["movement_date"],
        account_id=row["account_id"],
        transfer_group_id=row["transfer_group_id"],
        note=row["note"],
        created_at=row["created_at"],
        account_name=row["account_name"] if "account_name" in keys else None,
    )


def list_goals(*, include_done: bool = True) -> list[SavingsGoal]:
    with db_transaction() as conn:
        where = "" if include_done else "WHERE g.status = 'active'"
        rows = conn.execute(
            f"""
            SELECT g.*, a.name AS account_name
            FROM savings_goals g
            LEFT JOIN accounts a ON a.id = g.account_id
            {where}
            ORDER BY CASE g.status WHEN 'active' THEN 0 WHEN 'completed' THEN 1 ELSE 2 END,
                     g.deadline IS NULL, g.deadline ASC, g.name COLLATE NOCASE
            """
        ).fetchall()
        return [_row_to_goal(r) for r in rows]


def get_goal(goal_id: int) -> SavingsGoal | None:
    with db_transaction() as conn:
        row = conn.execute(
            """
            SELECT g.*, a.name AS account_name
            FROM savings_goals g
            LEFT JOIN accounts a ON a.id = g.account_id
            WHERE g.id = ?
            """,
            (goal_id,),
        ).fetchone()
        return _row_to_goal(row) if row else None


def create_goal(
    *,
    name: str,
    target_amount: int,
    start_date: str,
    account_id: Optional[int] = None,
    deadline: Optional[str] = None,
    description: Optional[str] = None,
    status: str = "active",
) -> int:
    name = require_text(name, "Nom de l'objectif", max_length=120)
    target_amount = require_positive_amount(int(target_amount), "Montant cible")
    start_iso = to_iso(start_date)
    deadline_iso = to_iso(deadline) if deadline else None
    description = optional_text(description, max_length=1000)
    if status not in VALID_STATUSES:
        raise ValueError("Statut invalide.")

    with db_transaction() as conn:
        if account_id is not None:
            acc = conn.execute("SELECT id FROM accounts WHERE id = ?", (account_id,)).fetchone()
            if acc is None:
                raise ValueError("Compte associé introuvable.")
        cur = conn.execute(
            """
            INSERT INTO savings_goals(name, target_amount, current_amount, account_id, start_date, deadline, description, status)
            VALUES (?, ?, 0, ?, ?, ?, ?, ?)
            """,
            (name, target_amount, account_id, start_iso, deadline_iso, description, status),
        )
        return int(cur.lastrowid)


def update_goal(
    goal_id: int,
    *,
    name: str,
    target_amount: int,
    start_date: str,
    account_id: Optional[int] = None,
    deadline: Optional[str] = None,
    description: Optional[str] = None,
    status: str = "active",
) -> None:
    name = require_text(name, "Nom de l'objectif", max_length=120)
    target_amount = require_positive_amount(int(target_amount), "Montant cible")
    start_iso = to_iso(start_date)
    deadline_iso = to_iso(deadline) if deadline else None
    description = optional_text(description, max_length=1000)
    if status not in VALID_STATUSES:
        raise ValueError("Statut invalide.")

    with db_transaction() as conn:
        row = conn.execute("SELECT id FROM savings_goals WHERE id = ?", (goal_id,)).fetchone()
        if row is None:
            raise ValueError("Objectif introuvable.")
        if account_id is not None:
            acc = conn.execute("SELECT id FROM accounts WHERE id = ?", (account_id,)).fetchone()
            if acc is None:
                raise ValueError("Compte associé introuvable.")
        conn.execute(
            """
            UPDATE savings_goals
            SET name=?, target_amount=?, account_id=?, start_date=?, deadline=?, description=?, status=?
            WHERE id=?
            """,
            (name, target_amount, account_id, start_iso, deadline_iso, description, status, goal_id),
        )


def delete_goal(goal_id: int) -> None:
    with db_transaction() as conn:
        row = conn.execute("SELECT id FROM savings_goals WHERE id = ?", (goal_id,)).fetchone()
        if row is None:
            raise ValueError("Objectif introuvable.")
        conn.execute("DELETE FROM savings_goals WHERE id = ?", (goal_id,))


def add_movement(
    *,
    goal_id: int,
    movement_type: str,
    amount: int,
    movement_date: str,
    account_id: Optional[int] = None,
    note: Optional[str] = None,
) -> int:
    """Ajoute un dépôt/retrait d'épargne.

    Si l'objectif est lié à un compte épargne et qu'un compte externe est fourni,
    un transfert interne (débit/crédit) est créé (pas une dépense).
    """
    if movement_type not in {"deposit", "withdraw"}:
        raise ValueError("Type de mouvement invalide.")
    amount = require_positive_amount(int(amount), "Montant")
    movement_iso = to_iso(movement_date)
    note = optional_text(note, max_length=500)

    with db_transaction() as conn:
        goal_row = conn.execute(
            "SELECT id, name, account_id, current_amount, target_amount, status FROM savings_goals WHERE id = ?",
            (goal_id,),
        ).fetchone()
        if goal_row is None:
            raise ValueError("Objectif introuvable.")
        if goal_row["status"] not in {"active", "completed"}:
            raise ValueError("L'objectif n'est pas actif.")

        transfer_group_id = None
        goal_account_id = goal_row["account_id"]
        if goal_account_id and account_id:
            if goal_account_id == account_id:
                raise ValueError("Le compte source/destination doit être différent du compte d'épargne.")
            if movement_type == "deposit":
                transfer_group_id = create_transfer(
                    source_account_id=account_id,
                    dest_account_id=goal_account_id,
                    amount=amount,
                    transaction_date=movement_iso,
                    label=f"Épargne - {goal_row['name']}",
                    description=note,
                    conn=conn,
                )
            else:
                transfer_group_id = create_transfer(
                    source_account_id=goal_account_id,
                    dest_account_id=account_id,
                    amount=amount,
                    transaction_date=movement_iso,
                    label=f"Retrait épargne - {goal_row['name']}",
                    description=note,
                    conn=conn,
                )
        elif account_id and not goal_account_id:
            raise ValueError("Associez un compte d'épargne à l'objectif pour enregistrer un transfert réel.")

        new_amount = int(goal_row["current_amount"]) + (amount if movement_type == "deposit" else -amount)
        if new_amount < 0:
            raise ValueError("Le retrait dépasse le montant épargné.")

        conn.execute(
            """
            INSERT INTO savings_movements(goal_id, movement_type, amount, movement_date, account_id, transfer_group_id, note)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (goal_id, movement_type, amount, movement_iso, account_id, transfer_group_id, note),
        )
        movement_id = int(conn.execute("SELECT last_insert_rowid()").fetchone()[0])

        target = int(goal_row["target_amount"])
        new_status = "completed" if new_amount >= target else "active"
        conn.execute(
            "UPDATE savings_goals SET current_amount = ?, status = ? WHERE id = ?",
            (new_amount, new_status, goal_id),
        )
        return movement_id


def list_movements(goal_id: int) -> list[SavingsMovement]:
    with db_transaction() as conn:
        rows = conn.execute(
            """
            SELECT m.*, a.name AS account_name
            FROM savings_movements m
            LEFT JOIN accounts a ON a.id = m.account_id
            WHERE m.goal_id = ?
            ORDER BY m.movement_date DESC, m.id DESC
            """,
            (goal_id,),
        ).fetchall()
        return [_row_to_movement(r) for r in rows]
