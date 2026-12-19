"""Formulaires/dialogues réutilisables."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from services import account_service, category_service
from utils.date_utils import today_str


class TransactionFormDialog(tk.Toplevel):
    """Dialogue de création/modification d'une transaction revenu/dépense."""

    def __init__(
        self,
        master,
        *,
        title: str,
        transaction_type: str,
        transaction=None,
    ):
        super().__init__(master)
        self.title(title)
        self.resizable(False, False)
        self.transient(master.winfo_toplevel())
        self.grab_set()
        self.result = None
        self.transaction_type = transaction_type

        accounts = account_service.list_accounts(include_inactive=False)
        categories = category_service.list_categories(category_type=transaction_type)
        self._accounts = accounts
        self._categories = categories

        self.label_var = tk.StringVar(value=transaction.label if transaction else "")
        self.amount_var = tk.StringVar(value=str(transaction.amount) if transaction else "")
        self.date_var = tk.StringVar(value=_display_date(transaction.transaction_date) if transaction else today_str())
        self.description_var = tk.StringVar(value=transaction.description or "" if transaction and transaction.description else "")

        body = ttk.Frame(self, padding=16)
        body.pack(fill="both", expand=True)

        row = 0
        ttk.Label(body, text="Libellé *").grid(row=row, column=0, sticky="w", pady=4, padx=(0, 12))
        ttk.Entry(body, textvariable=self.label_var, width=40).grid(row=row, column=1, sticky="ew", pady=4)

        row += 1
        ttk.Label(body, text="Montant (MGA) *").grid(row=row, column=0, sticky="w", pady=4, padx=(0, 12))
        ttk.Entry(body, textvariable=self.amount_var, width=40).grid(row=row, column=1, sticky="ew", pady=4)

        row += 1
        ttk.Label(body, text="Date (JJ/MM/AAAA) *").grid(row=row, column=0, sticky="w", pady=4, padx=(0, 12))
        ttk.Entry(body, textvariable=self.date_var, width=40).grid(row=row, column=1, sticky="ew", pady=4)

        row += 1
        ttk.Label(body, text="Compte *").grid(row=row, column=0, sticky="w", pady=4, padx=(0, 12))
        self._account_labels = [a.name for a in accounts]
        self.account_combo = ttk.Combobox(body, state="readonly", width=37, values=self._account_labels)
        self.account_combo.grid(row=row, column=1, sticky="ew", pady=4)
        if accounts:
            if transaction:
                idx = next((i for i, a in enumerate(accounts) if a.id == transaction.account_id), 0)
            else:
                idx = 0
            self.account_combo.current(idx)

        row += 1
        ttk.Label(body, text="Catégorie").grid(row=row, column=0, sticky="w", pady=4, padx=(0, 12))
        self._category_labels = ["(Aucune)"] + [c.name for c in categories]
        self.category_combo = ttk.Combobox(body, state="readonly", width=37, values=self._category_labels)
        self.category_combo.grid(row=row, column=1, sticky="ew", pady=4)
        if transaction and transaction.category_id:
            idx = next((i + 1 for i, c in enumerate(categories) if c.id == transaction.category_id), 0)
        else:
            idx = 0
        self.category_combo.current(idx)

        row += 1
        ttk.Label(body, text="Description").grid(row=row, column=0, sticky="w", pady=4, padx=(0, 12))
        ttk.Entry(body, textvariable=self.description_var, width=40).grid(row=row, column=1, sticky="ew", pady=4)

        if not accounts:
            ttk.Label(
                body,
                text="Aucun compte actif. Créez d'abord un compte.",
                foreground="#b45309",
            ).grid(row=row + 1, column=0, columnspan=2, sticky="w", pady=(8, 0))

        btns = ttk.Frame(body)
        btns.grid(row=row + 2, column=0, columnspan=2, sticky="e", pady=(16, 0))
        ttk.Button(btns, text="Annuler", command=self.destroy).pack(side="right")
        ttk.Button(btns, text="Enregistrer", command=self._submit).pack(side="right", padx=(0, 8))

        self.bind("<Return>", lambda _e: self._submit())
        self.bind("<Escape>", lambda _e: self.destroy())

    def _submit(self) -> None:
        if not self._accounts:
            messagebox.showerror("Validation", "Aucun compte actif disponible.", parent=self)
            return
        acc_idx = self.account_combo.current()
        if acc_idx < 0:
            messagebox.showerror("Validation", "Veuillez sélectionner un compte.", parent=self)
            return

        cat_idx = self.category_combo.current()
        category_id = None
        if cat_idx > 0:
            category_id = self._categories[cat_idx - 1].id

        try:
            amount = int(self.amount_var.get().strip().replace(" ", ""))
        except ValueError:
            messagebox.showerror("Validation", "Le montant doit être un nombre entier.", parent=self)
            return

        self.result = {
            "account_id": self._accounts[acc_idx].id,
            "transaction_type": self.transaction_type,
            "label": self.label_var.get(),
            "amount": amount,
            "transaction_date": self.date_var.get(),
            "category_id": category_id,
            "description": self.description_var.get(),
        }
        self.destroy()


