"""Vue Paramètres."""

from __future__ import annotations

from views.base_view import PlaceholderView


class SettingsView(PlaceholderView):
    def __init__(self, master, app, **kwargs):
        super().__init__(
            master,
            app,
            title="Paramètres",
            subtitle="Configurez l'application, la devise et les sauvegardes.",
            icon="⚙️",
            **kwargs,
        )
