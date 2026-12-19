"""Vue Budgets."""

from __future__ import annotations

from views.base_view import PlaceholderView


class BudgetsView(PlaceholderView):
    def __init__(self, master, app, **kwargs):
        super().__init__(
            master,
            app,
            title="Budgets",
            subtitle="Définissez et suivez vos budgets mensuels par catégorie.",
            icon="📊",
            **kwargs,
        )
