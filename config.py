"""Configuration centralisée de l'application TrésoPerso."""

from __future__ import annotations

from pathlib import Path

# --- Chemins ---
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
ASSETS_DIR = BASE_DIR / "assets"
ICONS_DIR = ASSETS_DIR / "icons"
IMAGES_DIR = ASSETS_DIR / "images"
EXPORTS_DIR = BASE_DIR / "exports"
BACKUPS_DIR = BASE_DIR / "backups"

DB_PATH = DATA_DIR / "tresoperso.db"
SCHEMA_PATH = BASE_DIR / "database" / "schema.sql"

# --- Application ---
APP_NAME = "TrésoPerso"
APP_TITLE = "TrésoPerso — Gestion de trésorerie personnelle"
APP_SLOGAN = "Maîtrisez votre argent, anticipez votre avenir."
APP_VERSION = "0.1.0"

# --- Formats & devise ---
DEFAULT_CURRENCY = "MGA"
DEFAULT_CURRENCY_SYMBOL = "Ar"
DATE_FORMAT = "%d/%m/%Y"  # JJ/MM/AAAA
DATE_FORMAT_DISPLAY = "JJ/MM/AAAA"
DECIMAL_SEPARATOR = ","
THOUSANDS_SEPARATOR = " "

# --- UI ---
WINDOW_MIN_WIDTH = 1200
WINDOW_MIN_HEIGHT = 720
SIDEBAR_WIDTH = 240

# --- Navigation (clé, libellé, icône texte fallback) ---
NAV_ITEMS = [
    ("dashboard", "Tableau de bord", "🏠"),
    ("accounts", "Mes comptes", "🏦"),
    ("income", "Revenus", "📈"),
    ("expenses", "Dépenses", "📉"),
    ("savings", "Épargne", "🎯"),
    ("debts", "Dettes & créances", "🤝"),
    ("budgets", "Budgets", "📊"),
    ("transactions", "Transactions", "🔁"),
    ("categories", "Catégories", "🏷️"),
    ("reports", "Rapports", "📄"),
    ("settings", "Paramètres", "⚙️"),
]

# --- Catégories par défaut (utilisées uniquement si seed explicitement demandé) ---
DEFAULT_EXPENSE_CATEGORIES = [
    "Alimentation",
    "Logement",
    "Transport",
    "Santé",
    "Éducation",
    "Communication",
    "Loisirs",
    "Factures",
    "Shopping",
    "Autres",
]

DEFAULT_INCOME_CATEGORIES = [
    "Salaire",
    "Commerce",
    "Prestations",
    "Investissements",
    "Cadeaux",
    "Autres",
]


def ensure_runtime_dirs() -> None:
    """Crée les dossiers runtime nécessaires (données, exports, sauvegardes)."""
    for path in (DATA_DIR, EXPORTS_DIR, BACKUPS_DIR, ICONS_DIR, IMAGES_DIR):
        path.mkdir(parents=True, exist_ok=True)
