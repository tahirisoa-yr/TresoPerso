"""Utilitaires monétaires.

Les montants sont manipulés en entiers (unités MGA) dans toute l'application.
"""

from __future__ import annotations

from config import DEFAULT_CURRENCY, DEFAULT_CURRENCY_SYMBOL, THOUSANDS_SEPARATOR


def _current_currency() -> str:
    try:
        from services.settings_service import get_currency

        return get_currency()
    except Exception:
        return DEFAULT_CURRENCY


def format_amount(amount: int, currency: str | None = None, with_currency: bool = True) -> str:
    """Formate un montant entier avec séparateur de milliers.

    Exemple: 1500000 -> "1 500 000 Ar"
    """
    if currency is None:
        currency = _current_currency()
    sign = "-" if amount < 0 else ""
    abs_value = abs(int(amount))
    # Groupement par milliers
    formatted = f"{abs_value:,}".replace(",", THOUSANDS_SEPARATOR)
    if with_currency:
        symbol = DEFAULT_CURRENCY_SYMBOL if currency == "MGA" else currency
        return f"{sign}{formatted} {symbol}".strip()
    return f"{sign}{formatted}"


def parse_amount(text: str) -> int:
    """Parse une saisie utilisateur en entier MGA.

    Accepte les espaces, séparateurs de milliers et le symbole Ar/MGA.
    Refuse les décimales pour éviter les ambiguïtés (MGA = unité entière).
    """
    cleaned = (
        text.strip()
        .replace("\u00a0", " ")
        .replace(" ", "")
        .replace(DEFAULT_CURRENCY_SYMBOL, "")
        .replace("MGA", "")
        .replace("Ar", "")
        .replace("ar", "")
    )
    if cleaned == "":
        raise ValueError("Le montant est obligatoire.")
    # Autoriser une saisie avec virgule/point uniquement si partie décimale nulle
    if "," in cleaned or "." in cleaned:
        normalized = cleaned.replace(",", ".")
        if "." in normalized:
            left, right = normalized.split(".", 1)
            if right and set(right) != {"0"}:
                raise ValueError("Les montants en Ariary doivent être des nombres entiers.")
            cleaned = left
    if not cleaned or cleaned in {"+", "-"}:
        raise ValueError("Montant invalide.")
    try:
        value = int(cleaned)
    except ValueError as exc:
        raise ValueError(f"Montant invalide: {text!r}") from exc
    return value
