"""Service de gestion des comptes."""

from __future__ import annotations

import sqlite3
from typing import Optional

from database.connection import db_transaction
from models.account import Account
from services.transaction_service import compute_balances
from utils.validators import optional_text, require_text

VALID_ACCOUNT_TYPES = {"bank", "mobile_money", "cash", "savings"}


def _row_to_account(row: sqlite3.Row, balance: int | None = None) -> Account:
    return Account(
        id=row["id"],
        name=row["name"],
        account_type=row["account_type"],
        provider=row["provider"],
        account_number=row["account_number"],
        initial_balance=row["initial_balance"],
        currency=row["currency"],
        is_active=bool(row["is_active"]),
        created_at=row["created_at"],
        current_balance=balance if balance is not None else int(row["initial_balance"]),
    )


def list_accounts(*, include_inactive: bool = False, with_balances: bool = True) -> list[Account]:
    with db_transaction() as conn:
        where = "" if include_inactive else "WHERE is_active = 1"
        rows = conn.execute(
            f"""
            SELECT id, name, account_type, provider, account_number, initial_balance, currency, is_active, created_at
            FROM accounts
            {where}
            ORDER BY is_active DESC, name COLLATE NOCASE ASC
            """
        ).fetchall()

    balances = compute_balances([int(r["id"]) for r in rows]) if with_balances and rows else {}
    return [_row_to_account(r, balances.get(int(r["id"]))) for r in rows]


def get_account(account_id: int, *, with_balance: bool = True) -> Account | None:
    with db_transaction() as conn:
        row = conn.execute(
            """
            SELECT id, name, account_type, provider, account_number, initial_balance, currency, is_active, created_at
            FROM accounts WHERE id = ?
            """,
            (account_id,),
        ).fetchone()
    if row is None:
        return None
    balance = compute_balances([account_id]).get(account_id) if with_balance else None
    return _row_to_account(row, balance)


def create_account(
    *,
    name: str,
    account_type: str,
    provider: Optional[str] = None,
    account_number: Optional[str] = None,
    initial_balance: int = 0,
    currency: str | None = None,
    is_active: bool = True,
) -> int:
    name = require_text(name, "Nom du compte", max_length=100)
    if account_type not in VALID_ACCOUNT_TYPES:
        raise ValueError("Type de compte invalide.")
    provider = optional_text(provider, max_length=100)
    account_number = optional_text(account_number, max_length=100)
    try:
        initial_balance = int(initial_balance)
    except (TypeError, ValueError):
        raise ValueError("Le solde initial doit être un nombre entier (découvert autorisé).")
    if not currency:
        from services.settings_service import get_currency

        currency = get_currency()
    currency = require_text(currency, "Devise", max_length=10).upper()

    with db_transaction() as conn:
        exists = conn.execute(
            "SELECT id FROM accounts WHERE lower(name) = lower(?)",
            (name,),
        ).fetchone()
        if exists:
            raise ValueError("Un compte avec ce nom existe déjà.")

        cur = conn.execute(
            """
            INSERT INTO accounts(name, account_type, provider, account_number, initial_balance, currency, is_active)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (name, account_type, provider, account_number, initial_balance, currency, int(is_active)),
        )
        return int(cur.lastrowid)


def update_account(
    account_id: int,
    *,
    name: str,
    account_type: str,
    provider: Optional[str] = None,
    account_number: Optional[str] = None,
    initial_balance: int = 0,
    currency: str | None = None,
    is_active: bool = True,
) -> None:
    name = require_text(name, "Nom du compte", max_length=100)
    if account_type not in VALID_ACCOUNT_TYPES:
        raise ValueError("Type de compte invalide.")
    provider = optional_text(provider, max_length=100)
    account_number = optional_text(account_number, max_length=100)
    try:
        initial_balance = int(initial_balance)
    except (TypeError, ValueError):
        raise ValueError("Le solde initial doit être un nombre entier (découvert autorisé).")
    if not currency:
        from services.settings_service import get_currency

        currency = get_currency()
    currency = require_text(currency, "Devise", max_length=10).upper()

    with db_transaction() as conn:
        existing = conn.execute("SELECT id FROM accounts WHERE id = ?", (account_id,)).fetchone()
        if existing is None:
            raise ValueError("Compte introuvable.")

        duplicate = conn.execute(
            "SELECT id FROM accounts WHERE lower(name) = lower(?) AND id != ?",
            (name, account_id),
        ).fetchone()
        if duplicate:
            raise ValueError("Un autre compte avec ce nom existe déjà.")

        conn.execute(
            """
            UPDATE accounts
            SET name = ?, account_type = ?, provider = ?, account_number = ?,
                initial_balance = ?, currency = ?, is_active = ?
            WHERE id = ?
            """,
            (name, account_type, provider, account_number, initial_balance, currency, int(is_active), account_id),
        )


def set_account_active(account_id: int, active: bool) -> None:
    with db_transaction() as conn:
        row = conn.execute("SELECT id FROM accounts WHERE id = ?", (account_id,)).fetchone()
        if row is None:
            raise ValueError("Compte introuvable.")
        conn.execute("UPDATE accounts SET is_active = ? WHERE id = ?", (int(active), account_id))


def delete_account(account_id: int) -> None:
    """Supprime un compte uniquement s'il n'est référencé par aucune opération."""
    with db_transaction() as conn:
        row = conn.execute("SELECT id FROM accounts WHERE id = ?", (account_id,)).fetchone()
        if row is None:
            raise ValueError("Compte introuvable.")

        refs = conn.execute(
            "SELECT 1 FROM transactions WHERE account_id = ? LIMIT 1",
            (account_id,),
        ).fetchone()
        if refs:
            raise ValueError(
                "Impossible de supprimer ce compte car des transactions y sont liées. Archivez-le plutôt."
            )

        # Vérifier aussi les références de planification/dettes/épargne
        for table, label in [
            ("recurring_operations", "opérations récurrentes"),
            ("debt_payments", "remboursements de dettes"),
            ("savings_goals", "objectifs d'épargne"),
        ]:
            ref = conn.execute(f"SELECT 1 FROM {table} WHERE account_id = ? LIMIT 1", (account_id,)).fetchone()
            if ref:
                raise ValueError(
                    f"Impossible de supprimer ce compte car il est référencé par des {label}. Archivez-le plutôt."
                )

        conn.execute("DELETE FROM accounts WHERE id = ?", (account_id,))
