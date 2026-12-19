"""Tests du module dettes/créances (étape 5/6)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import config
import database.connection as db_connection
from database.connection import init_db
from database.migrations import apply_migrations
from services import account_service, debt_service, transaction_service


class DebtTestCase(unittest.TestCase):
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
        self.account_id = account_service.create_account(name="Cash", account_type="cash", initial_balance=100000)

    def tearDown(self) -> None:
        config.DB_PATH = self._old_db_path
        db_connection.DB_PATH = self._old_conn_db_path
        self.tmp.cleanup()

    def test_payment_creates_transaction_and_updates_remaining(self) -> None:
        debt_id = debt_service.create_debt(
            person_name="Ali",
            debt_type="payable",
            initial_amount=50000,
            start_date="2026-01-01",
            due_date="2026-12-31",
        )
        debt_service.add_payment(debt_id=debt_id, account_id=self.account_id, amount=20000, payment_date="2026-02-01")
        debt = debt_service.get_debt(debt_id)
        self.assertEqual(debt.paid_amount, 20000)
        self.assertEqual(debt.remaining_amount, 30000)
        self.assertEqual(debt.status, "active")

        txs = transaction_service.list_transactions()
        self.assertEqual(len(txs), 1)
        self.assertEqual(txs[0].transaction_type, "expense")
        self.assertEqual(txs[0].amount, 20000)

    def test_full_payment_marks_paid(self) -> None:
        debt_id = debt_service.create_debt(
            person_name="Mina",
            debt_type="receivable",
            initial_amount=10000,
            start_date="2026-01-01",
        )
        debt_service.add_payment(debt_id=debt_id, account_id=self.account_id, amount=10000, payment_date="2026-01-15")
        debt = debt_service.get_debt(debt_id)
        self.assertEqual(debt.remaining_amount, 0)
        self.assertEqual(debt.status, "paid")
        txs = transaction_service.list_transactions()
        self.assertEqual(txs[0].transaction_type, "income")

    def test_overpayment_refused(self) -> None:
        debt_id = debt_service.create_debt(person_name="X", debt_type="payable", initial_amount=1000, start_date="2026-01-01")
        with self.assertRaises(ValueError):
            debt_service.add_payment(debt_id=debt_id, account_id=self.account_id, amount=2000, payment_date="2026-01-02")

    def test_late_status_detected(self) -> None:
        debt_id = debt_service.create_debt(
            person_name="Late",
            debt_type="payable",
            initial_amount=5000,
            start_date="2020-01-01",
            due_date="2020-02-01",
        )
        debt = debt_service.get_debt(debt_id)
        self.assertEqual(debt.status, "late")


if __name__ == "__main__":
    unittest.main()
