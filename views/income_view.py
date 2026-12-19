"""Vue Revenus."""

from __future__ import annotations

from views.base_view import PlaceholderView


class IncomeView(PlaceholderView):
    def __init__(self, master, app, **kwargs):
        super().__init__(
            master,
            app,
            title="Revenus",
            subtitle="Suivez vos revenus ponctuels et récurrents.",
            icon="📈",
            **kwargs,
        )
