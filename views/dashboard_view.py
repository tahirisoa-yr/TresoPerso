"""Vue Tableau de bord."""

from __future__ import annotations

import tkinter as tk
from datetime import timedelta
from tkinter import ttk

from services import account_service, debt_service, savings_service, transaction_service
from utils.currency import format_amount
from utils.date_utils import today
from views.base_view import BaseView


class DashboardView(BaseView):
    title = "Tableau de bord"
    subtitle = "Vue d'ensemble de votre situation financière"

    def __init__(self, master, app, **kwargs):
        super().__init__(master, app, **kwargs)
        self._value_vars: dict[str, tk.StringVar] = {}
        self._build()
        self.refresh()

    def _build(self) -> None:
        cards = ttk.Frame(self, style="Content.TFrame")
        cards.pack(fill="x")

        indicators = [
            ("total", "Solde total disponible"),
            ("month_income", "Revenus du mois"),
            ("month_expense", "Dépenses du mois"),
            ("net", "Reste à vivre (mois)"),
            ("payable", "Dettes à rembourser"),
            ("receivable", "Créances à récupérer"),
        ]
        for i, (key, label) in enumerate(indicators):
            r, c = divmod(i, 3)
            card = ttk.Frame(cards, style="Card.TFrame", padding=16)
            card.grid(row=r, column=c, sticky="nsew", padx=(0 if c == 0 else 8, 0), pady=(0 if r == 0 else 8, 0))
            cards.columnconfigure(c, weight=1)
            ttk.Label(card, text=label, style="CardLabel.TLabel").pack(anchor="w")
            var = tk.StringVar(value="—")
            self._value_vars[key] = var
            ttk.Label(card, textvariable=var, style="CardValue.TLabel").pack(anchor="w", pady=(6, 0))

        info = ttk.Frame(self, style="Card.TFrame", padding=20)
        info.pack(fill="x", pady=(16, 0))
        ttk.Label(info, text="Résumé", style="CardTitle.TLabel").pack(anchor="w")
        self._summary_var = tk.StringVar(value="")
        ttk.Label(info, textvariable=self._summary_var, style="Muted.TLabel", justify="left", wraplength=900).pack(anchor="w", pady=(8, 0))

        hint = ttk.Frame(self, style="Card.TFrame", padding=20)
        hint.pack(fill="x", pady=(16, 0))
        ttk.Label(hint, text="Démarrage rapide", style="CardTitle.TLabel").pack(anchor="w")
        ttk.Label(
            hint,
            text=(
                "1. Créez vos comptes dans « Mes comptes ».\n"
                "2. Ajoutez vos catégories dans « Catégories ».\n"
                "3. Enregistrez vos revenus, dépenses ou transferts dans « Transactions ».\n"
                "4. Configurez vos récurrences, épargne, dettes et budgets dans les modules dédiés."
            ),
            style="Muted.TLabel",
            justify="left",
        ).pack(anchor="w", pady=(8, 0))

    def on_show(self) -> None:
        self.refresh()

    def refresh(self) -> None:
        accounts = account_service.list_accounts(include_inactive=False, with_balances=True)
        total = sum(a.current_balance for a in accounts)

        now = today()
        month_start = now.replace(day=1).isoformat()
        if now.month == 12:
            next_month = now.replace(year=now.year + 1, month=1, day=1)
        else:
            next_month = now.replace(month=now.month + 1, day=1)
        month_end = (next_month - timedelta(days=1)).isoformat()

        txs = transaction_service.list_transactions(date_from=month_start, date_to=month_end)
        month_income = sum(t.amount for t in txs if t.transaction_type == "income")
        month_expense = sum(t.amount for t in txs if t.transaction_type == "expense")

        debts = debt_service.list_debts()
        payable = sum(d.remaining_amount for d in debts if d.debt_type == "payable" and d.status in {"active", "late"})
        receivable = sum(d.remaining_amount for d in debts if d.debt_type == "receivable" and d.status in {"active", "late"})

        goals = savings_service.list_goals(include_done=False)
        total_savings_goals = sum(g.current_amount for g in goals)

        self._value_vars["total"].set(format_amount(total))
        self._value_vars["month_income"].set(format_amount(month_income))
        self._value_vars["month_expense"].set(format_amount(month_expense))
        self._value_vars["net"].set(format_amount(month_income - month_expense))
        self._value_vars["payable"].set(format_amount(payable))
        self._value_vars["receivable"].set(format_amount(receivable))

        self._summary_var.set(
            f"{len(accounts)} compte(s) actif(s) • {len(txs)} opération(s) ce mois • "
            f"Épargne suivie (objectifs actifs) : {format_amount(total_savings_goals)}"
        )
