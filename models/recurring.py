"""Modèle Opération récurrente."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


FREQUENCIES = {
    "daily": "Quotidienne",
    "weekly": "Hebdomadaire",
    "monthly": "Mensuelle",
    "yearly": "Annuelle",
}

OPERATION_TYPES = {
    "income": "Revenu",
    "expense": "Dépense",
}


@dataclass(slots=True)
class RecurringOperation:
    id: int
    label: str
    operation_type: str
    category_id: Optional[int]
    account_id: int
    amount: int
    frequency: str
    start_date: str
    end_date: Optional[str]
    next_due_date: str
    is_active: bool
    created_at: str
    account_name: Optional[str] = None
    category_name: Optional[str] = None

    @property
    def frequency_label(self) -> str:
        return FREQUENCIES.get(self.frequency, self.frequency)

    @property
    def type_label(self) -> str:
        return OPERATION_TYPES.get(self.operation_type, self.operation_type)
