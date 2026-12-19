"""Fenêtre principale de TrésoPerso."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from components.header import Header
from components.sidebar import Sidebar
from config import (
    APP_TITLE,
    NAV_ITEMS,
    SIDEBAR_WIDTH,
    WINDOW_MIN_HEIGHT,
    WINDOW_MIN_WIDTH,
)
from views.accounts_view import AccountsView
from views.budgets_view import BudgetsView
from views.categories_view import CategoriesView
from views.dashboard_view import DashboardView
from views.debts_view import DebtsView
from views.expense_view import ExpenseView
from views.income_view import IncomeView
from views.reports_view import ReportsView
from views.savings_view import SavingsView
from views.settings_view import SettingsView
from views.transactions_view import TransactionsView


VIEW_CLASSES = {
    "dashboard": DashboardView,
    "accounts": AccountsView,
    "income": IncomeView,
    "expenses": ExpenseView,
    "savings": SavingsView,
    "debts": DebtsView,
    "budgets": BudgetsView,
    "transactions": TransactionsView,
    "categories": CategoriesView,
    "reports": ReportsView,
    "settings": SettingsView,
}


class MainWindow:
    """Assemble la fenêtre principale et la navigation."""

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.minsize(WINDOW_MIN_WIDTH, WINDOW_MIN_HEIGHT)
        self.root.geometry(f"{WINDOW_MIN_WIDTH}x{WINDOW_MIN_HEIGHT}")
        self.root.configure(bg="#f3f4f6")

        self._views: dict[str, ttk.Frame] = {}
        self._current_key: str | None = None

        self._setup_styles()
        self._build_layout()
        self.navigate("dashboard")

    # ------------------------------------------------------------------
    # Styles
    # ------------------------------------------------------------------
    def _setup_styles(self) -> None:
        style = ttk.Style(self.root)
        # Utiliser un thème disponible qui se prête bien à la personnalisation
        available = style.theme_names()
        for preferred in ("clam", "alt", "default"):
            if preferred in available:
                style.theme_use(preferred)
                break

        bg = "#f3f4f6"
        surface = "#ffffff"
        sidebar_bg = "#1f2937"
        text = "#111827"
        muted = "#6b7280"
        primary = "#0f766e"

        self.root.option_add("*Font", "TkDefaultFont 10")

        style.configure("App.TFrame", background=bg)
        style.configure("Content.TFrame", background=bg)
        style.configure("Card.TFrame", background=surface, relief="flat")
        style.configure("Sidebar.TFrame", background=sidebar_bg)
        style.configure("Header.TFrame", background=surface)

        style.configure("HeaderTitle.TLabel", background=surface, foreground=text, font=("TkDefaultFont", 16, "bold"))
        style.configure("HeaderSubtitle.TLabel", background=surface, foreground=muted, font=("TkDefaultFont", 10))
        style.configure("HeaderDate.TLabel", background=surface, foreground=muted, font=("TkDefaultFont", 10))

        style.configure("SidebarTitle.TLabel", background=sidebar_bg, foreground="#ffffff", font=("TkDefaultFont", 16, "bold"))
        style.configure("SidebarSlogan.TLabel", background=sidebar_bg, foreground="#9ca3af", font=("TkDefaultFont", 9))
        style.configure("SidebarFooter.TLabel", background=sidebar_bg, foreground="#9ca3af", font=("TkDefaultFont", 9))

        style.configure("CardTitle.TLabel", background=surface, foreground=text, font=("TkDefaultFont", 13, "bold"))
        style.configure("CardLabel.TLabel", background=surface, foreground=muted, font=("TkDefaultFont", 10))
        style.configure("CardValue.TLabel", background=surface, foreground=text, font=("TkDefaultFont", 18, "bold"))
        style.configure("Muted.TLabel", background=surface, foreground=muted, font=("TkDefaultFont", 10))
        style.configure("PlaceholderIcon.TLabel", background=surface, foreground=primary, font=("TkDefaultFont", 28))

        # Boutons par défaut
        style.configure("Primary.TButton", padding=(12, 8))
        style.configure("TButton", padding=(10, 6))

        # Table
        style.configure("Treeview", rowheight=28, font=("TkDefaultFont", 10))
        style.configure("Treeview.Heading", font=("TkDefaultFont", 10, "bold"))

    # ------------------------------------------------------------------
    # Layout
    # ------------------------------------------------------------------
    def _build_layout(self) -> None:
        self.root.columnconfigure(1, weight=1)
        self.root.rowconfigure(0, weight=1)

        # Sidebar
        self.sidebar = Sidebar(self.root, on_navigate=self.navigate)
        self.sidebar.grid(row=0, column=0, sticky="nsw")

        # Zone principale
        main = ttk.Frame(self.root, style="App.TFrame")
        main.grid(row=0, column=1, sticky="nsew")
        main.rowconfigure(2, weight=1)
        main.columnconfigure(0, weight=1)

        self.header = Header(main)
        self.header.grid(row=0, column=0, sticky="ew")

        sep = ttk.Separator(main, orient="horizontal")
        sep.grid(row=1, column=0, sticky="ew")

        # Conteneur de vues
        self.content = ttk.Frame(main, style="Content.TFrame")
        self.content.grid(row=2, column=0, sticky="nsew")
        self.content.rowconfigure(0, weight=1)
        self.content.columnconfigure(0, weight=1)

        # Forcer la largeur sidebar
        self.root.grid_columnconfigure(0, minsize=SIDEBAR_WIDTH)

    # ------------------------------------------------------------------
    # Navigation
    # ------------------------------------------------------------------
    def navigate(self, key: str) -> None:
        if key not in VIEW_CLASSES:
            return
        if key == self._current_key:
            return

        # Masquer la vue actuelle
        if self._current_key and self._current_key in self._views:
            self._views[self._current_key].grid_forget()

        # Créer la vue si nécessaire (lazy)
        if key not in self._views:
            view_class = VIEW_CLASSES[key]
            view = view_class(self.content, app=self)
            view.grid(row=0, column=0, sticky="nsew")
            self._views[key] = view
        else:
            view = self._views[key]
            view.grid(row=0, column=0, sticky="nsew")

        self._current_key = key
        self.sidebar.set_active(key)

        # Mettre à jour l'en-tête
        nav_label = next((label for k, label, _ in NAV_ITEMS if k == key), view.title)
        subtitle = getattr(view, "subtitle", "")
        self.header.set_title(nav_label, subtitle)

        # Hook de la vue
        if hasattr(view, "on_show"):
            view.on_show()

    def get_view(self, key: str):
        return self._views.get(key)

    def show_message(self, title: str, message: str, kind: str = "info") -> None:
        from tkinter import messagebox

        if kind == "error":
            messagebox.showerror(title, message, parent=self.root)
        elif kind == "warning":
            messagebox.showwarning(title, message, parent=self.root)
        else:
            messagebox.showinfo(title, message, parent=self.root)

    def confirm(self, title: str, message: str) -> bool:
        from tkinter import messagebox

        return messagebox.askyesno(title, message, parent=self.root)
