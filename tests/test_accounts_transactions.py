"""Tests des services comptes/transactions (étape 2)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import config
import database.connection as db_connection
from database.connection import init_db
from database.migrations import apply_migrations
from services import account_service, category_service, transaction_service


class ServiceTestCase(unittest.TestCase):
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

    def tearDown(self) -> None:
        config.DB_PATH = self._old_db_path
        db_connection.DB_PATH = self._old_conn_db_path
        self.tmp.cleanup()


class AccountServiceTests(ServiceTestCase):
    def test_create_and_list_account_with_balance(self) -> None:
        account_id = account_service.create_account(
            name="Espèces",
            account_type="cash",
            initial_balance=10000,
            currency="MGA",
        )
        accounts = account_service.list_accounts()
        self.assertEqual(len(accounts), 1)
        self.assertEqual(accounts[0].id, account_id)
        self.assertEqual(accounts[0].current_balance, 10000)

    def test_delete_account_refused_when_referenced(self) -> None:
        account_id = account_service.create_account(
            name="Banque",
            account_type="bank",
            initial_balance=5000,
        )
        category_service.create_category(name="Salaire", category_type="income")
        # ajouter une transaction
        transaction_service.create_transaction(
            account_id=account_id,
            transaction_type="income",
            label="Salaire",
            amount=2000,
            transaction_date="2026-01-01",
        )
        with self.assertRaises(ValueError):
            account_service.delete_account(account_id)

    def test_negative_initial_balance_is_allowed_overdraft(self) -> None:
        account_id = account_service.create_account(
            name="Compte courant",
            account_type="bank",
            initial_balance=-50000,
        )
        account = account_service.get_account(account_id)
        self.assertEqual(account.initial_balance, -50000)
        self.assertEqual(account.current_balance, -50000)


class TransactionServiceTests(ServiceTestCase):
    def test_balance_is_calculated_from_initial_and_transactions(self) -> None:
        account_id = account_service.create_account(
            name="Principal",
            account_type="bank",
            initial_balance=100000,
        )
        cat_income = category_service.create_category(name="Vente", category_type="income")
        cat_expense = category_service.create_category(name="Courses", category_type="expense")

        transaction_service.create_transaction(
            account_id=account_id,
            transaction_type="income",
            label="Vente",
            amount=50000,
            transaction_date="2026-01-02",
            category_id=cat_income,
        )
        transaction_service.create_transaction(
            account_id=account_id,
            transaction_type="expense",
            label="Courses",
            amount=20000,
            transaction_date="2026-01-03",
            category_id=cat_expense,
        )

        balance = transaction_service.compute_account_balance(account_id)
        self.assertEqual(balance, 130000)

    def test_transfer_creates_two_linked_movements_and_keeps_balances(self) -> None:
        src = account_service.create_account(name="Cash", account_type="cash", initial_balance=50000)
        dst = account_service.create_account(name="Banque", account_type="bank", initial_balance=10000)

        group_id = transaction_service.create_transfer(
            source_account_id=src,
            dest_account_id=dst,
            amount=15000,
            transaction_date="2026-01-05",
            label="Dépôt banque",
        )
        self.assertTrue(group_id)

        src_balance = transaction_service.compute_account_balance(src)
        dst_balance = transaction_service.compute_account_balance(dst)
        self.assertEqual(src_balance, 35000)
        self.assertEqual(dst_balance, 25000)

        txs = transaction_service.list_transactions()
        transfer_txs = [t for t in txs if t.transfer_group_id == group_id]
        self.assertEqual(len(transfer_txs), 2)
        types = sorted(t.transaction_type for t in transfer_txs)
        self.assertEqual(types, ["transfer_credit", "transfer_debit"])

    def test_transfer_cannot_be_income_or_expense_category(self) -> None:
        src = account_service.create_account(name="A", account_type="cash", initial_balance=1000)
        dst = account_service.create_account(name="B", account_type="cash", initial_balance=0)
        # transfer should work without category
        transaction_service.create_transfer(
            source_account_id=src,
            dest_account_id=dst,
            amount=100,
            transaction_date="2026-01-01",
        )
        # manual misuse blocked
        with self.assertRaises(ValueError):
            transaction_service.create_transaction(
                account_id=src,
                transaction_type="transfer_debit",
                label="bad",
                amount=100,
                transaction_date="2026-01-01",
                category_id=1,
            )

    def test_delete_simple_transaction_updates_balance(self) -> None:
        account_id = account_service.create_account(name="Cash", account_type="cash", initial_balance=1000)
        tx_id = transaction_service.create_transaction(
            account_id=account_id,
            transaction_type="expense",
            label="Achat",
            amount=200,
            transaction_date="2026-01-01",
        )
        self.assertEqual(transaction_service.compute_account_balance(account_id), 800)
        transaction_service.delete_transaction(tx_id)
        self.assertEqual(transaction_service.compute_account_balance(account_id), 1000)

    def test_delete_transfer_deletes_both_legs(self) -> None:
        src = account_service.create_account(name="A", account_type="cash", initial_balance=1000)
        dst = account_service.create_account(name="B", account_type="cash", initial_balance=0)
        transaction_service.create_transfer(
            source_account_id=src,
            dest_account_id=dst,
            amount=300,
            transaction_date="2026-01-01",
        )
        txs = transaction_service.list_transactions(account_id=src)
        self.assertEqual(len(txs), 1)
        transaction_service.delete_transaction(txs[0].id)
        self.assertEqual(transaction_service.compute_account_balance(src), 1000)
        self.assertEqual(transaction_service.compute_account_balance(dst), 0)
        self.assertEqual(len(transaction_service.list_transactions()), 0)


if __name__ == "__main__":
    unittest.main()
