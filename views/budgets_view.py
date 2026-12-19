"""Vue Budgets."""

from __future__ import annotations

import calendar
import tkinter as tk
from datetime import date
from tkinter import messagebox, ttk

from services import budget_service, category_service
from services.settings_service import get_currency
from utils.currency import format_amount
from views.base_view import BaseView


class BudgetFormDialog(tk.Toplevel):
    def __init__(self, master, title: str, budget=None, default_month=None, default_year=None):
        super().__init__(master)
        self.title(title)
        self.resizable(False, False)
        self.transient(master.winfo_toplevel())
        self.grab_set()
        self.result = None

        categories = category_service.list_categories(category_type="expense")
        self._categories = categories

        today = date.today()
        month = budget.month if budget else (default_month or today.month)
        year = budget.year if budget else (default_year or today.year)

        self.amount_var = tk.StringVar(value=str(budget.amount) if budget else "")
        self.month_var = tk.StringVar(value=str(month))
        self.year_var = tk.StringVar(value=str(year))

        body = ttk.Frame(self, padding=16)
        body.pack(fill="both", expand=True)

        ttk.Label(body, text="Catégorie (vide = budget global)").grid(row=0, column=0, sticky="w", pady=4, padx=(0, 12))
        self.cat_combo = ttk.Combobox(body, state="readonly", width=37, values=["(Budget global)"] + [c.name for c in categories])
        if budget and budget.category_id:
            idx = next((i + 1 for i, c in enumerate(categories) if c.id == budget.category_id), 0)
        else:
            idx = 0
        self.cat_combo.current(idx)
        self.cat_combo.grid(row=0, column=1, sticky="ew", pady=4)

        ttk.Label(body, text=f"Montant ({get_currency()}) *").grid(row=1, column=0, sticky="w", pady=4, padx=(0, 12))
        ttk.Entry(body, textvariable=self.amount_var, width=40).grid(row=1, column=1, sticky="ew", pady=4)

        ttk.Label(body, text="Mois (1-12) *").grid(row=2, column=0, sticky="w", pady=4, padx=(0, 12))
        ttk.Entry(body, textvariable=self.month_var, width=40).grid(row=2, column=1, sticky="ew", pady=4)

        ttk.Label(body, text="Année *").grid(row=3, column=0, sticky="w", pady=4, padx=(0, 12))
        ttk.Entry(body, textvariable=self.year_var, width=40).grid(row=3, column=1, sticky="ew", pady=4)

        btns = ttk.Frame(body)
        btns.grid(row=4, column=0, columnspan=2, sticky="e", pady=(16, 0))
        ttk.Button(btns, text="Annuler", command=self.destroy).pack(side="right")
        ttk.Button(btns, text="Enregistrer", command=self._submit).pack(side="right", padx=(0, 8))

    def _submit(self) -> None:
        try:
            amount = int(self.amount_var.get().strip().replace(" ", ""))
            month = int(self.month_var.get().strip())
            year = int(self.year_var.get().strip())
        except ValueError:
            messagebox.showerror("Validation", "Montant, mois et année doivent être des nombres.", parent=self)
            return
        cat_idx = self.cat_combo.current()
        category_id = self._categories[cat_idx - 1].id if cat_idx > 0 else None
        self.result = {"category_id": category_id, "amount": amount, "month": month, "year": year}
        self.destroy()


