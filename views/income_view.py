"""Vue Revenus (ponctuels + récurrents)."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from components.forms import RecurringFormDialog, TransactionFormDialog
from services import recurring_service, transaction_service
from utils.currency import format_amount
from utils.date_utils import format_date, today
from views.base_view import BaseView


class IncomeView(BaseView):
    title = "Revenus"
    subtitle = "Suivez vos revenus ponctuels et récurrents."

    def __init__(self, master, app, **kwargs):
        super().__init__(master, app, **kwargs)
        self._build()
        self.refresh()

    def _build(self) -> None:
        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True)
        self.notebook = notebook

        self.tab_oneoff = ttk.Frame(notebook, style="Content.TFrame", padding=10)
        self.tab_recurring = ttk.Frame(notebook, style="Content.TFrame", padding=10)
        notebook.add(self.tab_oneoff, text="Ponctuels")
        notebook.add(self.tab_recurring, text="Récurrents")

        self._build_oneoff_tab()
        self._build_recurring_tab()

    # --- Ponctuels ---
    def _build_oneoff_tab(self) -> None:
        toolbar = ttk.Frame(self.tab_oneoff, style="Content.TFrame")
        toolbar.pack(fill="x", pady=(0, 10))
        ttk.Button(toolbar, text="＋ Nouveau revenu", command=self._create_oneoff).pack(side="left")
        ttk.Button(toolbar, text="Modifier", command=self._edit_oneoff).pack(side="left", padx=6)
        ttk.Button(toolbar, text="Supprimer", command=self._delete_oneoff).pack(side="left")
        ttk.Button(toolbar, text="Rafraîchir", command=self.refresh).pack(side="left", padx=6)

        frame = ttk.Frame(self.tab_oneoff, style="Content.TFrame")
        frame.pack(fill="both", expand=True)
        cols = ("date", "label", "category", "account", "amount")
        self.oneoff_tree = ttk.Treeview(frame, columns=cols, show="headings", height=16)
        for col, label, w, anchor in [("date", "Date", 110, "w"), ("label", "Libellé", 280, "w"), ("category", "Catégorie", 180, "w"), ("account", "Compte", 180, "w"), ("amount", "Montant", 140, "e")]:
            self.oneoff_tree.heading(col, text=label)
            self.oneoff_tree.column(col, width=w, anchor=anchor)
        vsb = ttk.Scrollbar(frame, orient="vertical", command=self.oneoff_tree.yview)
        self.oneoff_tree.configure(yscrollcommand=vsb.set)
        self.oneoff_tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        self.oneoff_tree.bind("<Double-1>", lambda _e: self._edit_oneoff())
        self.oneoff_summary = tk.StringVar(value="")
        ttk.Label(self.tab_oneoff, textvariable=self.oneoff_summary, style="Muted.TLabel").pack(anchor="w", pady=(8, 0))

    # --- Récurrents ---
    def _build_recurring_tab(self) -> None:
        toolbar = ttk.Frame(self.tab_recurring, style="Content.TFrame")
        toolbar.pack(fill="x", pady=(0, 10))
        ttk.Button(toolbar, text="＋ Nouveau revenu récurrent", command=self._create_recurring).pack(side="left")
        ttk.Button(toolbar, text="Modifier", command=self._edit_recurring).pack(side="left", padx=6)
        ttk.Button(toolbar, text="Activer/Désactiver", command=self._toggle_recurring).pack(side="left")
        ttk.Button(toolbar, text="Générer les échéances dues", command=self._generate_due).pack(side="left", padx=6)
        ttk.Button(toolbar, text="Supprimer", command=self._delete_recurring).pack(side="left")
        ttk.Button(toolbar, text="Rafraîchir", command=self.refresh).pack(side="left", padx=6)

        frame = ttk.Frame(self.tab_recurring, style="Content.TFrame")
        frame.pack(fill="both", expand=True)
        cols = ("label", "amount", "frequency", "account", "next_due", "status")
        self.rec_tree = ttk.Treeview(frame, columns=cols, show="headings", height=16)
        for col, label, w, anchor in [("label", "Libellé", 260, "w"), ("amount", "Montant", 120, "e"), ("frequency", "Fréquence", 120, "w"), ("account", "Compte", 160, "w"), ("next_due", "Prochaine échéance", 140, "w"), ("status", "Statut", 120, "w")]:
            self.rec_tree.heading(col, text=label)
            self.rec_tree.column(col, width=w, anchor=anchor)
        vsb = ttk.Scrollbar(frame, orient="vertical", command=self.rec_tree.yview)
        self.rec_tree.configure(yscrollcommand=vsb.set)
        self.rec_tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        self.rec_tree.bind("<Double-1>", lambda _e: self._edit_recurring())
        self.rec_summary = tk.StringVar(value="")
        ttk.Label(self.tab_recurring, textvariable=self.rec_summary, style="Muted.TLabel").pack(anchor="w", pady=(8, 0))

    def on_show(self) -> None:
        self.refresh()

    def refresh(self) -> None:
        self._refresh_oneoff()
        self._refresh_recurring()

    def _refresh_oneoff(self) -> None:
        for item in self.oneoff_tree.get_children():
            self.oneoff_tree.delete(item)
        txs = transaction_service.list_transactions(transaction_type="income")
        total = sum(t.amount for t in txs)
        for tx in txs:
            self.oneoff_tree.insert("", "end", iid=str(tx.id), values=(format_date(tx.transaction_date), tx.label, tx.category_name or "—", tx.account_name or "", format_amount(tx.amount)))
        self.oneoff_summary.set(f"{len(txs)} revenu(s) • Total affiché : {format_amount(total)}")

    def _refresh_recurring(self) -> None:
        for item in self.rec_tree.get_children():
            self.rec_tree.delete(item)
        recs = [r for r in recurring_service.list_recurring(include_inactive=True) if r.operation_type == "income"]
        today_iso = today().isoformat()
        overdue = 0
        for r in recs:
            status = "Actif" if r.is_active else "Inactif"
            if r.is_active and r.next_due_date <= today_iso:
                status = "En retard"
                overdue += 1
            self.rec_tree.insert("", "end", iid=str(r.id), values=(r.label, format_amount(r.amount), r.frequency_label, r.account_name or "", format_date(r.next_due_date), status))
        self.rec_summary.set(f"{len(recs)} récurrence(s) • {overdue} en retard")

    # --- actions ponctuels ---
    def _selected_oneoff_id(self):
        sel = self.oneoff_tree.selection()
        if not sel:
            self.app.show_message("Sélection requise", "Veuillez sélectionner un revenu.", "warning")
            return None
        return int(sel[0])

    def _create_oneoff(self) -> None:
        dialog = TransactionFormDialog(self, title="Nouveau revenu", transaction_type="income")
        self.wait_window(dialog)
        if not dialog.result:
            return
        try:
            transaction_service.create_transaction(**dialog.result)
            self.refresh()
        except Exception as exc:
            self.app.show_message("Erreur", str(exc), "error")

    def _edit_oneoff(self) -> None:
        tx_id = self._selected_oneoff_id()
        if tx_id is None:
            return
        tx = transaction_service.get_transaction(tx_id)
        if not tx:
            self.refresh()
            return
        dialog = TransactionFormDialog(self, title="Modifier le revenu", transaction_type="income", transaction=tx)
        self.wait_window(dialog)
        if not dialog.result:
            return
        try:
            transaction_service.update_transaction(tx_id, **dialog.result)
            self.refresh()
        except Exception as exc:
            self.app.show_message("Erreur", str(exc), "error")

    def _delete_oneoff(self) -> None:
        tx_id = self._selected_oneoff_id()
        if tx_id is None:
            return
        if not self.app.confirm("Confirmation", "Supprimer ce revenu ?"):
            return
        try:
            transaction_service.delete_transaction(tx_id)
            self.refresh()
        except Exception as exc:
            self.app.show_message("Erreur", str(exc), "error")

    # --- actions récurrents ---
    def _selected_rec_id(self):
        sel = self.rec_tree.selection()
        if not sel:
            self.app.show_message("Sélection requise", "Veuillez sélectionner une opération récurrente.", "warning")
            return None
        return int(sel[0])

    def _create_recurring(self) -> None:
        dialog = RecurringFormDialog(self, title="Nouveau revenu récurrent", operation_type="income")
        self.wait_window(dialog)
        if not dialog.result:
            return
        try:
            recurring_service.create_recurring(**dialog.result)
            self.refresh()
        except Exception as exc:
            self.app.show_message("Erreur", str(exc), "error")

    def _edit_recurring(self) -> None:
        rec_id = self._selected_rec_id()
        if rec_id is None:
            return
        rec = recurring_service.get_recurring(rec_id)
        if not rec:
            self.refresh()
            return
        dialog = RecurringFormDialog(self, title="Modifier le revenu récurrent", operation_type="income", recurring=rec)
        self.wait_window(dialog)
        if not dialog.result:
            return
        try:
            recurring_service.update_recurring(rec_id, **dialog.result)
            self.refresh()
        except Exception as exc:
            self.app.show_message("Erreur", str(exc), "error")

    def _toggle_recurring(self) -> None:
        rec_id = self._selected_rec_id()
        if rec_id is None:
            return
        rec = recurring_service.get_recurring(rec_id)
        if not rec:
            self.refresh()
            return
        try:
            recurring_service.set_recurring_active(rec_id, not rec.is_active)
            self.refresh()
        except Exception as exc:
            self.app.show_message("Erreur", str(exc), "error")

    def _delete_recurring(self) -> None:
        rec_id = self._selected_rec_id()
        if rec_id is None:
            return
        rec = recurring_service.get_recurring(rec_id)
        if not rec:
            self.refresh()
            return
        if not self.app.confirm("Confirmation", f"Supprimer la récurrence « {rec.label} » ?\n\nLes transactions déjà générées seront conservées."):
            return
        try:
            recurring_service.delete_recurring(rec_id)
            self.refresh()
        except Exception as exc:
            self.app.show_message("Erreur", str(exc), "error")

    def _generate_due(self) -> None:
        try:
            result = recurring_service.generate_due_operations()
            self.refresh()
            self.app.show_message(
                "Génération terminée",
                f"Opérations créées : {result['created']}\nDéjà existantes ignorées : {result['skipped']}",
            )
        except Exception as exc:
            self.app.show_message("Erreur", str(exc), "error")
