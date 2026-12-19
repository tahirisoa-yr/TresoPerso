"""Vue Dépenses."""

from __future__ import annotations

from views.base_view import PlaceholderView


class ExpenseView(PlaceholderView):
    def __init__(self, master, app, **kwargs):
        super().__init__(
            master,
            app,
            title="Dépenses",
            subtitle="Suivez vos dépenses occasionnelles et récurrentes.",
            icon="📉",
            **kwargs,
        )
