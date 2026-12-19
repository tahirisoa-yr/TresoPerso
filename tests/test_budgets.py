"""Tests du module budgets (étape 7)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import config
import database.connection as db_connection
from database.connection import init_db
from database.migrations import apply_migrations
from services import account_service, budget_service, category_service, transaction_service


class BudgetTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "test.db"
        self._old_db_path = config.DB_PATH
        self._old_conn_db_path = db_connection.DB_PATH
        config.DB_PATH = self.db_path
        db_connection.DB_PATH = self.db_path
        init_db(self.db_path)
        conn = db_connection.get_connection(self.db_path)
        try:
            apply_migrations(conn)
            conn.commit()
        finally:
            conn.close()
        self.account = account_service.create_account(name="Cash", account_type="cash", initial_balance=100000)
        self.food = category_service.create_category(name="Alimentation", category_type="expense")
        self.transport = category_service.create_category(name="Transport", category_type="expense")

    def tearDown(self) -> None:
        config.DB_PATH = self._old_db_path
        db_connection.DB_PATH = self._old_conn_db_path
        self.tmp.cleanup()

    def test_category_budget_spent_and_remaining(self) -> None:
        budget_service.create_budget(category_id=self.food, amount=50000, month=1, year=2026)
        transaction_service.create_transaction(account_id=self.account, transaction_type="expense", label="Courses", amount=15000, transaction_date="2026-01-10", category_id=self.food)
        transaction_service.create_transaction(account_id=self.account, transaction_type="expense", label="Taxi", amount=5000, transaction_date="2026-01-12", category_id=self.transport)
        budgets = budget_service.list_budgets(month=1, year=2026)
        self.assertEqual(len(budgets), 1)
        b = budgets[0]
        self.assertEqual(b.spent_amount, 15000)
        self.assertEqual(b.remaining_amount, 35000)
        self.assertFalse(b.is_exceeded)

    def test_global_budget_counts_all_expenses(self) -> None:
        budget_service.create_budget(category_id=None, amount=30000, month=2, year=2026)
        transaction_service.create_transaction(account_id=self.account, transaction_type="expense", label="A", amount=10000, transaction_date="2026-02-01", category_id=self.food)
        transaction_service.create_transaction(account_id=self.account, transaction_type="expense", label="B", amount=25000, transaction_date="2026-02-02", category_id=self.transport)
        b = budget_service.list_budgets(month=2, year=2026)[0]
        self.assertEqual(b.spent_amount, 35000)
        self.assertTrue(b.is_exceeded)

    def test_transfers_not_counted_as_expense(self) -> None:
        other = account_service.create_account(name="Bank", account_type="bank", initial_balance=0)
        budget_service.create_budget(category_id=None, amount=10000, month=3, year=2026)
        transaction_service.create_transfer(source_account_id=self.account, dest_account_id=other, amount=9000, transaction_date="2026-03-01")
        b = budget_service.list_budgets(month=3, year=2026)[0]
        self.assertEqual(b.spent_amount, 0)


if __name__ == "__main__":
    unittest.main()
