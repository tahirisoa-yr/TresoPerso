"""Vue Dettes & créances."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from services import account_service, debt_service
from utils.currency import format_amount
from utils.date_utils import format_date, today_str
from views.base_view import BaseView


class DebtFormDialog(tk.Toplevel):
    def __init__(self, master, title: str, debt=None):
        super().__init__(master)
        self.title(title)
        self.resizable(False, False)
        self.transient(master.winfo_toplevel())
        self.grab_set()
        self.result = None

        self.name_var = tk.StringVar(value=debt.person_name if debt else "")
        self.amount_var = tk.StringVar(value=str(debt.initial_amount) if debt else "")
        self.start_var = tk.StringVar(value=format_date(debt.start_date) if debt else today_str())
        self.due_var = tk.StringVar(value=format_date(debt.due_date) if debt and debt.due_date else "")
        self.rate_var = tk.StringVar(value=str(debt.interest_rate) if debt else "0")
        self.desc_var = tk.StringVar(value=debt.description or "" if debt and debt.description else "")

        body = ttk.Frame(self, padding=16)
        body.pack(fill="both", expand=True)

        labels = ["Nom (personne/organisme) *", "Type *", "Montant initial (MGA) *", "Date *", "Date limite", "Taux d'intérêt (%)", "Description"]
        for i, t in enumerate(labels):
            ttk.Label(body, text=t).grid(row=i, column=0, sticky="w", pady=4, padx=(0, 12))

        ttk.Entry(body, textvariable=self.name_var, width=40).grid(row=0, column=1, sticky="ew", pady=4)

        self.type_combo = ttk.Combobox(body, state="readonly", width=37, values=["Dette à rembourser", "Créance à récupérer"])
        self.type_combo.current(0 if not debt or debt.debt_type == "payable" else 1)
        self.type_combo.grid(row=1, column=1, sticky="ew", pady=4)

        ttk.Entry(body, textvariable=self.amount_var, width=40).grid(row=2, column=1, sticky="ew", pady=4)
        ttk.Entry(body, textvariable=self.start_var, width=40).grid(row=3, column=1, sticky="ew", pady=4)
        ttk.Entry(body, textvariable=self.due_var, width=40).grid(row=4, column=1, sticky="ew", pady=4)
        ttk.Entry(body, textvariable=self.rate_var, width=40).grid(row=5, column=1, sticky="ew", pady=4)
        ttk.Entry(body, textvariable=self.desc_var, width=40).grid(row=6, column=1, sticky="ew", pady=4)

        btns = ttk.Frame(body)
        btns.grid(row=7, column=0, columnspan=2, sticky="e", pady=(16, 0))
        ttk.Button(btns, text="Annuler", command=self.destroy).pack(side="right")
        ttk.Button(btns, text="Enregistrer", command=self._submit).pack(side="right", padx=(0, 8))

    def _submit(self) -> None:
        try:
            amount = int(self.amount_var.get().strip().replace(" ", ""))
        except ValueError:
            messagebox.showerror("Validation", "Le montant doit être un entier.", parent=self)
            return
        try:
            rate = float(self.rate_var.get().strip().replace(",", ".") or "0")
        except ValueError:
            messagebox.showerror("Validation", "Taux d'intérêt invalide.", parent=self)
            return
        self.result = {
            "person_name": self.name_var.get(),
            "debt_type": "payable" if self.type_combo.current() == 0 else "receivable",
            "initial_amount": amount,
            "start_date": self.start_var.get(),
            "due_date": self.due_var.get().strip() or None,
            "interest_rate": rate,
            "description": self.desc_var.get(),
        }
        self.destroy()


class PaymentDialog(tk.Toplevel):
    def __init__(self, master, debt):
        super().__init__(master)
        self.title("Enregistrer un remboursement")
        self.resizable(False, False)
        self.transient(master.winfo_toplevel())
        self.grab_set()
        self.result = None
        self.debt = debt

        accounts = account_service.list_accounts(include_inactive=False)
        self._accounts = accounts
        self.amount_var = tk.StringVar(value=str(debt.remaining_amount))
        self.date_var = tk.StringVar(value=today_str())
        self.desc_var = tk.StringVar()

        body = ttk.Frame(self, padding=16)
        body.pack(fill="both", expand=True)

        info = "Remboursement (sortie)" if debt.debt_type == "payable" else "Encaissement (entrée)"
        ttk.Label(body, text=f"{debt.person_name} — {info}").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 4))
        ttk.Label(body, text=f"Restant dû : {format_amount(debt.remaining_amount)}").grid(row=1, column=0, columnspan=2, sticky="w", pady=(0, 10))

        ttk.Label(body, text="Compte *").grid(row=2, column=0, sticky="w", pady=4, padx=(0, 12))
        self.account_combo = ttk.Combobox(body, state="readonly", width=37, values=[a.name for a in accounts])
        if accounts:
            self.account_combo.current(0)
        self.account_combo.grid(row=2, column=1, sticky="ew", pady=4)

        ttk.Label(body, text="Montant (MGA) *").grid(row=3, column=0, sticky="w", pady=4, padx=(0, 12))
        ttk.Entry(body, textvariable=self.amount_var, width=40).grid(row=3, column=1, sticky="ew", pady=4)

        ttk.Label(body, text="Date (JJ/MM/AAAA) *").grid(row=4, column=0, sticky="w", pady=4, padx=(0, 12))
        ttk.Entry(body, textvariable=self.date_var, width=40).grid(row=4, column=1, sticky="ew", pady=4)

        ttk.Label(body, text="Note").grid(row=5, column=0, sticky="w", pady=4, padx=(0, 12))
        ttk.Entry(body, textvariable=self.desc_var, width=40).grid(row=5, column=1, sticky="ew", pady=4)

        if not accounts:
            ttk.Label(body, text="Aucun compte actif disponible.", foreground="#b45309").grid(row=6, column=0, columnspan=2, sticky="w")

        btns = ttk.Frame(body)
        btns.grid(row=7, column=0, columnspan=2, sticky="e", pady=(16, 0))
        ttk.Button(btns, text="Annuler", command=self.destroy).pack(side="right")
        ttk.Button(btns, text="Enregistrer", command=self._submit).pack(side="right", padx=(0, 8))

    def _submit(self) -> None:
        if not self._accounts:
            messagebox.showerror("Validation", "Aucun compte actif disponible.", parent=self)
            return
        idx = self.account_combo.current()
        if idx < 0:
            return
        try:
            amount = int(self.amount_var.get().strip().replace(" ", ""))
        except ValueError:
            messagebox.showerror("Validation", "Montant invalide.", parent=self)
            return
        self.result = {
            "debt_id": self.debt.id,
            "account_id": self._accounts[idx].id,
            "amount": amount,
            "payment_date": self.date_var.get(),
            "description": self.desc_var.get(),
        }
        self.destroy()


class DebtsView(BaseView):
    title = "Dettes & créances"
    subtitle = "Suivez les sommes à rembourser et à récupérer."

    def __init__(self, master, app, **kwargs):
        super().__init__(master, app, **kwargs)
        self._build()
        self.refresh()

    def _build(self) -> None:
        toolbar = ttk.Frame(self, style="Content.TFrame")
        toolbar.pack(fill="x", pady=(0, 10))
        ttk.Button(toolbar, text="＋ Nouvelle dette/créance", command=self._create).pack(side="left")
        ttk.Button(toolbar, text="Modifier", command=self._edit).pack(side="left", padx=6)
        ttk.Button(toolbar, text="Enregistrer un remboursement", command=self._add_payment).pack(side="left")
        ttk.Button(toolbar, text="Historique paiements", command=self._history).pack(side="left", padx=6)
        ttk.Button(toolbar, text="Supprimer", command=self._delete).pack(side="left")
        ttk.Button(toolbar, text="Rafraîchir", command=self.refresh).pack(side="left", padx=6)

        frame = ttk.Frame(self, style="Content.TFrame")
        frame.pack(fill="both", expand=True)

        cols = ("person", "type", "initial", "paid", "remaining", "due", "status")
        self.tree = ttk.Treeview(frame, columns=cols, show="headings", height=16)
        for col, label, w, anchor in [
            ("person", "Personne / Organisme", 220, "w"),
            ("type", "Type", 150, "w"),
            ("initial", "Montant initial", 120, "e"),
            ("paid", "Remboursé", 110, "e"),
            ("remaining", "Restant", 110, "e"),
            ("due", "Échéance", 100, "w"),
            ("status", "Statut", 90, "w"),
        ]:
            self.tree.heading(col, text=label)
            self.tree.column(col, width=w, anchor=anchor)
        vsb = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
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
        debts = debt_service.list_debts()
        payable = sum(d.remaining_amount for d in debts if d.debt_type == "payable" and d.status in {"active", "late"})
        receivable = sum(d.remaining_amount for d in debts if d.debt_type == "receivable" and d.status in {"active", "late"})
        for d in debts:
            self.tree.insert("", "end", iid=str(d.id), values=(
                d.person_name,
                d.type_label,
                format_amount(d.initial_amount),
                format_amount(d.paid_amount),
                format_amount(d.remaining_amount),
                format_date(d.due_date) if d.due_date else "—",
                d.status_label,
            ))
        self.summary_var.set(f"Dettes à rembourser (restant) : {format_amount(payable)} • Créances à récupérer (restant) : {format_amount(receivable)}")

    def _selected_id(self):
        sel = self.tree.selection()
        if not sel:
            self.app.show_message("Sélection requise", "Veuillez sélectionner une dette/créance.", "warning")
            return None
        return int(sel[0])

    def _create(self) -> None:
        dialog = DebtFormDialog(self, "Nouvelle dette / créance")
        self.wait_window(dialog)
        if not dialog.result:
            return
        try:
            debt_service.create_debt(**dialog.result)
            self.refresh()
        except Exception as exc:
            self.app.show_message("Erreur", str(exc), "error")

    def _edit(self) -> None:
        debt_id = self._selected_id()
        if debt_id is None:
            return
        debt = debt_service.get_debt(debt_id)
        if not debt:
            self.refresh()
            return
        dialog = DebtFormDialog(self, "Modifier la dette / créance", debt=debt)
        self.wait_window(dialog)
        if not dialog.result:
            return
        try:
            debt_service.update_debt(debt_id, **dialog.result)
            self.refresh()
        except Exception as exc:
            self.app.show_message("Erreur", str(exc), "error")

    def _delete(self) -> None:
        debt_id = self._selected_id()
        if debt_id is None:
            return
        debt = debt_service.get_debt(debt_id)
        if not debt:
            self.refresh()
            return
        if not self.app.confirm("Confirmation", f"Supprimer « {debt.person_name} » ?\nLa suppression est refusée si des remboursements existent."):
            return
        try:
            debt_service.delete_debt(debt_id)
            self.refresh()
        except Exception as exc:
            self.app.show_message("Erreur", str(exc), "error")

    def _add_payment(self) -> None:
        debt_id = self._selected_id()
        if debt_id is None:
            return
        debt = debt_service.get_debt(debt_id)
        if not debt:
            self.refresh()
            return
        if debt.remaining_amount <= 0:
            self.app.show_message("Information", "Cette dette est déjà soldée.", "warning")
            return
        dialog = PaymentDialog(self, debt)
        self.wait_window(dialog)
        if not dialog.result:
            return
        try:
            debt_service.add_payment(**dialog.result)
            self.refresh()
            self.app.show_message("Succès", "Remboursement enregistré.")
        except Exception as exc:
            self.app.show_message("Erreur", str(exc), "error")

    def _history(self) -> None:
        debt_id = self._selected_id()
        if debt_id is None:
            return
        debt = debt_service.get_debt(debt_id)
        if not debt:
            self.refresh()
            return
        payments = debt_service.list_payments(debt_id)

        win = tk.Toplevel(self)
        win.title(f"Historique remboursements — {debt.person_name}")
        win.geometry("760x420")
        win.transient(self.winfo_toplevel())
        frame = ttk.Frame(win, padding=12)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text=f"Historique — {debt.person_name}", font=("TkDefaultFont", 12, "bold")).pack(anchor="w")
        ttk.Label(frame, text=f"Initial: {format_amount(debt.initial_amount)} • Remboursé: {format_amount(debt.paid_amount)} • Restant: {format_amount(debt.remaining_amount)}", style="Muted.TLabel").pack(anchor="w", pady=(2, 8))

        cols = ("date", "amount", "account", "note")
        tree = ttk.Treeview(frame, columns=cols, show="headings")
        for col, label, w, anchor in [("date", "Date", 110, "w"), ("amount", "Montant", 130, "e"), ("account", "Compte", 180, "w"), ("note", "Note", 260, "w")]:
            tree.heading(col, text=label)
            tree.column(col, width=w, anchor=anchor)
        vsb = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=vsb.set)
        tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        for p in payments:
            tree.insert("", "end", values=(format_date(p.payment_date), format_amount(p.amount), p.account_name or "", p.description or ""))
