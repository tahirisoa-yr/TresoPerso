"""Modèle Transaction."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


TRANSACTION_TYPES = {
    "income": "Revenu",
    "expense": "Dépense",
    "transfer_debit": "Transfert (débit)",
    "transfer_credit": "Transfert (crédit)",
}


@dataclass(slots=True)
class Transaction:
    id: int
    account_id: int
    category_id: Optional[int]
    transaction_type: str
    label: str
    amount: int
    transaction_date: str
    description: Optional[str]
    transfer_group_id: Optional[str]
    created_at: str
    updated_at: str
    recurring_operation_id: Optional[int] = None
    scheduled_date: Optional[str] = None
    # Champs enrichis (jointures) optionnels
    account_name: Optional[str] = None
    category_name: Optional[str] = None

    @property
    def type_label(self) -> str:
        return TRANSACTION_TYPES.get(self.transaction_type, self.transaction_type)

    @property
    def signed_amount(self) -> int:
        if self.transaction_type in {"income", "transfer_credit"}:
            return self.amount
        return -self.amount
