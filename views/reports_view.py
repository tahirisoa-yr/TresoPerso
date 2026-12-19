"""Vue Rapports."""

from __future__ import annotations

from views.base_view import PlaceholderView


class ReportsView(PlaceholderView):
    def __init__(self, master, app, **kwargs):
        super().__init__(
            master,
            app,
            title="Rapports",
            subtitle="Générez vos rapports financiers et exportez-les en CSV ou PDF.",
            icon="📄",
            **kwargs,
        )
