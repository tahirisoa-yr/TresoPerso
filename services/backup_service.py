"""Service de sauvegarde/restauration de la base SQLite."""

from __future__ import annotations

import shutil
import sqlite3
from datetime import datetime
from pathlib import Path

import config
from database.connection import get_connection


def create_backup(destination: str | Path | None = None) -> Path:
    """Crée une sauvegarde de la base de données.

    Si destination est un dossier ou None, un nom horodaté est généré.
    """
    config.ensure_runtime_dirs()
    src = config.DB_PATH
    if not src.exists():
        raise ValueError("Aucune base de données à sauvegarder.")

    if destination is None:
        dest = config.BACKUPS_DIR / f"tresoperso_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
    else:
        dest = Path(destination)
        if dest.exists() and dest.is_dir():
            dest = dest / f"tresoperso_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"

    dest.parent.mkdir(parents=True, exist_ok=True)

    # Utiliser l'API de backup SQLite pour une copie cohérente.
    src_conn = get_connection(src)
    try:
        dest_conn = sqlite3.connect(dest)
        try:
            src_conn.backup(dest_conn)
        finally:
            dest_conn.close()
    finally:
        src_conn.close()

    return dest


def restore_backup(source: str | Path, target: str | Path | None = None) -> Path:
    """Restaure une sauvegarde SQLite.

    Copie le fichier de sauvegarde vers l'emplacement DB actif.
    """
    config.ensure_runtime_dirs()
    src = Path(source)
    if not src.exists() or not src.is_file():
        raise ValueError("Fichier de sauvegarde introuvable.")

    # Vérification minimale: fichier SQLite valide
    try:
        conn = sqlite3.connect(src)
        try:
            conn.execute("PRAGMA schema_version;").fetchone()
        finally:
            conn.close()
    except Exception as exc:
        raise ValueError("Le fichier sélectionné n'est pas une base SQLite valide.") from exc

    dest = Path(target) if target else config.DB_PATH
    dest.parent.mkdir(parents=True, exist_ok=True)

    # Sauvegarde de sécurité avant restauration
    if dest.exists():
        safety = dest.with_suffix(dest.suffix + f".before_restore_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
        shutil.copy2(dest, safety)

    shutil.copy2(src, dest)
    # Nettoyer les fichiers WAL/SHM éventuels
    for suffix in ("-wal", "-shm"):
        sidecar = Path(str(dest) + suffix)
        if sidecar.exists():
            sidecar.unlink()
    return dest
