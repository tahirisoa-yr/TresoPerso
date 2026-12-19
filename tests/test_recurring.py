"""Tests des opérations récurrentes (étape 3)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import config
import database.connection as db_connection
from database.connection import init_db
from database.migrations import apply_migrations
from services import account_service, category_service, recurring_service, transaction_service


class RecurringTestCase(unittest.TestCase):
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

        self.account_id = account_service.create_account(name="Cash", account_type="cash", initial_balance=0)
        self.income_cat = category_service.create_category(name="Salaire", category_type="income")
        self.expense_cat = category_service.create_category(name="Loyer", category_type="expense")

    def tearDown(self) -> None:
        config.DB_PATH = self._old_db_path
        db_connection.DB_PATH = self._old_conn_db_path
        self.tmp.cleanup()

    def test_generate_creates_due_transactions_and_advances_next_date(self) -> None:
        rec_id = recurring_service.create_recurring(
            label="Salaire",
            operation_type="income",
            account_id=self.account_id,
            amount=300000,
            frequency="monthly",
            start_date="2026-01-01",
            next_due_date="2026-01-01",
            category_id=self.income_cat,
        )

        result = recurring_service.generate_due_operations(until_date="2026-01-01")
        self.assertEqual(result["created"], 1)

        txs = transaction_service.list_transactions()
        self.assertEqual(len(txs), 1)
        self.assertEqual(txs[0].amount, 300000)
        self.assertEqual(txs[0].transaction_type, "income")
        self.assertEqual(txs[0].recurring_operation_id, rec_id)
        self.assertEqual(txs[0].scheduled_date, "2026-01-01")

        rec = recurring_service.get_recurring(rec_id)
        self.assertEqual(rec.next_due_date, "2026-02-01")

    def test_generation_is_idempotent_no_duplicates(self) -> None:
        recurring_service.create_recurring(
            label="Loyer",
            operation_type="expense",
            account_id=self.account_id,
            amount=150000,
            frequency="monthly",
            start_date="2026-01-05",
            next_due_date="2026-01-05",
            category_id=self.expense_cat,
        )

        first = recurring_service.generate_due_operations(until_date="2026-01-05")
        second = recurring_service.generate_due_operations(until_date="2026-01-05")
        self.assertEqual(first["created"], 1)
        self.assertEqual(second["created"], 0)

        txs = transaction_service.list_transactions()
        self.assertEqual(len(txs), 1)

    def test_generate_multiple_overdue_occurrences(self) -> None:
        recurring_service.create_recurring(
            label="Abonnement",
            operation_type="expense",
            account_id=self.account_id,
            amount=10000,
            frequency="monthly",
            start_date="2026-01-01",
            next_due_date="2026-01-01",
            category_id=self.expense_cat,
        )

        result = recurring_service.generate_due_operations(until_date="2026-03-01")
        self.assertEqual(result["created"], 3)  # Jan, Feb, Mar
        txs = transaction_service.list_transactions()
        self.assertEqual(len(txs), 3)
        dates = sorted(t.scheduled_date for t in txs)
        self.assertEqual(dates, ["2026-01-01", "2026-02-01", "2026-03-01"])

    def test_next_date_calculation_weekly(self) -> None:
        from datetime import date
        self.assertEqual(recurring_service.add_interval(date(2026, 1, 1), "weekly").isoformat(), "2026-01-08")

    def test_inactive_or_future_not_generated(self) -> None:
        recurring_service.create_recurring(
            label="Futur",
            operation_type="income",
            account_id=self.account_id,
            amount=1000,
            frequency="monthly",
            start_date="2026-05-01",
            next_due_date="2026-05-01",
            category_id=self.income_cat,
        )
        result = recurring_service.generate_due_operations(until_date="2026-04-01")
        self.assertEqual(result["created"], 0)


if __name__ == "__main__":
    unittest.main()
