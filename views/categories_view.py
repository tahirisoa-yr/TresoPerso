"""Vue Catégories."""

from __future__ import annotations

from views.base_view import PlaceholderView


class CategoriesView(PlaceholderView):
    def __init__(self, master, app, **kwargs):
        super().__init__(
            master,
            app,
            title="Catégories",
            subtitle="Personnalisez les catégories de revenus et de dépenses.",
            icon="🏷️",
            **kwargs,
        )
