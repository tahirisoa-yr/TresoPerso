"""Modèle Budget."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass(slots=True)
class Budget:
    id: int
    category_id: Optional[int]
    amount: int
    month: int
    year: int
    category_name: Optional[str] = None
    spent_amount: int = 0

    @property
    def is_global(self) -> bool:
        return self.category_id is None

    @property
    def label(self) -> str:
        return "Budget global" if self.is_global else (self.category_name or "Catégorie")

    @property
    def remaining_amount(self) -> int:
        return self.amount - self.spent_amount

    @property
    def is_exceeded(self) -> bool:
        return self.spent_amount > self.amount

    @property
    def progress_percent(self) -> float:
        if self.amount <= 0:
            return 0.0
        return (self.spent_amount / self.amount) * 100
