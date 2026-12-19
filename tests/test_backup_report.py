"""Tests backup/export (étape 8)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import config
import database.connection as db_connection
from database.connection import init_db
from database.migrations import apply_migrations
from services import account_service, backup_service, category_service, report_service, transaction_service


class BackupReportTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "test.db"
        self._old_db_path = config.DB_PATH
        self._old_conn_db_path = db_connection.DB_PATH
        self._old_exports = config.EXPORTS_DIR
        self._old_backups = config.BACKUPS_DIR
        config.DB_PATH = self.db_path
        db_connection.DB_PATH = self.db_path
        config.EXPORTS_DIR = Path(self.tmp.name) / "exports"
        config.BACKUPS_DIR = Path(self.tmp.name) / "backups"
        config.ensure_runtime_dirs()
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
        config.EXPORTS_DIR = self._old_exports
        config.BACKUPS_DIR = self._old_backups
        self.tmp.cleanup()

    def test_backup_and_restore(self) -> None:
        account_service.create_account(name="Cash", account_type="cash", initial_balance=1000)
        backup = backup_service.create_backup()
        self.assertTrue(backup.exists())

        # modify db then restore
        account_service.create_account(name="Bank", account_type="bank", initial_balance=0)
        self.assertEqual(len(account_service.list_accounts()), 2)
        backup_service.restore_backup(backup)
        # reconnect/path same; data should be restored
        accounts = account_service.list_accounts()
        self.assertEqual(len(accounts), 1)
        self.assertEqual(accounts[0].name, "Cash")

    def test_export_transactions_csv(self) -> None:
        acc = account_service.create_account(name="Cash", account_type="cash", initial_balance=0)
        cat = category_service.create_category(name="Salaire", category_type="income")
        transaction_service.create_transaction(account_id=acc, transaction_type="income", label="Salaire", amount=1000, transaction_date="2026-01-01", category_id=cat)
        dest = report_service.export_transactions_csv()
        self.assertTrue(dest.exists())
        content = dest.read_text(encoding="utf-8-sig")
        self.assertIn("Salaire", content)
        self.assertIn("Date;Libell", content)


if __name__ == "__main__":
    unittest.main()
