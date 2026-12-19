"""Vue Transactions (historique)."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from components.forms import TransactionFormDialog, TransferFormDialog
from services import account_service, transaction_service
from utils.currency import format_amount
from utils.date_utils import format_date
from views.base_view import BaseView


TYPE_LABELS = {
    "": "Tous les types",
    "income": "Revenu",
    "expense": "Dépense",
    "transfer_debit": "Transfert (débit)",
    "transfer_credit": "Transfert (crédit)",
}


class TransactionsView(BaseView):
    title = "Transactions"
    subtitle = "Consultez l'historique complet de vos opérations financières."

    def __init__(self, master, app, **kwargs):
        super().__init__(master, app, **kwargs)
        self._build()
        self.refresh()

    def _build(self) -> None:
        toolbar = ttk.Frame(self, style="Content.TFrame")
        toolbar.pack(fill="x", pady=(0, 8))

        ttk.Button(toolbar, text="＋ Revenu", command=lambda: self._new_tx("income")).pack(side="left")
        ttk.Button(toolbar, text="＋ Dépense", command=lambda: self._new_tx("expense")).pack(side="left", padx=6)
        ttk.Button(toolbar, text="⇄ Transfert", command=self._new_transfer).pack(side="left")
        ttk.Button(toolbar, text="Modifier", command=self._edit).pack(side="left", padx=6)
        ttk.Button(toolbar, text="Supprimer", command=self._delete).pack(side="left")
        ttk.Button(toolbar, text="Rafraîchir", command=self.refresh).pack(side="left", padx=6)

        # Filtres
        filters = ttk.Frame(self, style="Content.TFrame")
        filters.pack(fill="x", pady=(0, 8))

        ttk.Label(filters, text="Recherche:").pack(side="left")
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(filters, textvariable=self.search_var, width=24)
        search_entry.pack(side="left", padx=(4, 10))
        search_entry.bind("<Return>", lambda _e: self.refresh())

        ttk.Label(filters, text="Type:").pack(side="left")
        self.type_combo = ttk.Combobox(filters, state="readonly", width=18, values=list(TYPE_LABELS.values()))
        self.type_combo.current(0)
        self.type_combo.pack(side="left", padx=(4, 10))
        self.type_combo.bind("<<ComboboxSelected>>", lambda _e: self.refresh())

        ttk.Label(filters, text="Compte:").pack(side="left")
        self.account_combo = ttk.Combobox(filters, state="readonly", width=20)
        self.account_combo.pack(side="left", padx=(4, 10))
        self.account_combo.bind("<<ComboboxSelected>>", lambda _e: self.refresh())

        ttk.Label(filters, text="Du:").pack(side="left")
        self.date_from_var = tk.StringVar()
        ttk.Entry(filters, textvariable=self.date_from_var, width=12).pack(side="left", padx=(4, 6))
        ttk.Label(filters, text="Au:").pack(side="left")
        self.date_to_var = tk.StringVar()
        ttk.Entry(filters, textvariable=self.date_to_var, width=12).pack(side="left", padx=(4, 6))

        ttk.Button(filters, text="Filtrer", command=self.refresh).pack(side="left", padx=6)
        ttk.Button(filters, text="Réinitialiser", command=self._reset_filters).pack(side="left")

        # Table
        table_frame = ttk.Frame(self, style="Content.TFrame")
        table_frame.pack(fill="both", expand=True)

        columns = ("date", "label", "type", "category", "account", "amount")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=18)
        for col, label, width, anchor in [
            ("date", "Date", 100, "w"),
            ("label", "Libellé", 260, "w"),
            ("type", "Type", 140, "w"),
            ("category", "Catégorie", 160, "w"),
            ("account", "Compte", 160, "w"),
            ("amount", "Montant", 130, "e"),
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

    def _reset_filters(self) -> None:
        self.search_var.set("")
        self.type_combo.current(0)
        self.date_from_var.set("")
        self.date_to_var.set("")
        if hasattr(self, "_account_ids") and self._account_ids:
            self.account_combo.current(0)
        self.refresh()

    def _load_filter_accounts(self) -> None:
        current_id = self._selected_account_id() if hasattr(self, "_account_ids") else None
        accounts = account_service.list_accounts(include_inactive=True)
        self._account_ids = [None] + [a.id for a in accounts]
        self.account_combo["values"] = ["Tous les comptes"] + [a.name for a in accounts]
        if current_id in self._account_ids:
            self.account_combo.current(self._account_ids.index(current_id))
        else:
            self.account_combo.current(0)

    def _selected_type(self) -> str | None:
        value = self.type_combo.get()
        for k, v in TYPE_LABELS.items():
            if v == value:
                return k or None
        return None

    def _selected_account_id(self) -> int | None:
        idx = self.account_combo.current()
        if idx <= 0:
            return None
        return self._account_ids[idx]

    def refresh(self) -> None:
        self._load_filter_accounts()
        # Re-apply current selection index if possible (reload reset values)
        # keep current selection by name
        # (simple approach: keep index if in range)
        # handled by _load_filter_accounts

        for item in self.tree.get_children():
            self.tree.delete(item)

        try:
            txs = transaction_service.list_transactions(
                account_id=self._selected_account_id(),
                transaction_type=self._selected_type(),
                date_from=self.date_from_var.get().strip() or None,
                date_to=self.date_to_var.get().strip() or None,
                search=self.search_var.get().strip() or None,
            )
        except Exception as exc:
            self.app.show_message("Erreur", f"Filtre invalide : {exc}", "error")
            return

        total = 0
        for tx in txs:
            signed = tx.signed_amount
            # For summary, exclude transfer legs to avoid double counting noise? keep simple: show net of listed rows
            total += signed
            self.tree.insert(
                "",
                "end",
                iid=str(tx.id),
                values=(
                    format_date(tx.transaction_date),
                    tx.label,
                    tx.type_label,
                    tx.category_name or ("—" if tx.transfer_group_id else "—"),
                    tx.account_name or "",
                    format_amount(signed),
                ),
            )
        self.summary_var.set(f"{len(txs)} opération(s) affichée(s) • Solde net des lignes : {format_amount(total)}")

    def _selected_id(self) -> int | None:
        sel = self.tree.selection()
        if not sel:
            self.app.show_message("Sélection requise", "Veuillez sélectionner une transaction.", "warning")
            return None
        return int(sel[0])

    def _new_tx(self, tx_type: str) -> None:
        title = "Nouveau revenu" if tx_type == "income" else "Nouvelle dépense"
        dialog = TransactionFormDialog(self, title=title, transaction_type=tx_type)
        self.wait_window(dialog)
        if not dialog.result:
            return
        try:
            transaction_service.create_transaction(**dialog.result)
            self.refresh()
            self.app.show_message("Succès", "Transaction enregistrée.")
        except Exception as exc:
            self.app.show_message("Erreur", str(exc), "error")

    def _new_transfer(self) -> None:
        dialog = TransferFormDialog(self)
        self.wait_window(dialog)
        if not dialog.result:
            return
        try:
            transaction_service.create_transfer(**dialog.result)
            self.refresh()
            self.app.show_message("Succès", "Transfert enregistré.")
        except Exception as exc:
            self.app.show_message("Erreur", str(exc), "error")

    def _edit(self) -> None:
        tx_id = self._selected_id()
        if tx_id is None:
            return
        tx = transaction_service.get_transaction(tx_id)
        if tx is None:
            self.app.show_message("Erreur", "Transaction introuvable.", "error")
            self.refresh()
            return
        if tx.transfer_group_id:
            self.app.show_message(
                "Modification non disponible",
                "Les transferts liés ne peuvent pas être modifiés directement.\n"
                "Supprimez le transfert puis recréez-le.",
                "warning",
            )
            return
        dialog = TransactionFormDialog(self, title="Modifier la transaction", transaction_type=tx.transaction_type, transaction=tx)
        self.wait_window(dialog)
        if not dialog.result:
            return
        try:
            transaction_service.update_transaction(tx_id, **dialog.result)
            self.refresh()
            self.app.show_message("Succès", "Transaction modifiée.")
        except Exception as exc:
            self.app.show_message("Erreur", str(exc), "error")

    def _delete(self) -> None:
        tx_id = self._selected_id()
        if tx_id is None:
            return
        tx = transaction_service.get_transaction(tx_id)
        if tx is None:
            self.refresh()
            return
        msg = "Supprimer cette transaction ?"
        if tx.transfer_group_id:
            msg = "Supprimer ce transfert ?\n\nLes deux mouvements liés (débit et crédit) seront supprimés."
        if not self.app.confirm("Confirmation de suppression", msg):
            return
        try:
            transaction_service.delete_transaction(tx_id)
            self.refresh()
            self.app.show_message("Succès", "Transaction supprimée.")
        except Exception as exc:
            self.app.show_message("Erreur", str(exc), "error")
