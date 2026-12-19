"""Modèles Dettes & créances."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


DEBT_TYPES = {
    "payable": "Dette à rembourser",
    "receivable": "Créance à récupérer",
}

DEBT_STATUSES = {
    "active": "Active",
    "paid": "Soldée",
    "cancelled": "Annulée",
    "late": "En retard",
}


@dataclass(slots=True)
class Debt:
    id: int
    person_name: str
    debt_type: str
    initial_amount: int
    interest_rate: float
    start_date: str
    due_date: Optional[str]
    description: Optional[str]
    status: str
    created_at: str
    paid_amount: int = 0

    @property
    def type_label(self) -> str:
        return DEBT_TYPES.get(self.debt_type, self.debt_type)

    @property
    def status_label(self) -> str:
        return DEBT_STATUSES.get(self.status, self.status)

    @property
    def remaining_amount(self) -> int:
        return max(self.initial_amount - self.paid_amount, 0)


@dataclass(slots=True)
class DebtPayment:
    id: int
    debt_id: int
    account_id: int
    amount: int
    payment_date: str
    transaction_id: Optional[int]
    description: Optional[str]
    created_at: str
    account_name: Optional[str] = None
