"""Vue Catégories."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from models.category import CATEGORY_TYPES
from services import category_service
from views.base_view import BaseView


class CategoryFormDialog(tk.Toplevel):
    def __init__(self, master, title: str, category=None):
        super().__init__(master)
        self.title(title)
        self.resizable(False, False)
        self.transient(master.winfo_toplevel())
        self.grab_set()
        self.result = None

        self.name_var = tk.StringVar(value=category.name if category else "")
        self.description_var = tk.StringVar(value=category.description or "" if category else "")

        body = ttk.Frame(self, padding=16)
        body.pack(fill="both", expand=True)

        ttk.Label(body, text="Nom *").grid(row=0, column=0, sticky="w", pady=4, padx=(0, 12))
        ttk.Entry(body, textvariable=self.name_var, width=36).grid(row=0, column=1, sticky="ew", pady=4)

        ttk.Label(body, text="Type *").grid(row=1, column=0, sticky="w", pady=4, padx=(0, 12))
        self._type_keys = list(CATEGORY_TYPES.keys())
        self._type_labels = [CATEGORY_TYPES[k] for k in self._type_keys]
        self._type_display = ttk.Combobox(body, state="readonly", width=34, values=self._type_labels)
        if category and category.category_type in self._type_keys:
            self._type_display.current(self._type_keys.index(category.category_type))
        else:
            self._type_display.current(0)
        self._type_display.grid(row=1, column=1, sticky="ew", pady=4)

        ttk.Label(body, text="Description").grid(row=2, column=0, sticky="w", pady=4, padx=(0, 12))
        ttk.Entry(body, textvariable=self.description_var, width=36).grid(row=2, column=1, sticky="ew", pady=4)

        btns = ttk.Frame(body)
        btns.grid(row=3, column=0, columnspan=2, sticky="e", pady=(16, 0))
        ttk.Button(btns, text="Annuler", command=self.destroy).pack(side="right")
        ttk.Button(btns, text="Enregistrer", command=self._submit).pack(side="right", padx=(0, 8))

        self.bind("<Return>", lambda _e: self._submit())
        self.bind("<Escape>", lambda _e: self.destroy())

    def _submit(self) -> None:
        idx = self._type_display.current()
        if idx < 0:
            return
        self.result = {
            "name": self.name_var.get(),
            "category_type": self._type_keys[idx],
            "description": self.description_var.get(),
        }
        self.destroy()


class CategoriesView(BaseView):
    title = "Catégories"
    subtitle = "Personnalisez les catégories de revenus et de dépenses."

    def __init__(self, master, app, **kwargs):
        super().__init__(master, app, **kwargs)
        self._type_filter = tk.StringVar(value="all")
        self._build()
        self.refresh()

    def _build(self) -> None:
        toolbar = ttk.Frame(self, style="Content.TFrame")
        toolbar.pack(fill="x", pady=(0, 10))

        ttk.Button(toolbar, text="＋ Nouvelle catégorie", command=self._create).pack(side="left")
        ttk.Button(toolbar, text="Modifier", command=self._edit).pack(side="left", padx=6)
        ttk.Button(toolbar, text="Supprimer", command=self._delete).pack(side="left")
        ttk.Button(toolbar, text="Rafraîchir", command=self.refresh).pack(side="left", padx=6)

        ttk.Label(toolbar, text="Filtre :").pack(side="right", padx=(0, 6))
        filter_combo = ttk.Combobox(
            toolbar,
            state="readonly",
            width=16,
            values=["Toutes", "Revenus", "Dépenses"],
        )
        filter_combo.current(0)
        filter_combo.pack(side="right")
        self._filter_combo = filter_combo
        filter_combo.bind("<<ComboboxSelected>>", lambda _e: self.refresh())

        table_frame = ttk.Frame(self, style="Content.TFrame")
        table_frame.pack(fill="both", expand=True)

        columns = ("name", "type", "description")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=18)
        self.tree.heading("name", text="Nom")
        self.tree.heading("type", text="Type")
        self.tree.heading("description", text="Description")
        self.tree.column("name", width=260, anchor="w")
        self.tree.column("type", width=120, anchor="w")
        self.tree.column("description", width=420, anchor="w")

        vsb = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        self.tree.bind("<Double-1>", lambda _e: self._edit())

        self.count_var = tk.StringVar(value="")
        ttk.Label(self, textvariable=self.count_var, style="Muted.TLabel").pack(anchor="w", pady=(8, 0))

    def on_show(self) -> None:
        self.refresh()

    def _selected_filter_type(self) -> str | None:
        idx = self._filter_combo.current()
        if idx == 1:
            return "income"
        if idx == 2:
            return "expense"
        return None

    def refresh(self) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)

        cat_type = self._selected_filter_type()
        categories = category_service.list_categories(category_type=cat_type)
        for cat in categories:
            self.tree.insert(
                "",
                "end",
                iid=str(cat.id),
                values=(cat.name, cat.type_label, cat.description or "—"),
            )
        self.count_var.set(f"{len(categories)} catégorie(s)")

    def _selected_id(self) -> int | None:
        sel = self.tree.selection()
        if not sel:
            self.app.show_message("Sélection requise", "Veuillez sélectionner une catégorie.", "warning")
            return None
        return int(sel[0])

    def _create(self) -> None:
        dialog = CategoryFormDialog(self, "Nouvelle catégorie")
        self.wait_window(dialog)
        if not dialog.result:
            return
        try:
            category_service.create_category(**dialog.result)
            self.refresh()
            self.app.show_message("Succès", "Catégorie créée avec succès.")
        except Exception as exc:
            self.app.show_message("Erreur", str(exc), "error")

    def _edit(self) -> None:
        category_id = self._selected_id()
        if category_id is None:
            return
        category = category_service.get_category(category_id)
        if category is None:
            self.app.show_message("Erreur", "Catégorie introuvable.", "error")
            self.refresh()
            return
        dialog = CategoryFormDialog(self, "Modifier la catégorie", category=category)
        self.wait_window(dialog)
        if not dialog.result:
            return
        try:
            category_service.update_category(category_id, **dialog.result)
            self.refresh()
            self.app.show_message("Succès", "Catégorie modifiée avec succès.")
        except Exception as exc:
            self.app.show_message("Erreur", str(exc), "error")

    def _delete(self) -> None:
        category_id = self._selected_id()
        if category_id is None:
            return
        category = category_service.get_category(category_id)
        if category is None:
            self.refresh()
            return
        if not self.app.confirm(
            "Confirmation de suppression",
            f"Supprimer la catégorie « {category.name} » ?\n\n"
            "La suppression est refusée si la catégorie est déjà utilisée.",
        ):
            return
        try:
            category_service.delete_category(category_id)
            self.refresh()
            self.app.show_message("Succès", "Catégorie supprimée.")
        except Exception as exc:
            self.app.show_message("Erreur", str(exc), "error")
