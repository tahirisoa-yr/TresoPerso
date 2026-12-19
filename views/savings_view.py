"""Vue Épargne."""

from __future__ import annotations

from views.base_view import PlaceholderView


class SavingsView(PlaceholderView):
    def __init__(self, master, app, **kwargs):
        super().__init__(
            master,
            app,
            title="Épargne",
            subtitle="Créez et suivez vos objectifs d'épargne.",
            icon="🎯",
            **kwargs,
        )
