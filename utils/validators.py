"""Validations de données saisies."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ValidationError(ValueError):
    message: str
    field: str | None = None

    def __str__(self) -> str:  # pragma: no cover - trivial
        return self.message


def require_text(value: str, field: str, *, max_length: int = 200) -> str:
    cleaned = (value or "").strip()
    if not cleaned:
        raise ValidationError(f"Le champ « {field} » est obligatoire.", field)
    if len(cleaned) > max_length:
        raise ValidationError(
            f"Le champ « {field} » est trop long (max {max_length} caractères).",
            field,
        )
    return cleaned


def optional_text(value: str | None, *, max_length: int = 500) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    if len(cleaned) > max_length:
        raise ValidationError(f"Le texte dépasse {max_length} caractères.")
    return cleaned


def require_positive_amount(amount: int, field: str = "Montant") -> int:
    if not isinstance(amount, int):
        raise ValidationError(f"Le champ « {field} » doit être un entier.", field)
    if amount <= 0:
        raise ValidationError(f"Le champ « {field} » doit être supérieur à 0.", field)
    return amount


def require_non_negative_amount(amount: int, field: str = "Montant") -> int:
    if not isinstance(amount, int):
        raise ValidationError(f"Le champ « {field} » doit être un entier.", field)
    if amount < 0:
        raise ValidationError(f"Le champ « {field} » ne peut pas être négatif.", field)
    return amount
