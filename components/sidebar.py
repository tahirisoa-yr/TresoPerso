"""Barre de navigation latérale."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Callable

from config import APP_NAME, APP_SLOGAN, NAV_ITEMS, SIDEBAR_WIDTH


class Sidebar(ttk.Frame):
    """Navigation principale de l'application."""

    def __init__(self, master: tk.Misc, on_navigate: Callable[[str], None], **kwargs):
        super().__init__(master, width=SIDEBAR_WIDTH, **kwargs)
        self.on_navigate = on_navigate
        self._buttons: dict[str, tk.Widget] = {}
        self._active_key: str | None = None

        self.grid_propagate(False)
        self.configure(style="Sidebar.TFrame")

        self._build()

    def _build(self) -> None:
        # En-tête / marque
        brand = ttk.Frame(self, style="Sidebar.TFrame", padding=(16, 20, 16, 16))
        brand.pack(fill="x")

        title = ttk.Label(brand, text=f"💰 {APP_NAME}", style="SidebarTitle.TLabel")
        title.pack(anchor="w")

        slogan = ttk.Label(
            brand,
            text=APP_SLOGAN,
            style="SidebarSlogan.TLabel",
            wraplength=SIDEBAR_WIDTH - 32,
            justify="left",
        )
        slogan.pack(anchor="w", pady=(4, 0))

        ttk.Separator(self, orient="horizontal").pack(fill="x", padx=12, pady=(0, 8))

        # Navigation
        nav_frame = ttk.Frame(self, style="Sidebar.TFrame", padding=(8, 0, 8, 8))
        nav_frame.pack(fill="both", expand=True)

        for key, label, icon in NAV_ITEMS:
            btn = tk.Button(
                nav_frame,
                text=f"  {icon}   {label}",
                anchor="w",
                relief="flat",
                bd=0,
                padx=10,
                pady=8,
                cursor="hand2",
                font=("TkDefaultFont", 10),
                bg="#1f2937",
                fg="#d1d5db",
                activebackground="#374151",
                activeforeground="#ffffff",
                highlightthickness=0,
                command=lambda k=key: self._handle_click(k),
            )
            btn.pack(fill="x", pady=2)
            self._buttons[key] = btn

        # Pied
        footer = ttk.Frame(self, style="Sidebar.TFrame", padding=(16, 8, 16, 16))
        footer.pack(fill="x", side="bottom")
        ttk.Label(
            footer,
            text="v0.1.0 • Hors ligne",
            style="SidebarFooter.TLabel",
        ).pack(anchor="w")

    def _handle_click(self, key: str) -> None:
        self.set_active(key)
        self.on_navigate(key)

    def set_active(self, key: str) -> None:
        self._active_key = key
        for k, btn in self._buttons.items():
            if not isinstance(btn, tk.Button):
                continue
            if k == key:
                btn.configure(bg="#0f766e", fg="#ffffff", activebackground="#115e59")
            else:
                btn.configure(bg="#1f2937", fg="#d1d5db", activebackground="#374151")

    @property
    def active_key(self) -> str | None:
        return self._active_key
