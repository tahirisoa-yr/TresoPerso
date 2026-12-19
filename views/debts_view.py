"""Vue Dettes & créances."""

from __future__ import annotations

from views.base_view import PlaceholderView


class DebtsView(PlaceholderView):
    def __init__(self, master, app, **kwargs):
        super().__init__(
            master,
            app,
            title="Dettes & créances",
            subtitle="Suivez les sommes à rembourser et à récupérer.",
            icon="🤝",
            **kwargs,
        )
