"""Vue Mes comptes."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from models.account import ACCOUNT_TYPES
from services import account_service
from services.settings_service import get_currency
from utils.currency import format_amount
from views.base_view import BaseView


class AccountFormDialog(tk.Toplevel):
    def __init__(self, master, title: str, account=None):
        super().__init__(master)
        self.title(title)
        self.resizable(False, False)
        self.transient(master.winfo_toplevel())
        self.grab_set()
        self.result = None
        self.account = account

        self.name_var = tk.StringVar(value=account.name if account else "")
        self.type_var = tk.StringVar(value=account.account_type if account else "bank")
        self.provider_var = tk.StringVar(value=account.provider or "" if account else "")
        self.number_var = tk.StringVar(value=account.account_number or "" if account else "")
        self.balance_var = tk.StringVar(value=str(account.initial_balance) if account else "0")
        self.currency_var = tk.StringVar(value=account.currency if account else get_currency())
        self.active_var = tk.BooleanVar(value=account.is_active if account else True)

        body = ttk.Frame(self, padding=16)
        body.pack(fill="both", expand=True)

        self._row(body, 0, "Nom *", ttk.Entry(body, textvariable=self.name_var, width=36))

        # Type (affiche les libellés, stocke les clés)
        self._type_keys = list(ACCOUNT_TYPES.keys())
        self._type_labels = [ACCOUNT_TYPES[k] for k in self._type_keys]
        type_display = ttk.Combobox(body, state="readonly", width=34, values=self._type_labels)
        if account and account.account_type in self._type_keys:
            type_display.current(self._type_keys.index(account.account_type))
        else:
            type_display.current(0)
        self._type_display = type_display
        self._row(body, 1, "Type *", type_display)
        self._row(body, 2, "Banque / Opérateur", ttk.Entry(body, textvariable=self.provider_var, width=36))
        self._row(body, 3, "Numéro de compte", ttk.Entry(body, textvariable=self.number_var, width=36))
        self._row(body, 4, f"Solde initial ({get_currency()}) *", ttk.Entry(body, textvariable=self.balance_var, width=36))
        self._row(body, 5, "Devise *", ttk.Entry(body, textvariable=self.currency_var, width=36))
        ttk.Checkbutton(body, text="Compte actif", variable=self.active_var).grid(
            row=6, column=1, sticky="w", pady=(8, 0)
        )

        btns = ttk.Frame(body)
        btns.grid(row=7, column=0, columnspan=2, sticky="e", pady=(16, 0))
        ttk.Button(btns, text="Annuler", command=self.destroy).pack(side="right")
        ttk.Button(btns, text="Enregistrer", command=self._submit).pack(side="right", padx=(0, 8))

        self.bind("<Return>", lambda _e: self._submit())
        self.bind("<Escape>", lambda _e: self.destroy())
        self._type_display.focus_set()

    def _row(self, parent, row: int, label: str, widget):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", pady=4, padx=(0, 12))
        widget.grid(row=row, column=1, sticky="ew", pady=4)

    def _submit(self) -> None:
        idx = self._type_display.current()
        if idx < 0:
            return
        raw_balance = self.balance_var.get().strip().replace(" ", "").replace("\u00a0", "")
        try:
            initial_balance = int(raw_balance)
        except ValueError:
            messagebox.showerror("Validation", "Le solde initial doit être un nombre entier (découvert autorisé, ex: -50000).", parent=self)
            return

        self.result = {
            "name": self.name_var.get(),
            "account_type": self._type_keys[idx],
            "provider": self.provider_var.get(),
            "account_number": self.number_var.get(),
            "initial_balance": initial_balance,
            "currency": self.currency_var.get(),
            "is_active": self.active_var.get(),
        }
        self.destroy()


class AccountsView(BaseView):
    title = "Mes comptes"
    subtitle = "Gérez vos comptes bancaires, Mobile Money, espèces et épargne."

    def __init__(self, master, app, **kwargs):
        super().__init__(master, app, **kwargs)
        self._show_inactive = tk.BooleanVar(value=False)
        self._build()
        self.refresh()

    def _build(self) -> None:
        # Actions
        toolbar = ttk.Frame(self, style="Content.TFrame")
        toolbar.pack(fill="x", pady=(0, 10))

        ttk.Button(toolbar, text="＋ Nouveau compte", command=self._create).pack(side="left")
        ttk.Button(toolbar, text="Modifier", command=self._edit).pack(side="left", padx=6)
        ttk.Button(toolbar, text="Activer/Archiver", command=self._toggle_active).pack(side="left")
        ttk.Button(toolbar, text="Supprimer", command=self._delete).pack(side="left", padx=6)
        ttk.Button(toolbar, text="Rafraîchir", command=self.refresh).pack(side="left")

        ttk.Checkbutton(
            toolbar,
            text="Afficher les comptes archivés",
            variable=self._show_inactive,
            command=self.refresh,
        ).pack(side="right")

        # Tableau
        table_frame = ttk.Frame(self, style="Content.TFrame")
        table_frame.pack(fill="both", expand=True)

        columns = ("name", "type", "provider", "balance", "currency", "status")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=16)
        headings = {
            "name": ("Nom", 220),
            "type": ("Type", 140),
            "provider": ("Banque / Opérateur", 180),
            "balance": ("Solde actuel", 140),
            "currency": ("Devise", 80),
            "status": ("Statut", 90),
        }
        for col, (label, width) in headings.items():
            self.tree.heading(col, text=label)
            self.tree.column(col, width=width, anchor="e" if col == "balance" else "w")

        vsb = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        self.tree.bind("<Double-1>", lambda _e: self._edit())

        # Résumé
        self.summary_var = tk.StringVar(value="")
        ttk.Label(self, textvariable=self.summary_var, style="Muted.TLabel").pack(anchor="w", pady=(8, 0))

    def on_show(self) -> None:
        self.refresh()

    def refresh(self) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)

        accounts = account_service.list_accounts(include_inactive=self._show_inactive.get(), with_balances=True)
        total = 0
        active_count = 0
        for acc in accounts:
            if acc.is_active:
                total += acc.current_balance
                active_count += 1
            self.tree.insert(
                "",
                "end",
                iid=str(acc.id),
                values=(
                    acc.name,
                    acc.account_type_label,
                    acc.provider or "—",
                    format_amount(acc.current_balance, acc.currency),
                    acc.currency,
                    "Actif" if acc.is_active else "Archivé",
                ),
            )

        self.summary_var.set(
            f"{active_count} compte(s) actif(s) • Solde total (actifs) : {format_amount(total)}"
        )

    def _selected_id(self) -> int | None:
        sel = self.tree.selection()
        if not sel:
            self.app.show_message("Sélection requise", "Veuillez sélectionner un compte.", "warning")
            return None
        return int(sel[0])

    def _create(self) -> None:
        dialog = AccountFormDialog(self, "Nouveau compte")
        self.wait_window(dialog)
        if not dialog.result:
            return
        try:
            account_service.create_account(**dialog.result)
            self.refresh()
            self.app.show_message("Succès", "Compte créé avec succès.")
        except Exception as exc:
            self.app.show_message("Erreur", str(exc), "error")

    def _edit(self) -> None:
        account_id = self._selected_id()
        if account_id is None:
            return
        account = account_service.get_account(account_id)
        if account is None:
            self.app.show_message("Erreur", "Compte introuvable.", "error")
            self.refresh()
            return
        dialog = AccountFormDialog(self, "Modifier le compte", account=account)
        self.wait_window(dialog)
        if not dialog.result:
            return
        try:
            account_service.update_account(account_id, **dialog.result)
            self.refresh()
            self.app.show_message("Succès", "Compte modifié avec succès.")
        except Exception as exc:
            self.app.show_message("Erreur", str(exc), "error")

    def _toggle_active(self) -> None:
        account_id = self._selected_id()
        if account_id is None:
            return
        account = account_service.get_account(account_id)
        if account is None:
            self.refresh()
            return
        new_state = not account.is_active
        action = "activer" if new_state else "archiver"
        if not self.app.confirm("Confirmation", f"Voulez-vous {action} le compte « {account.name} » ?"):
            return
        try:
            account_service.set_account_active(account_id, new_state)
            self.refresh()
        except Exception as exc:
            self.app.show_message("Erreur", str(exc), "error")

    def _delete(self) -> None:
        account_id = self._selected_id()
        if account_id is None:
            return
        account = account_service.get_account(account_id)
        if account is None:
            self.refresh()
            return
        if not self.app.confirm(
            "Confirmation de suppression",
            f"Supprimer définitivement le compte « {account.name} » ?\n\n"
            "Cette action est possible uniquement si aucune opération ne le référence.",
        ):
            return
        try:
            account_service.delete_account(account_id)
            self.refresh()
            self.app.show_message("Succès", "Compte supprimé.")
        except Exception as exc:
            self.app.show_message("Erreur", str(exc), "error")
