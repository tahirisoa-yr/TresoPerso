"""En-tête de page."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from utils.date_utils import today_str


class Header(ttk.Frame):
    """Affiche le titre de la vue active et des informations contextuelles."""

    def __init__(self, master: tk.Misc, **kwargs):
        super().__init__(master, style="Header.TFrame", padding=(20, 14, 20, 14), **kwargs)
        self._title_var = tk.StringVar(value="Tableau de bord")
        self._subtitle_var = tk.StringVar(value="Vue d'ensemble de votre situation financière")

        title = ttk.Label(self, textvariable=self._title_var, style="HeaderTitle.TLabel")
        title.pack(anchor="w")

        subtitle = ttk.Label(
            self,
            textvariable=self._subtitle_var,
            style="HeaderSubtitle.TLabel",
        )
        subtitle.pack(anchor="w", pady=(2, 0))

        # Date à droite
        self._date_label = ttk.Label(self, text=f"Aujourd'hui : {today_str()}", style="HeaderDate.TLabel")
        self._date_label.place(relx=1.0, rely=0.5, anchor="e")

    def set_title(self, title: str, subtitle: str = "") -> None:
        self._title_var.set(title)
        self._subtitle_var.set(subtitle)
        self._date_label.configure(text=f"Aujourd'hui : {today_str()}")
