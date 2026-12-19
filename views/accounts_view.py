"""Vue Mes comptes."""

from __future__ import annotations

from views.base_view import PlaceholderView


class AccountsView(PlaceholderView):
    def __init__(self, master, app, **kwargs):
        super().__init__(
            master,
            app,
            title="Mes comptes",
            subtitle="Gérez vos comptes bancaires, Mobile Money, espèces et épargne.",
            icon="🏦",
            **kwargs,
        )
