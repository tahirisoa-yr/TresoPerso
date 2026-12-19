"""Tests du module épargne (étape 4)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import config
import database.connection as db_connection
from database.connection import init_db
from database.migrations import apply_migrations
from services import account_service, savings_service, transaction_service


class SavingsTestCase(unittest.TestCase):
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

        self.cash = account_service.create_account(name="Cash", account_type="cash", initial_balance=200000)
        self.savings_account = account_service.create_account(name="Epargne Banque", account_type="savings", initial_balance=0)

    def tearDown(self) -> None:
        config.DB_PATH = self._old_db_path
        db_connection.DB_PATH = self._old_conn_db_path
        self.tmp.cleanup()

    def test_deposit_and_withdraw_update_goal(self) -> None:
        goal_id = savings_service.create_goal(
            name="Voyage",
            target_amount=100000,
            start_date="2026-01-01",
            account_id=self.savings_account,
        )
        savings_service.add_movement(goal_id=goal_id, movement_type="deposit", amount=30000, movement_date="2026-01-02", account_id=self.cash)
        goal = savings_service.get_goal(goal_id)
        self.assertEqual(goal.current_amount, 30000)
        self.assertEqual(goal.remaining_amount, 70000)

        savings_service.add_movement(goal_id=goal_id, movement_type="withdraw", amount=10000, movement_date="2026-01-03", account_id=self.cash)
        goal = savings_service.get_goal(goal_id)
        self.assertEqual(goal.current_amount, 20000)

    def test_withdraw_over_amount_is_refused(self) -> None:
        goal_id = savings_service.create_goal(name="Test", target_amount=50000, start_date="2026-01-01")
        with self.assertRaises(ValueError):
            savings_service.add_movement(goal_id=goal_id, movement_type="withdraw", amount=1000, movement_date="2026-01-01")

    def test_deposit_creates_internal_transfer_not_expense(self) -> None:
        goal_id = savings_service.create_goal(
            name="Maison",
            target_amount=500000,
            start_date="2026-01-01",
            account_id=self.savings_account,
        )
        savings_service.add_movement(goal_id=goal_id, movement_type="deposit", amount=50000, movement_date="2026-01-10", account_id=self.cash)

        txs = transaction_service.list_transactions()
        self.assertEqual(len(txs), 2)
        types = sorted(t.transaction_type for t in txs)
        self.assertEqual(types, ["transfer_credit", "transfer_debit"])
        # aucun revenu/dépense
        self.assertTrue(all(t.transaction_type.startswith("transfer_") for t in txs))

        # soldes réels des comptes
        self.assertEqual(transaction_service.compute_account_balance(self.cash), 150000)
        self.assertEqual(transaction_service.compute_account_balance(self.savings_account), 50000)

    def test_goal_completed_when_target_reached(self) -> None:
        goal_id = savings_service.create_goal(name="PC", target_amount=10000, start_date="2026-01-01")
        savings_service.add_movement(goal_id=goal_id, movement_type="deposit", amount=10000, movement_date="2026-01-02")
        goal = savings_service.get_goal(goal_id)
        self.assertEqual(goal.status, "completed")
        self.assertEqual(goal.progress_percent, 100.0)


if __name__ == "__main__":
    unittest.main()
