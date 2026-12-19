"""Modèle Compte."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


ACCOUNT_TYPES = {
    "bank": "Compte bancaire",
    "mobile_money": "Mobile Money",
    "cash": "Espèces",
    "savings": "Épargne",
}


@dataclass(slots=True)
class Account:
    id: int
    name: str
    account_type: str
    provider: Optional[str]
    account_number: Optional[str]
    initial_balance: int
    currency: str
    is_active: bool
    created_at: str
    current_balance: int = 0

    @property
    def account_type_label(self) -> str:
        return ACCOUNT_TYPES.get(self.account_type, self.account_type)
