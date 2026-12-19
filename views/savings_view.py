"""Vue Épargne."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from services import account_service, savings_service
from services.settings_service import get_currency
from utils.currency import format_amount
from utils.date_utils import format_date, today_str
from views.base_view import BaseView


class GoalFormDialog(tk.Toplevel):
    def __init__(self, master, title: str, goal=None):
        super().__init__(master)
        self.title(title)
        self.resizable(False, False)
        self.transient(master.winfo_toplevel())
        self.grab_set()
        self.result = None

        accounts = account_service.list_accounts(include_inactive=False)
        self._accounts = accounts

        self.name_var = tk.StringVar(value=goal.name if goal else "")
        self.target_var = tk.StringVar(value=str(goal.target_amount) if goal else "")
        self.start_var = tk.StringVar(value=format_date(goal.start_date) if goal else today_str())
        self.deadline_var = tk.StringVar(value=format_date(goal.deadline) if goal and goal.deadline else "")
        self.desc_var = tk.StringVar(value=goal.description or "" if goal and goal.description else "")
        self.status_var = tk.StringVar(value=goal.status if goal else "active")

        body = ttk.Frame(self, padding=16)
        body.pack(fill="both", expand=True)

        labels = ["Nom *", f"Montant cible ({get_currency()}) *", "Compte épargne associé", "Date de début *", "Date limite", "Description", "Statut"]
        for i, t in enumerate(labels):
            ttk.Label(body, text=t).grid(row=i, column=0, sticky="w", pady=4, padx=(0, 12))

        ttk.Entry(body, textvariable=self.name_var, width=40).grid(row=0, column=1, sticky="ew", pady=4)
        ttk.Entry(body, textvariable=self.target_var, width=40).grid(row=1, column=1, sticky="ew", pady=4)

        self.account_combo = ttk.Combobox(body, state="readonly", width=37, values=["(Aucun)"] + [a.name for a in accounts])
        self.account_combo.grid(row=2, column=1, sticky="ew", pady=4)
        if goal and goal.account_id:
            idx = next((i + 1 for i, a in enumerate(accounts) if a.id == goal.account_id), 0)
        else:
            idx = 0
        self.account_combo.current(idx)

        ttk.Entry(body, textvariable=self.start_var, width=40).grid(row=3, column=1, sticky="ew", pady=4)
        ttk.Entry(body, textvariable=self.deadline_var, width=40).grid(row=4, column=1, sticky="ew", pady=4)
        ttk.Entry(body, textvariable=self.desc_var, width=40).grid(row=5, column=1, sticky="ew", pady=4)

        status_labels = {"active": "Actif", "completed": "Atteint", "cancelled": "Annulé"}
        self._status_keys = list(status_labels.keys())
        self.status_combo = ttk.Combobox(body, state="readonly", width=37, values=[status_labels[k] for k in self._status_keys])
        self.status_combo.grid(row=6, column=1, sticky="ew", pady=4)
        self.status_combo.current(self._status_keys.index(self.status_var.get()) if self.status_var.get() in self._status_keys else 0)

        btns = ttk.Frame(body)
        btns.grid(row=7, column=0, columnspan=2, sticky="e", pady=(16, 0))
        ttk.Button(btns, text="Annuler", command=self.destroy).pack(side="right")
        ttk.Button(btns, text="Enregistrer", command=self._submit).pack(side="right", padx=(0, 8))
        self.bind("<Return>", lambda _e: self._submit())
        self.bind("<Escape>", lambda _e: self.destroy())

    def _submit(self) -> None:
        try:
            target = int(self.target_var.get().strip().replace(" ", ""))
        except ValueError:
            messagebox.showerror("Validation", "Le montant cible doit être un entier.", parent=self)
            return
        acc_idx = self.account_combo.current()
        account_id = self._accounts[acc_idx - 1].id if acc_idx > 0 else None
        self.result = {
            "name": self.name_var.get(),
            "target_amount": target,
            "start_date": self.start_var.get(),
            "deadline": self.deadline_var.get().strip() or None,
            "account_id": account_id,
            "description": self.desc_var.get(),
            "status": self._status_keys[self.status_combo.current()],
        }
        self.destroy()


class MovementDialog(tk.Toplevel):
    def __init__(self, master, goal):
        super().__init__(master)
        self.title(f"Mouvement d'épargne — {goal.name}")
        self.resizable(False, False)
        self.transient(master.winfo_toplevel())
        self.grab_set()
        self.result = None
        self.goal = goal

        accounts = account_service.list_accounts(include_inactive=False)
        # exclure le compte épargne lui-même du choix externe
        self._accounts = [a for a in accounts if a.id != goal.account_id]

        self.type_var = tk.StringVar(value="deposit")
        self.amount_var = tk.StringVar()
        self.date_var = tk.StringVar(value=today_str())
        self.note_var = tk.StringVar()

        body = ttk.Frame(self, padding=16)
        body.pack(fill="both", expand=True)

        ttk.Label(body, text=f"Objectif: {goal.name}").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 8))
        ttk.Label(body, text="Type *").grid(row=1, column=0, sticky="w", pady=4, padx=(0, 12))
        self.type_combo = ttk.Combobox(body, state="readonly", width=37, values=["Dépôt (vers épargne)", "Retrait (depuis épargne)"])
        self.type_combo.current(0)
        self.type_combo.grid(row=1, column=1, sticky="ew", pady=4)

        ttk.Label(body, text=f"Montant ({get_currency()}) *").grid(row=2, column=0, sticky="w", pady=4, padx=(0, 12))
        ttk.Entry(body, textvariable=self.amount_var, width=40).grid(row=2, column=1, sticky="ew", pady=4)

        ttk.Label(body, text="Date (JJ/MM/AAAA) *").grid(row=3, column=0, sticky="w", pady=4, padx=(0, 12))
        ttk.Entry(body, textvariable=self.date_var, width=40).grid(row=3, column=1, sticky="ew", pady=4)

        ttk.Label(body, text="Compte externe (transfert)").grid(row=4, column=0, sticky="w", pady=4, padx=(0, 12))
        self.account_combo = ttk.Combobox(body, state="readonly", width=37, values=["(Aucun / suivi manuel)"] + [a.name for a in self._accounts])
        self.account_combo.current(0)
        self.account_combo.grid(row=4, column=1, sticky="ew", pady=4)

        ttk.Label(body, text="Note").grid(row=5, column=0, sticky="w", pady=4, padx=(0, 12))
        ttk.Entry(body, textvariable=self.note_var, width=40).grid(row=5, column=1, sticky="ew", pady=4)

        if goal.account_id:
            ttk.Label(body, text="Un transfert interne sera créé (pas une dépense).", foreground="#065f46").grid(row=6, column=0, columnspan=2, sticky="w", pady=(8, 0))
        else:
            ttk.Label(body, text="Objectif sans compte épargne associé: mouvement de suivi uniquement.", foreground="#92400e").grid(row=6, column=0, columnspan=2, sticky="w", pady=(8, 0))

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
        movement_type = "deposit" if self.type_combo.current() == 0 else "withdraw"
        acc_idx = self.account_combo.current()
        account_id = self._accounts[acc_idx - 1].id if acc_idx > 0 else None
        self.result = {
            "goal_id": self.goal.id,
            "movement_type": movement_type,
            "amount": amount,
            "movement_date": self.date_var.get(),
            "account_id": account_id,
            "note": self.note_var.get(),
        }
        self.destroy()


class SavingsView(BaseView):
    title = "Épargne"
    subtitle = "Créez et suivez vos objectifs d'épargne."

    def __init__(self, master, app, **kwargs):
        super().__init__(master, app, **kwargs)
        self._build()
        self.refresh()

    def _build(self) -> None:
        toolbar = ttk.Frame(self, style="Content.TFrame")
        toolbar.pack(fill="x", pady=(0, 10))
        ttk.Button(toolbar, text="＋ Nouvel objectif", command=self._create_goal).pack(side="left")
        ttk.Button(toolbar, text="Modifier", command=self._edit_goal).pack(side="left", padx=6)
        ttk.Button(toolbar, text="Dépôt / Retrait", command=self._add_movement).pack(side="left")
        ttk.Button(toolbar, text="Historique", command=self._show_history).pack(side="left", padx=6)
        ttk.Button(toolbar, text="Supprimer", command=self._delete_goal).pack(side="left")
        ttk.Button(toolbar, text="Rafraîchir", command=self.refresh).pack(side="left", padx=6)

        frame = ttk.Frame(self, style="Content.TFrame")
        frame.pack(fill="both", expand=True)

        cols = ("name", "target", "current", "remaining", "progress", "deadline", "status")
        self.tree = ttk.Treeview(frame, columns=cols, show="headings", height=16)
        for col, label, w, anchor in [
            ("name", "Objectif", 220, "w"),
            ("target", "Cible", 120, "e"),
            ("current", "Épargné", 120, "e"),
            ("remaining", "Restant", 120, "e"),
            ("progress", "Progression", 100, "e"),
            ("deadline", "Échéance", 100, "w"),
            ("status", "Statut", 90, "w"),
        ]:
            self.tree.heading(col, text=label)
            self.tree.column(col, width=w, anchor=anchor)
        vsb = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        self.tree.bind("<Double-1>", lambda _e: self._edit_goal())

        self.summary_var = tk.StringVar(value="")
        ttk.Label(self, textvariable=self.summary_var, style="Muted.TLabel").pack(anchor="w", pady=(8, 0))

    def on_show(self) -> None:
        self.refresh()

    def refresh(self) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)
        goals = savings_service.list_goals(include_done=True)
        total_saved = sum(g.current_amount for g in goals if g.status == "active")
        for g in goals:
            self.tree.insert("", "end", iid=str(g.id), values=(
                g.name,
                format_amount(g.target_amount),
                format_amount(g.current_amount),
                format_amount(g.remaining_amount),
                f"{g.progress_percent:.1f} %",
                format_date(g.deadline) if g.deadline else "—",
                g.status_label,
            ))
        self.summary_var.set(f"{len(goals)} objectif(s) • Total épargné (actifs) : {format_amount(total_saved)}")

    def _selected_id(self):
        sel = self.tree.selection()
        if not sel:
            self.app.show_message("Sélection requise", "Veuillez sélectionner un objectif.", "warning")
            return None
        return int(sel[0])

    def _create_goal(self) -> None:
        dialog = GoalFormDialog(self, "Nouvel objectif d'épargne")
        self.wait_window(dialog)
        if not dialog.result:
            return
        try:
            savings_service.create_goal(**dialog.result)
            self.refresh()
        except Exception as exc:
            self.app.show_message("Erreur", str(exc), "error")

    def _edit_goal(self) -> None:
        goal_id = self._selected_id()
        if goal_id is None:
            return
        goal = savings_service.get_goal(goal_id)
        if not goal:
            self.refresh()
            return
        dialog = GoalFormDialog(self, "Modifier l'objectif", goal=goal)
        self.wait_window(dialog)
        if not dialog.result:
            return
        try:
            savings_service.update_goal(goal_id, **dialog.result)
            self.refresh()
        except Exception as exc:
            self.app.show_message("Erreur", str(exc), "error")

    def _delete_goal(self) -> None:
        goal_id = self._selected_id()
        if goal_id is None:
            return
        goal = savings_service.get_goal(goal_id)
        if not goal:
            self.refresh()
            return
        if not self.app.confirm("Confirmation", f"Supprimer l'objectif « {goal.name} » ?\nL'historique des mouvements sera aussi supprimé."):
            return
        try:
            savings_service.delete_goal(goal_id)
            self.refresh()
        except Exception as exc:
            self.app.show_message("Erreur", str(exc), "error")

    def _add_movement(self) -> None:
        goal_id = self._selected_id()
        if goal_id is None:
            return
        goal = savings_service.get_goal(goal_id)
        if not goal:
            self.refresh()
            return
        dialog = MovementDialog(self, goal)
        self.wait_window(dialog)
        if not dialog.result:
            return
        try:
            savings_service.add_movement(**dialog.result)
            self.refresh()
            self.app.show_message("Succès", "Mouvement d'épargne enregistré.")
        except Exception as exc:
            self.app.show_message("Erreur", str(exc), "error")

    def _show_history(self) -> None:
        goal_id = self._selected_id()
        if goal_id is None:
            return
        goal = savings_service.get_goal(goal_id)
        if not goal:
            self.refresh()
            return
        movements = savings_service.list_movements(goal_id)

        win = tk.Toplevel(self)
        win.title(f"Historique — {goal.name}")
        win.geometry("760x420")
        win.transient(self.winfo_toplevel())

        frame = ttk.Frame(win, padding=12)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text=f"Historique des mouvements — {goal.name}", font=("TkDefaultFont", 12, "bold")).pack(anchor="w", pady=(0, 8))

        cols = ("date", "type", "amount", "account", "note")
        tree = ttk.Treeview(frame, columns=cols, show="headings")
        for col, label, w, anchor in [("date", "Date", 100, "w"), ("type", "Type", 100, "w"), ("amount", "Montant", 120, "e"), ("account", "Compte", 160, "w"), ("note", "Note", 220, "w")]:
            tree.heading(col, text=label)
            tree.column(col, width=w, anchor=anchor)
        vsb = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=vsb.set)
        tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        for m in movements:
            label = "Dépôt" if m.movement_type == "deposit" else "Retrait"
            signed = m.amount if m.movement_type == "deposit" else -m.amount
            tree.insert("", "end", values=(format_date(m.movement_date), label, format_amount(signed), m.account_name or "—", m.note or ""))