class TransferFormDialog(tk.Toplevel):
    """Dialogue de création d'un transfert entre comptes."""

    def __init__(self, master, *, title: str = "Nouveau transfert"):
        super().__init__(master)
        self.title(title)
        self.resizable(False, False)
        self.transient(master.winfo_toplevel())
        self.grab_set()
        self.result = None

        accounts = account_service.list_accounts(include_inactive=False)
        self._accounts = accounts

        self.label_var = tk.StringVar(value="Transfert")
        self.amount_var = tk.StringVar(value="")
        self.date_var = tk.StringVar(value=today_str())
        self.description_var = tk.StringVar(value="")

        body = ttk.Frame(self, padding=16)
        body.pack(fill="both", expand=True)

        labels = ["Libellé *", "Montant (MGA) *", "Date (JJ/MM/AAAA) *", "Compte source *", "Compte destination *", "Description"]
        for i, text in enumerate(labels):
            ttk.Label(body, text=text).grid(row=i, column=0, sticky="w", pady=4, padx=(0, 12))

        ttk.Entry(body, textvariable=self.label_var, width=40).grid(row=0, column=1, sticky="ew", pady=4)
        ttk.Entry(body, textvariable=self.amount_var, width=40).grid(row=1, column=1, sticky="ew", pady=4)
        ttk.Entry(body, textvariable=self.date_var, width=40).grid(row=2, column=1, sticky="ew", pady=4)

        names = [a.name for a in accounts]
        self.src_combo = ttk.Combobox(body, state="readonly", width=37, values=names)
        self.src_combo.grid(row=3, column=1, sticky="ew", pady=4)
        self.dst_combo = ttk.Combobox(body, state="readonly", width=37, values=names)
        self.dst_combo.grid(row=4, column=1, sticky="ew", pady=4)
        if len(accounts) >= 1:
            self.src_combo.current(0)
        if len(accounts) >= 2:
            self.dst_combo.current(1)

        ttk.Entry(body, textvariable=self.description_var, width=40).grid(row=5, column=1, sticky="ew", pady=4)

        if len(accounts) < 2:
            ttk.Label(body, text="Au moins 2 comptes actifs sont nécessaires.", foreground="#b45309").grid(
                row=6, column=0, columnspan=2, sticky="w", pady=(8, 0)
            )

        btns = ttk.Frame(body)
        btns.grid(row=7, column=0, columnspan=2, sticky="e", pady=(16, 0))
        ttk.Button(btns, text="Annuler", command=self.destroy).pack(side="right")
        ttk.Button(btns, text="Enregistrer", command=self._submit).pack(side="right", padx=(0, 8))

        self.bind("<Return>", lambda _e: self._submit())
        self.bind("<Escape>", lambda _e: self.destroy())

    def _submit(self) -> None:
        if len(self._accounts) < 2:
            messagebox.showerror("Validation", "Au moins 2 comptes actifs sont nécessaires.", parent=self)
            return
        src_idx = self.src_combo.current()
        dst_idx = self.dst_combo.current()
        if src_idx < 0 or dst_idx < 0:
            messagebox.showerror("Validation", "Veuillez sélectionner les comptes.", parent=self)
            return
        try:
            amount = int(self.amount_var.get().strip().replace(" ", ""))
        except ValueError:
            messagebox.showerror("Validation", "Le montant doit être un nombre entier.", parent=self)
            return
        self.result = {
            "source_account_id": self._accounts[src_idx].id,
            "dest_account_id": self._accounts[dst_idx].id,
            "amount": amount,
            "transaction_date": self.date_var.get(),
            "label": self.label_var.get(),
            "description": self.description_var.get(),
        }
        self.destroy()


def _display_date(value: str) -> str:
    # value from DB is ISO YYYY-MM-DD
    try:
        from utils.date_utils import format_date

        return format_date(value)
    except Exception:
        return value
