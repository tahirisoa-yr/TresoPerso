"""Tests de base pour l'initialisation de la base de données."""

from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path

from database.connection import get_connection, init_db
from database.migrations import apply_migrations, current_version


class DatabaseInitTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "test.db"

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_init_db_creates_tables(self) -> None:
        init_db(self.db_path)
        conn = get_connection(self.db_path)
        try:
            tables = {
                row["name"]
                for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            }
        finally:
            conn.close()

        expected = {
            "accounts",
            "categories",
            "transactions",
            "recurring_operations",
            "savings_goals",
            "debts",
            "debt_payments",
            "budgets",
            "settings",
        }
        self.assertTrue(expected.issubset(tables))

    def test_foreign_keys_enabled(self) -> None:
        init_db(self.db_path)
        conn = get_connection(self.db_path)
        try:
            value = conn.execute("PRAGMA foreign_keys").fetchone()[0]
        finally:
            conn.close()
        self.assertEqual(value, 1)

    def test_migrations_are_idempotent(self) -> None:
        init_db(self.db_path)
        conn = get_connection(self.db_path)
        try:
            apply_migrations(conn)
            conn.commit()
            v1 = current_version(conn)
            apply_migrations(conn)
            conn.commit()
            v2 = current_version(conn)
        finally:
            conn.close()
        self.assertEqual(v1, v2)

    def test_amount_must_be_positive_in_transactions(self) -> None:
        init_db(self.db_path)
        conn = get_connection(self.db_path)
        try:
            conn.execute(
                "INSERT INTO accounts(name, account_type, initial_balance) VALUES ('Cash', 'cash', 0)"
            )
            conn.commit()
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    """
                    INSERT INTO transactions(account_id, transaction_type, label, amount, transaction_date)
                    VALUES (1, 'expense', 'Test', 0, '2026-01-01')
                    """
                )
        finally:
            conn.close()


if __name__ == "__main__":
    unittest.main()