class BudgetsView(BaseView):
    title = "Budgets"
    subtitle = "Définissez et suivez vos budgets mensuels par catégorie."

    def __init__(self, master, app, **kwargs):
        super().__init__(master, app, **kwargs)
        today = date.today()
        self.month_var = tk.StringVar(value=str(today.month))
        self.year_var = tk.StringVar(value=str(today.year))
        self._build()
        self.refresh()

    def _build(self) -> None:
        toolbar = ttk.Frame(self, style="Content.TFrame")
        toolbar.pack(fill="x", pady=(0, 10))
        ttk.Button(toolbar, text="＋ Nouveau budget", command=self._create).pack(side="left")
        ttk.Button(toolbar, text="Modifier", command=self._edit).pack(side="left", padx=6)
        ttk.Button(toolbar, text="Supprimer", command=self._delete).pack(side="left")
        ttk.Button(toolbar, text="Rafraîchir", command=self.refresh).pack(side="left", padx=6)

        ttk.Label(toolbar, text="Mois:").pack(side="left", padx=(20, 4))
        month_combo = ttk.Combobox(toolbar, textvariable=self.month_var, width=5, state="readonly", values=[str(i) for i in range(1, 13)])
        month_combo.pack(side="left")
        month_combo.bind("<<ComboboxSelected>>", lambda _e: self.refresh())
        ttk.Label(toolbar, text="Année:").pack(side="left", padx=(8, 4))
        year_entry = ttk.Entry(toolbar, textvariable=self.year_var, width=8)
        year_entry.pack(side="left")
        year_entry.bind("<Return>", lambda _e: self.refresh())
        ttk.Button(toolbar, text="Afficher", command=self.refresh).pack(side="left", padx=6)

        # Liste
        frame = ttk.Frame(self, style="Content.TFrame")
        frame.pack(fill="both", expand=True)

        cols = ("name", "budget", "spent", "remaining", "progress", "status")
        self.tree = ttk.Treeview(frame, columns=cols, show="headings", height=14)
        for col, label, w, anchor in [
            ("name", "Catégorie / Global", 220, "w"),
            ("budget", "Budget", 120, "e"),
            ("spent", "Dépensé", 120, "e"),
            ("remaining", "Restant", 120, "e"),
            ("progress", "Progression", 100, "e"),
            ("status", "État", 120, "w"),
        ]:
            self.tree.heading(col, text=label)
            self.tree.column(col, width=w, anchor=anchor)
        vsb = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        self.tree.bind("<Double-1>", lambda _e: self._edit())

        # Barre de progression visuelle pour la sélection
        prog_frame = ttk.Frame(self, style="Card.TFrame", padding=12)
        prog_frame.pack(fill="x", pady=(10, 0))
        self.progress_label = tk.StringVar(value="Sélectionnez un budget pour voir la progression.")
        ttk.Label(prog_frame, textvariable=self.progress_label, style="Muted.TLabel").pack(anchor="w")
        self.progress = ttk.Progressbar(prog_frame, orient="horizontal", mode="determinate", maximum=100)
        self.progress.pack(fill="x", pady=(8, 0))
        self.tree.bind("<<TreeviewSelect>>", lambda _e: self._update_progress())

        self.summary_var = tk.StringVar(value="")
        ttk.Label(self, textvariable=self.summary_var, style="Muted.TLabel").pack(anchor="w", pady=(8, 0))

    def on_show(self) -> None:
        self.refresh()

    def _period(self) -> tuple[int, int]:
        try:
            month = int(self.month_var.get())
            year = int(self.year_var.get())
        except ValueError:
            t = date.today()
            return t.month, t.year
        return month, year

    def refresh(self) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)
        month, year = self._period()
        try:
            budgets = budget_service.list_budgets(month=month, year=year)
        except Exception as exc:
            self.app.show_message("Erreur", str(exc), "error")
            return

        exceeded = 0
        for b in budgets:
            status = "Dépassé" if b.is_exceeded else "OK"
            if b.is_exceeded:
                exceeded += 1
            self.tree.insert("", "end", iid=str(b.id), values=(
                b.label,
                format_amount(b.amount),
                format_amount(b.spent_amount),
                format_amount(b.remaining_amount),
                f"{b.progress_percent:.1f} %",
                status,
            ))
        month_name = calendar.month_name[month] if 1 <= month <= 12 else str(month)
        self.summary_var.set(f"{len(budgets)} budget(s) pour {month_name} {year} • {exceeded} dépassé(s)")
        self._update_progress()

    def _selected_id(self):
        sel = self.tree.selection()
        if not sel:
            self.app.show_message("Sélection requise", "Veuillez sélectionner un budget.", "warning")
            return None
        return int(sel[0])

    def _update_progress(self) -> None:
        sel = self.tree.selection()
        if not sel:
            self.progress["value"] = 0
            self.progress_label.set("Sélectionnez un budget pour voir la progression.")
            return
        budget = budget_service.get_budget(int(sel[0]))
        if not budget:
            return
        pct = min(budget.progress_percent, 100.0)
        self.progress["value"] = pct
        state = "DÉPASSÉ" if budget.is_exceeded else "Sous contrôle"
        self.progress_label.set(
            f"{budget.label} — {format_amount(budget.spent_amount)} / {format_amount(budget.amount)} ({budget.progress_percent:.1f} %) — {state}"
        )

    def _create(self) -> None:
        month, year = self._period()
        dialog = BudgetFormDialog(self, "Nouveau budget", default_month=month, default_year=year)
        self.wait_window(dialog)
        if not dialog.result:
            return
        try:
            budget_service.create_budget(**dialog.result)
            self.refresh()
        except Exception as exc:
            self.app.show_message("Erreur", str(exc), "error")

    def _edit(self) -> None:
        bid = self._selected_id()
        if bid is None:
            return
        budget = budget_service.get_budget(bid)
        if not budget:
            self.refresh()
            return
        dialog = BudgetFormDialog(self, "Modifier le budget", budget=budget)
        self.wait_window(dialog)
        if not dialog.result:
            return
        try:
            budget_service.update_budget(bid, **dialog.result)
            self.refresh()
        except Exception as exc:
            self.app.show_message("Erreur", str(exc), "error")

    def _delete(self) -> None:
        bid = self._selected_id()
        if bid is None:
            return
        if not self.app.confirm("Confirmation", "Supprimer ce budget ?"):
            return
        try:
            budget_service.delete_budget(bid)
            self.refresh()
        except Exception as exc:
            self.app.show_message("Erreur", str(exc), "error")
