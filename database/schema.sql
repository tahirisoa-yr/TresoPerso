-- Schéma SQLite de TrésoPerso
-- Les montants sont stockés en unités entières (Ariary, MGA) pour éviter les erreurs d'arrondi.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS accounts (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT    NOT NULL UNIQUE,
    account_type    TEXT    NOT NULL CHECK (account_type IN ('bank', 'mobile_money', 'cash', 'savings')),
    provider        TEXT,
    account_number  TEXT,
    initial_balance INTEGER NOT NULL DEFAULT 0,
    currency        TEXT    NOT NULL DEFAULT 'MGA',
    is_active       INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at      TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS categories (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT NOT NULL,
    category_type TEXT NOT NULL CHECK (category_type IN ('income', 'expense')),
    description   TEXT,
    UNIQUE (name, category_type)
);

CREATE TABLE IF NOT EXISTS transactions (
    id                    INTEGER PRIMARY KEY AUTOINCREMENT,
    account_id            INTEGER NOT NULL,
    category_id           INTEGER,
    transaction_type      TEXT    NOT NULL CHECK (transaction_type IN ('income', 'expense', 'transfer_debit', 'transfer_credit')),
    label                 TEXT    NOT NULL,
    amount                INTEGER NOT NULL CHECK (amount > 0),
    transaction_date      TEXT    NOT NULL, -- ISO YYYY-MM-DD
    description           TEXT,
    transfer_group_id     TEXT,
    recurring_operation_id INTEGER,
    scheduled_date        TEXT, -- date d'échéance prévue (pour idempotence des récurrences)
    created_at            TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    updated_at            TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    FOREIGN KEY (account_id)            REFERENCES accounts(id)             ON DELETE RESTRICT,
    FOREIGN KEY (category_id)           REFERENCES categories(id)           ON DELETE SET NULL,
    FOREIGN KEY (recurring_operation_id) REFERENCES recurring_operations(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_transactions_account_date ON transactions(account_id, transaction_date);
CREATE INDEX IF NOT EXISTS idx_transactions_date ON transactions(transaction_date);
CREATE INDEX IF NOT EXISTS idx_transactions_category ON transactions(category_id);
CREATE INDEX IF NOT EXISTS idx_transactions_type ON transactions(transaction_type);
CREATE INDEX IF NOT EXISTS idx_transactions_transfer_group ON transactions(transfer_group_id);

CREATE TABLE IF NOT EXISTS recurring_operations (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    label         TEXT    NOT NULL,
    operation_type TEXT   NOT NULL CHECK (operation_type IN ('income', 'expense')),
    category_id   INTEGER,
    account_id    INTEGER NOT NULL,
    amount        INTEGER NOT NULL CHECK (amount > 0),
    frequency     TEXT    NOT NULL CHECK (frequency IN ('daily', 'weekly', 'monthly', 'yearly')),
    start_date    TEXT    NOT NULL,
    end_date      TEXT,
    next_due_date TEXT    NOT NULL,
    is_active     INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at    TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL,
    FOREIGN KEY (account_id)  REFERENCES accounts(id)   ON DELETE RESTRICT
);

CREATE INDEX IF NOT EXISTS idx_recurring_next_due ON recurring_operations(is_active, next_due_date);

CREATE TABLE IF NOT EXISTS savings_goals (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    name           TEXT    NOT NULL,
    target_amount  INTEGER NOT NULL CHECK (target_amount > 0),
    current_amount INTEGER NOT NULL DEFAULT 0 CHECK (current_amount >= 0),
    account_id     INTEGER,
    start_date     TEXT    NOT NULL,
    deadline       TEXT,
    description    TEXT,
    status         TEXT    NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'completed', 'cancelled')),
    created_at     TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    FOREIGN KEY (account_id) REFERENCES accounts(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS savings_movements (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    goal_id        INTEGER NOT NULL,
    movement_type  TEXT NOT NULL CHECK (movement_type IN ('deposit', 'withdraw')),
    amount         INTEGER NOT NULL CHECK (amount > 0),
    movement_date  TEXT NOT NULL,
    account_id     INTEGER,
    transfer_group_id TEXT,
    note           TEXT,
    created_at     TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    FOREIGN KEY (goal_id) REFERENCES savings_goals(id) ON DELETE CASCADE,
    FOREIGN KEY (account_id) REFERENCES accounts(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_savings_movements_goal ON savings_movements(goal_id, movement_date);

CREATE TABLE IF NOT EXISTS debts (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    person_name    TEXT    NOT NULL,
    debt_type      TEXT    NOT NULL CHECK (debt_type IN ('payable', 'receivable')),
    initial_amount INTEGER NOT NULL CHECK (initial_amount > 0),
    interest_rate  REAL    NOT NULL DEFAULT 0 CHECK (interest_rate >= 0),
    start_date     TEXT    NOT NULL,
    due_date       TEXT,
    description    TEXT,
    status         TEXT    NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'paid', 'cancelled', 'late')),
    created_at     TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS debt_payments (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    debt_id      INTEGER NOT NULL,
    account_id   INTEGER NOT NULL,
    amount       INTEGER NOT NULL CHECK (amount > 0),
    payment_date TEXT    NOT NULL,
    transaction_id INTEGER,
    description  TEXT,
    created_at   TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    FOREIGN KEY (debt_id)        REFERENCES debts(id)        ON DELETE CASCADE,
    FOREIGN KEY (account_id)     REFERENCES accounts(id)     ON DELETE RESTRICT,
    FOREIGN KEY (transaction_id) REFERENCES transactions(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_debt_payments_debt ON debt_payments(debt_id);

CREATE TABLE IF NOT EXISTS budgets (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    category_id INTEGER, -- NULL = budget global
    amount      INTEGER NOT NULL CHECK (amount > 0),
    month       INTEGER NOT NULL CHECK (month BETWEEN 1 AND 12),
    year        INTEGER NOT NULL CHECK (year >= 2000),
    created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE CASCADE,
    UNIQUE (category_id, month, year)
);

-- Contrainte d'unicité pour le budget global (category_id NULL) par mois/année.
CREATE UNIQUE INDEX IF NOT EXISTS idx_budgets_global_unique
ON budgets(month, year)
WHERE category_id IS NULL;

CREATE TABLE IF NOT EXISTS settings (
    key        TEXT PRIMARY KEY,
    value      TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);
