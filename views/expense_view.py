"""Vue Dépenses."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from components.forms import TransactionFormDialog
from services import transaction_service
from utils.currency import format_amount
from utils.date_utils import format_date
from views.base_view import BaseView


class ExpenseView(BaseView):
    title = "Dépenses"
    subtitle = "Suivez vos dépenses occasionnelles."

    def __init__(self, master, app, **kwargs):
        super().__init__(master, app, **kwargs)
        self._build()
        self.refresh()

    def _build(self) -> None:
        toolbar = ttk.Frame(self, style="Content.TFrame")
        toolbar.pack(fill="x", pady=(0, 10))

        ttk.Button(toolbar, text="＋ Nouvelle dépense", command=self._create).pack(side="left")
        ttk.Button(toolbar, text="Modifier", command=self._edit).pack(side="left", padx=6)
        ttk.Button(toolbar, text="Supprimer", command=self._delete).pack(side="left")
        ttk.Button(toolbar, text="Rafraîchir", command=self.refresh).pack(side="left", padx=6)

        table_frame = ttk.Frame(self, style="Content.TFrame")
        table_frame.pack(fill="both", expand=True)

        columns = ("date", "label", "category", "account", "amount")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=18)
        for col, label, width, anchor in [
            ("date", "Date", 110, "w"),
            ("label", "Libellé", 280, "w"),
            ("category", "Catégorie", 180, "w"),
            ("account", "Compte", 180, "w"),
            ("amount", "Montant", 140, "e"),
        ]:
            self.tree.heading(col, text=label)
            self.tree.column(col, width=width, anchor=anchor)

        vsb = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        self.tree.bind("<Double-1>", lambda _e: self._edit())

        self.summary_var = tk.StringVar(value="")
        ttk.Label(self, textvariable=self.summary_var, style="Muted.TLabel").pack(anchor="w", pady=(8, 0))

    def on_show(self) -> None:
        self.refresh()

    def refresh(self) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)
        txs = transaction_service.list_transactions(transaction_type="expense")
        total = 0
        for tx in txs:
            total += tx.amount
            self.tree.insert(
                "",
                "end",
                iid=str(tx.id),
                values=(
                    format_date(tx.transaction_date),
                    tx.label,
                    tx.category_name or "—",
                    tx.account_name or "",
                    format_amount(tx.amount),
                ),
            )
        self.summary_var.set(f"{len(txs)} dépense(s) • Total affiché : {format_amount(total)}")

    def _selected_id(self) -> int | None:
        sel = self.tree.selection()
        if not sel:
            self.app.show_message("Sélection requise", "Veuillez sélectionner une dépense.", "warning")
            return None
        return int(sel[0])

    def _create(self) -> None:
        dialog = TransactionFormDialog(self, title="Nouvelle dépense", transaction_type="expense")
        self.wait_window(dialog)
        if not dialog.result:
            return
        try:
            transaction_service.create_transaction(**dialog.result)
            self.refresh()
            self.app.show_message("Succès", "Dépense enregistrée.")
        except Exception as exc:
            self.app.show_message("Erreur", str(exc), "error")

    def _edit(self) -> None:
        tx_id = self._selected_id()
        if tx_id is None:
            return
        tx = transaction_service.get_transaction(tx_id)
        if tx is None:
            self.refresh()
            return
        dialog = TransactionFormDialog(self, title="Modifier la dépense", transaction_type="expense", transaction=tx)
        self.wait_window(dialog)
        if not dialog.result:
            return
        try:
            transaction_service.update_transaction(tx_id, **dialog.result)
            self.refresh()
            self.app.show_message("Succès", "Dépense modifiée.")
        except Exception as exc:
            self.app.show_message("Erreur", str(exc), "error")

    def _delete(self) -> None:
        tx_id = self._selected_id()
        if tx_id is None:
            return
        if not self.app.confirm("Confirmation", "Supprimer cette dépense ?"):
            return
        try:
            transaction_service.delete_transaction(tx_id)
            self.refresh()
        except Exception as exc:
            self.app.show_message("Erreur", str(exc), "error")
