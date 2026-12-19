"""Modèles Épargne."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


GOAL_STATUSES = {
    "active": "Actif",
    "completed": "Atteint",
    "cancelled": "Annulé",
}


@dataclass(slots=True)
class SavingsGoal:
    id: int
    name: str
    target_amount: int
    current_amount: int
    account_id: Optional[int]
    start_date: str
    deadline: Optional[str]
    description: Optional[str]
    status: str
    created_at: str
    account_name: Optional[str] = None

    @property
    def status_label(self) -> str:
        return GOAL_STATUSES.get(self.status, self.status)

    @property
    def remaining_amount(self) -> int:
        return max(self.target_amount - self.current_amount, 0)

    @property
    def progress_percent(self) -> float:
        if self.target_amount <= 0:
            return 0.0
        return min((self.current_amount / self.target_amount) * 100, 100.0)


@dataclass(slots=True)
class SavingsMovement:
    id: int
    goal_id: int
    movement_type: str
    amount: int
    movement_date: str
    account_id: Optional[int]
    transfer_group_id: Optional[str]
    note: Optional[str]
    created_at: str
    account_name: Optional[str] = None
