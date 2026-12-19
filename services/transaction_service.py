"""Service central des transactions financières.

Règles clés:
- Toute opération financière est enregistrée dans `transactions`.
- Le solde d'un compte est calculé (solde initial + transactions), jamais stocké directement.
- Un transfert crée 2 mouvements liés (débit/crédit) partageant le même transfer_group_id.
- Les opérations sont atomiques (COMMIT/ROLLBACK).
"""

from __future__ import annotations

import sqlite3
import uuid
from typing import Any, Optional

from database.connection import db_transaction, get_connection
from models.transaction import Transaction
from utils.date_utils import to_iso
from utils.validators import optional_text, require_positive_amount, require_text

INCOME_LIKE = ("income", "transfer_credit")
EXPENSE_LIKE = ("expense", "transfer_debit")


def _row_to_transaction(row: sqlite3.Row) -> Transaction:
    keys = set(row.keys())
    return Transaction(
        id=row["id"],
        account_id=row["account_id"],
        category_id=row["category_id"],
        transaction_type=row["transaction_type"],
        label=row["label"],
        amount=row["amount"],
        transaction_date=row["transaction_date"],
        description=row["description"],
        transfer_group_id=row["transfer_group_id"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
        recurring_operation_id=row["recurring_operation_id"] if "recurring_operation_id" in keys else None,
        scheduled_date=row["scheduled_date"] if "scheduled_date" in keys else None,
        account_name=row["account_name"] if "account_name" in keys else None,
        category_name=row["category_name"] if "category_name" in keys else None,
    )


def _fetch_one(conn: sqlite3.Connection, query: str, params: tuple = ()) -> sqlite3.Row | None:
    return conn.execute(query, params).fetchone()


def _ensure_account_exists(conn: sqlite3.Connection, account_id: int) -> sqlite3.Row:
    row = _fetch_one(conn, "SELECT id, name, is_active FROM accounts WHERE id = ?", (account_id,))
    if row is None:
        raise ValueError("Compte introuvable.")
    return row


def _ensure_category_compatible(
    conn: sqlite3.Connection, category_id: Optional[int], transaction_type: str
) -> None:
    if category_id is None:
        return
    row = _fetch_one(conn, "SELECT id, category_type FROM categories WHERE id = ?", (category_id,))
    if row is None:
        raise ValueError("Catégorie introuvable.")
    if transaction_type in {"income", "expense"}:
        if row["category_type"] != transaction_type:
            raise ValueError("La catégorie ne correspond pas au type d'opération.")
    # Pour les transferts, la catégorie doit rester vide (règle métier).


def compute_account_balance(account_id: int, conn: sqlite3.Connection | None = None) -> int:
    """Calcule le solde courant d'un compte (source de vérité)."""
    owns_conn = conn is None
    conn = conn or get_connection()
    try:
        row = _fetch_one(
            conn,
            """
            SELECT
                a.initial_balance
                + COALESCE(SUM(
                    CASE
                        WHEN t.transaction_type IN ('income', 'transfer_credit') THEN t.amount
                        WHEN t.transaction_type IN ('expense', 'transfer_debit') THEN -t.amount
                        ELSE 0
                    END
                ), 0) AS balance
            FROM accounts a
            LEFT JOIN transactions t ON t.account_id = a.id
            WHERE a.id = ?
            GROUP BY a.id
            """,
            (account_id,),
        )
        if row is None:
            raise ValueError("Compte introuvable.")
        return int(row["balance"])
    finally:
        if owns_conn:
            conn.close()


def compute_balances(account_ids: list[int] | None = None) -> dict[int, int]:
    """Calcule les soldes pour tous les comptes (ou une liste)."""
    with db_transaction() as conn:
        params: tuple = ()
        where = ""
        if account_ids:
            placeholders = ",".join("?" for _ in account_ids)
            where = f"WHERE a.id IN ({placeholders})"
            params = tuple(account_ids)
        rows = conn.execute(
            f"""
            SELECT
                a.id,
                a.initial_balance
                + COALESCE(SUM(
                    CASE
                        WHEN t.transaction_type IN ('income', 'transfer_credit') THEN t.amount
                        WHEN t.transaction_type IN ('expense', 'transfer_debit') THEN -t.amount
                        ELSE 0
                    END
                ), 0) AS balance
            FROM accounts a
            LEFT JOIN transactions t ON t.account_id = a.id
            {where}
            GROUP BY a.id
            """,
            params,
        ).fetchall()
        return {int(r["id"]): int(r["balance"]) for r in rows}


def get_transaction(transaction_id: int) -> Transaction | None:
    with db_transaction() as conn:
        row = _fetch_one(
            conn,
            """
            SELECT t.*, a.name AS account_name, c.name AS category_name
            FROM transactions t
            JOIN accounts a ON a.id = t.account_id
            LEFT JOIN categories c ON c.id = t.category_id
            WHERE t.id = ?
            """,
            (transaction_id,),
        )
        return _row_to_transaction(row) if row else None


def list_transactions(
    *,
    account_id: Optional[int] = None,
    category_id: Optional[int] = None,
    transaction_type: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    search: Optional[str] = None,
    limit: Optional[int] = None,
) -> list[Transaction]:
    conditions: list[str] = []
    params: list[Any] = []

    if account_id is not None:
        conditions.append("t.account_id = ?")
        params.append(account_id)
    if category_id is not None:
        conditions.append("t.category_id = ?")
        params.append(category_id)
    if transaction_type:
        conditions.append("t.transaction_type = ?")
        params.append(transaction_type)
    if date_from:
        conditions.append("t.transaction_date >= ?")
        params.append(to_iso(date_from))
    if date_to:
        conditions.append("t.transaction_date <= ?")
        params.append(to_iso(date_to))
    if search:
        conditions.append("(t.label LIKE ? OR COALESCE(t.description, '') LIKE ?)")
        like = f"%{search.strip()}%"
        params.extend([like, like])

    where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    limit_sql = f"LIMIT {int(limit)}" if limit else ""

    with db_transaction() as conn:
        rows = conn.execute(
            f"""
            SELECT t.*, a.name AS account_name, c.name AS category_name
            FROM transactions t
            JOIN accounts a ON a.id = t.account_id
            LEFT JOIN categories c ON c.id = t.category_id
            {where}
            ORDER BY t.transaction_date DESC, t.id DESC
            {limit_sql}
            """,
            tuple(params),
        ).fetchall()
        return [_row_to_transaction(r) for r in rows]


def create_transaction(
    *,
    account_id: int,
    transaction_type: str,
    label: str,
    amount: int,
    transaction_date: str,
    category_id: Optional[int] = None,
    description: Optional[str] = None,
    transfer_group_id: Optional[str] = None,
    recurring_operation_id: Optional[int] = None,
    scheduled_date: Optional[str] = None,
    conn: sqlite3.Connection | None = None,
) -> int:
    """Crée une transaction financière. Utilise une connexion fournie ou ouvre une transaction."""
    if transaction_type not in {"income", "expense", "transfer_debit", "transfer_credit"}:
        raise ValueError("Type de transaction invalide.")
    label = require_text(label, "Libellé", max_length=200)
    amount = require_positive_amount(int(amount), "Montant")
    iso_date = to_iso(transaction_date)
    description = optional_text(description, max_length=1000)
    scheduled_iso = to_iso(scheduled_date) if scheduled_date else None

    owns_conn = conn is None
    conn = conn or get_connection()
    try:
        _ensure_account_exists(conn, account_id)
        if transaction_type in {"transfer_debit", "transfer_credit"}:
            if category_id is not None:
                raise ValueError("Un transfert ne doit pas avoir de catégorie.")
        else:
            _ensure_category_compatible(conn, category_id, transaction_type)

        cur = conn.execute(
            """
            INSERT INTO transactions(
                account_id, category_id, transaction_type, label, amount,
                transaction_date, description, transfer_group_id,
                recurring_operation_id, scheduled_date
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                account_id,
                category_id,
                transaction_type,
                label,
                amount,
                iso_date,
                description,
                transfer_group_id,
                recurring_operation_id,
                scheduled_iso,
            ),
        )
        tx_id = int(cur.lastrowid)
        if owns_conn:
            conn.commit()
        return tx_id
    except Exception:
        if owns_conn:
            conn.rollback()
        raise
    finally:
        if owns_conn:
            conn.close()


def create_transfer(
    *,
    source_account_id: int,
    dest_account_id: int,
    amount: int,
    transaction_date: str,
    label: str = "Transfert",
    description: Optional[str] = None,
    conn: sqlite3.Connection | None = None,
) -> str:
    """Crée un transfert (débit + crédit) de manière atomique.

    Retourne le transfer_group_id.
    """
    if source_account_id == dest_account_id:
        raise ValueError("Les comptes source et destination doivent être différents.")
    amount = require_positive_amount(int(amount), "Montant")
    label = require_text(label, "Libellé", max_length=200)
    iso_date = to_iso(transaction_date)
    description = optional_text(description, max_length=1000)
    group_id = str(uuid.uuid4())

    def _do(c: sqlite3.Connection) -> None:
        _ensure_account_exists(c, source_account_id)
        _ensure_account_exists(c, dest_account_id)
        create_transaction(
            account_id=source_account_id,
            transaction_type="transfer_debit",
            label=label,
            amount=amount,
            transaction_date=iso_date,
            category_id=None,
            description=description,
            transfer_group_id=group_id,
            conn=c,
        )
        create_transaction(
            account_id=dest_account_id,
            transaction_type="transfer_credit",
            label=label,
            amount=amount,
            transaction_date=iso_date,
            category_id=None,
            description=description,
            transfer_group_id=group_id,
            conn=c,
        )

    if conn is None:
        with db_transaction() as c:
            _do(c)
    else:
        _do(conn)

    return group_id


def delete_transaction(transaction_id: int) -> None:
    """Supprime une transaction. Si c'est un transfert, supprime le couple lié."""
    with db_transaction() as conn:
        row = _fetch_one(
            conn,
            "SELECT id, transfer_group_id FROM transactions WHERE id = ?",
            (transaction_id,),
        )
        if row is None:
            raise ValueError("Transaction introuvable.")

        group_id = row["transfer_group_id"]
        if group_id:
            ids_rows = conn.execute(
                "SELECT id FROM transactions WHERE transfer_group_id = ?",
                (group_id,),
            ).fetchall()
            ids = [int(r["id"]) for r in ids_rows]
        else:
            ids = [int(row["id"])]

        # Empêcher la suppression si un remboursement de dette référence la transaction.
        placeholders = ",".join("?" for _ in ids)
        linked = _fetch_one(
            conn,
            f"SELECT id FROM debt_payments WHERE transaction_id IN ({placeholders}) LIMIT 1",
            tuple(ids),
        )
        if linked is not None:
            raise ValueError(
                "Impossible de supprimer cette transaction car elle est liée à un remboursement de dette."
            )

        if group_id:
            conn.execute("DELETE FROM transactions WHERE transfer_group_id = ?", (group_id,))
        else:
            conn.execute("DELETE FROM transactions WHERE id = ?", (transaction_id,))


def update_transaction(
    transaction_id: int,
    *,
    account_id: int,
    transaction_type: str,
    label: str,
    amount: int,
    transaction_date: str,
    category_id: Optional[int] = None,
    description: Optional[str] = None,
) -> None:
    """Met à jour une transaction simple (non transfert).

    Les transferts doivent être modifiés via une logique dédiée (à venir) pour préserver la cohérence du couple.
    """
    if transaction_type not in {"income", "expense"}:
        raise ValueError("Seules les transactions de revenu/dépense peuvent être modifiées ici.")
    label = require_text(label, "Libellé", max_length=200)
    amount = require_positive_amount(int(amount), "Montant")
    iso_date = to_iso(transaction_date)
    description = optional_text(description, max_length=1000)

    with db_transaction() as conn:
        existing = _fetch_one(
            conn,
            "SELECT id, transfer_group_id FROM transactions WHERE id = ?",
            (transaction_id,),
        )
        if existing is None:
            raise ValueError("Transaction introuvable.")
        if existing["transfer_group_id"]:
            raise ValueError(
                "La modification d'un transfert lié n'est pas disponible ici. Supprimez puis recréez le transfert."
            )

        _ensure_account_exists(conn, account_id)
        _ensure_category_compatible(conn, category_id, transaction_type)

        conn.execute(
            """
            UPDATE transactions
            SET account_id = ?, category_id = ?, transaction_type = ?, label = ?,
                amount = ?, transaction_date = ?, description = ?,
                updated_at = datetime('now', 'localtime')
            WHERE id = ?
            """,
            (
                account_id,
                category_id,
                transaction_type,
                label,
                amount,
                iso_date,
                description,
                transaction_id,
            ),
        )
