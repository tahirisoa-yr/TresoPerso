"""Vue Tableau de bord."""

from __future__ import annotations

from tkinter import ttk

from views.base_view import BaseView


class DashboardView(BaseView):
    title = "Tableau de bord"
    subtitle = "Vue d'ensemble de votre situation financière"

    def __init__(self, master, app, **kwargs):
        super().__init__(master, app, **kwargs)
        self._build()

    def _build(self) -> None:
        # Indicateurs (vides tant qu'aucune donnée réelle n'existe)
        cards = ttk.Frame(self, style="Content.TFrame")
        cards.pack(fill="x")

        indicators = [
            ("Solde total disponible", "—"),
            ("Revenus du mois", "—"),
            ("Dépenses du mois", "—"),
            ("Reste à vivre", "—"),
        ]
        for col, (label, value) in enumerate(indicators):
            card = ttk.Frame(cards, style="Card.TFrame", padding=16)
            card.grid(row=0, column=col, sticky="nsew", padx=(0 if col == 0 else 8, 0))
            cards.columnconfigure(col, weight=1)
            ttk.Label(card, text=label, style="CardLabel.TLabel").pack(anchor="w")
            ttk.Label(card, text=value, style="CardValue.TLabel").pack(anchor="w", pady=(6, 0))

        info = ttk.Frame(self, style="Card.TFrame", padding=20)
        info.pack(fill="x", pady=(16, 0))
        ttk.Label(info, text="Bienvenue sur TrésoPerso", style="CardTitle.TLabel").pack(anchor="w")
        ttk.Label(
            info,
            text=(
                "Les indicateurs s'afficheront automatiquement lorsque vous aurez enregistré des comptes "
                "et des transactions.\n\n"
                "Prochaine étape : créez vos comptes depuis le module « Mes comptes », puis ajoutez vos "
                "catégories, revenus et dépenses."
            ),
            style="Muted.TLabel",
            justify="left",
            wraplength=800,
        ).pack(anchor="w", pady=(8, 0))
