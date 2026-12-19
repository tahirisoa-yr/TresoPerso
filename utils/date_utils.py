"""Utilitaires de dates (format JJ/MM/AAAA)."""

from __future__ import annotations

from datetime import date, datetime

from config import DATE_FORMAT


def today() -> date:
    return date.today()


def today_str() -> str:
    return format_date(today())


def format_date(value: date | datetime | str | None) -> str:
    """Formate une date en JJ/MM/AAAA.

    Accepte un objet date/datetime ou une chaîne ISO (YYYY-MM-DD).
    """
    if value is None:
        return ""
    if isinstance(value, datetime):
        return value.date().strftime(DATE_FORMAT)
    if isinstance(value, date):
        return value.strftime(DATE_FORMAT)
    if isinstance(value, str):
        # Tente ISO d'abord
        for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M:%S", DATE_FORMAT):
            try:
                return datetime.strptime(value.strip(), fmt).strftime(DATE_FORMAT)
            except ValueError:
                continue
        raise ValueError(f"Date invalide: {value!r}")
    raise TypeError(f"Type de date non supporté: {type(value)!r}")


def parse_date(text: str) -> date:
    """Parse une date JJ/MM/AAAA (ou ISO) vers un objet date."""
    raw = (text or "").strip()
    if not raw:
        raise ValueError("La date est obligatoire.")
    for fmt in (DATE_FORMAT, "%Y-%m-%d"):
        try:
            return datetime.strptime(raw, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Date invalide: {raw!r}. Format attendu: JJ/MM/AAAA.")


def to_iso(value: date | datetime | str) -> str:
    """Convertit une date vers ISO YYYY-MM-DD (pour stockage DB)."""
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, str):
        return parse_date(value).isoformat()
    raise TypeError(f"Type de date non supporté: {type(value)!r}")


def date_range_label(start: date | None, end: date | None) -> str:
    if start and end:
        return f"Du {format_date(start)} au {format_date(end)}"
    if start:
        return f"À partir du {format_date(start)}"
    if end:
        return f"Jusqu'au {format_date(end)}"
    return "Toutes les dates"
