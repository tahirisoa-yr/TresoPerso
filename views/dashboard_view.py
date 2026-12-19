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
        self._value_labels: dict[str, ttk.Label] = {}
        self._chart_canvas = None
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
            value_label = ttk.Label(card, textvariable=var, style="CardValue.TLabel")
            value_label.pack(anchor="w", pady=(6, 0))
            self._value_labels[key] = value_label

        body = ttk.Frame(self, style="Content.TFrame")
        body.pack(fill="both", expand=True, pady=(16, 0))
        body.columnconfigure(0, weight=1)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)

        # Graphique
        chart_card = ttk.Frame(body, style="Card.TFrame", padding=16)
        chart_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        ttk.Label(chart_card, text="Dépenses du mois par catégorie", style="CardTitle.TLabel").pack(anchor="w")
        self.chart_container = ttk.Frame(chart_card, style="Card.TFrame")
        self.chart_container.pack(fill="both", expand=True, pady=(8, 0))
        self.chart_placeholder = ttk.Label(
            self.chart_container,
            text="Aucune dépense à afficher pour le mois en cours.",
            style="Muted.TLabel",
        )
        self.chart_placeholder.pack(anchor="w", pady=20)

        # Résumé / alertes
        side = ttk.Frame(body, style="Card.TFrame", padding=16)
        side.grid(row=0, column=1, sticky="nsew")
        ttk.Label(side, text="Résumé", style="CardTitle.TLabel").pack(anchor="w")
        self._summary_var = tk.StringVar(value="")
        ttk.Label(side, textvariable=self._summary_var, style="Muted.TLabel", justify="left", wraplength=420).pack(anchor="w", pady=(8, 10))

        ttk.Label(side, text="Alertes", style="CardTitle.TLabel").pack(anchor="w", pady=(8, 0))
        self.alerts_var = tk.StringVar(value="Aucune alerte.")
        ttk.Label(side, textvariable=self.alerts_var, style="Muted.TLabel", justify="left", wraplength=420).pack(anchor="w", pady=(8, 0))

    def on_show(self) -> None:
        self.refresh()

    def _set_value(self, key: str, amount: int) -> None:
        self._value_vars[key].set(format_amount(amount))
        label = self._value_labels.get(key)
        if label is not None:
            label.configure(foreground="#dc2626" if amount < 0 else "#111827")

    def _render_chart(self, labels: list[str], values: list[int]) -> None:
        # Nettoyer ancien canvas
        if self._chart_canvas is not None:
            self._chart_canvas.get_tk_widget().destroy()
            self._chart_canvas = None
        for w in self.chart_container.winfo_children():
            if w != self.chart_placeholder:
                try:
                    w.destroy()
                except Exception:
                    pass

        if not values or sum(values) <= 0:
            self.chart_placeholder = ttk.Label(
                self.chart_container,
                text="Aucune dépense à afficher pour le mois en cours.",
                style="Muted.TLabel",
            )
            self.chart_placeholder.pack(anchor="w", pady=20)
            return

        try:
            from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
            from matplotlib.figure import Figure

            fig = Figure(figsize=(4.8, 3.2), dpi=100)
            ax = fig.add_subplot(111)
            ax.pie(values, labels=labels, autopct="%1.0f%%", startangle=90)
            ax.axis("equal")
            fig.tight_layout()

            self.chart_placeholder.pack_forget()
            canvas = FigureCanvasTkAgg(fig, master=self.chart_container)
            canvas.draw()
            canvas.get_tk_widget().pack(fill="both", expand=True)
            self._chart_canvas = canvas
        except Exception:
            self.chart_placeholder = ttk.Label(
                self.chart_container,
                text="Graphique indisponible (Matplotlib non installé ou erreur d'affichage).",
                style="Muted.TLabel",
            )
            self.chart_placeholder.pack(anchor="w", pady=20)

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
        late_debts = [d for d in debts if d.status == "late"]

        goals = savings_service.list_goals(include_done=False)
        total_savings_goals = sum(g.current_amount for g in goals)

        self._set_value("total", total)
        self._set_value("month_income", month_income)
        self._set_value("month_expense", month_expense)
        self._set_value("net", month_income - month_expense)
        self._set_value("payable", payable)
        self._set_value("receivable", receivable)

        self._summary_var.set(
            f"{len(accounts)} compte(s) actif(s)\n"
            f"{len(txs)} opération(s) ce mois\n"
            f"Épargne suivie (objectifs actifs) : {format_amount(total_savings_goals)}"
        )

        alerts: list[str] = []
        if late_debts:
            alerts.append(f"• {len(late_debts)} dette(s)/créance(s) en retard.")
        if month_expense > month_income and (month_income > 0 or month_expense > 0):
            alerts.append("• Les dépenses du mois dépassent les revenus.")
        if not accounts:
            alerts.append("• Aucun compte créé. Commencez par « Mes comptes ».")
        self.alerts_var.set("\n".join(alerts) if alerts else "Aucune alerte.")

        # Chart data
        by_cat: dict[str, int] = {}
        for t in txs:
            if t.transaction_type == "expense":
                name = t.category_name or "Sans catégorie"
                by_cat[name] = by_cat.get(name, 0) + t.amount
        labels = list(by_cat.keys())
        values = list(by_cat.values())
        self._render_chart(labels, values)
