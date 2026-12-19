"""Vue de base pour les écrans de l'application."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk


class BaseView(ttk.Frame):
    """Base commune pour toutes les vues.

    Chaque vue reçoit un `app` (MainWindow) pour accéder aux services/navigation.
    """

    title: str = "Vue"
    subtitle: str = ""

    def __init__(self, master: tk.Misc, app, **kwargs):
        super().__init__(master, style="Content.TFrame", padding=20, **kwargs)
        self.app = app

    def on_show(self) -> None:
        """Appelé quand la vue devient active."""
        pass

    def refresh(self) -> None:
        """Recharge les données de la vue (à surcharger)."""
        pass


class PlaceholderView(BaseView):
    """Vue temporaire utilisée pendant le développement progressif."""

    def __init__(self, master: tk.Misc, app, title: str, subtitle: str, icon: str = "🚧", **kwargs):
        self.title = title
        self.subtitle = subtitle
        self._icon = icon
        super().__init__(master, app, **kwargs)
        self._build()

    def _build(self) -> None:
        card = ttk.Frame(self, style="Card.TFrame", padding=30)
        card.pack(fill="x", pady=(10, 0))

        ttk.Label(card, text=self._icon, style="PlaceholderIcon.TLabel").pack(anchor="w")
        ttk.Label(card, text=self.title, style="CardTitle.TLabel").pack(anchor="w", pady=(8, 4))
        ttk.Label(
            card,
            text=(
                f"{self.subtitle}\n\n"
                "Ce module sera implémenté progressivement selon le plan de développement."
            ),
            style="Muted.TLabel",
            justify="left",
            wraplength=700,
        ).pack(anchor="w")
