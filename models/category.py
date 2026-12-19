"""Modèle Catégorie."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


CATEGORY_TYPES = {
    "income": "Revenu",
    "expense": "Dépense",
}


@dataclass(slots=True)
class Category:
    id: int
    name: str
    category_type: str
    description: Optional[str] = None

    @property
    def type_label(self) -> str:
        return CATEGORY_TYPES.get(self.category_type, self.category_type)
