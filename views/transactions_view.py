"""Vue Transactions."""

from __future__ import annotations

from views.base_view import PlaceholderView


class TransactionsView(PlaceholderView):
    def __init__(self, master, app, **kwargs):
        super().__init__(
            master,
            app,
            title="Transactions",
            subtitle="Consultez l'historique complet de vos opérations financières.",
            icon="🔁",
            **kwargs,
        )
