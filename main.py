"""Point d'entrée de l'application TrésoPerso."""

from __future__ import annotations

import sys
import tkinter as tk
from tkinter import messagebox

from config import APP_TITLE, ensure_runtime_dirs
from database.connection import init_db
from database.migrations import apply_migrations
from database.connection import get_connection


def bootstrap() -> None:
    """Initialise les dossiers runtime et la base de données."""
    ensure_runtime_dirs()
    init_db()
    conn = get_connection()
    try:
        apply_migrations(conn)
        conn.commit()
    finally:
        conn.close()

    # Génération automatique des échéances récurrentes dues (idempotente).
    try:
        from services.recurring_service import generate_due_operations

        generate_due_operations()
    except Exception:
        # Ne pas bloquer le démarrage si la génération échoue; l'utilisateur pourra relancer.
        pass


def main() -> int:
    try:
        bootstrap()
    except Exception as exc:
        # Tk peut ne pas être initialisé; fallback console.
        try:
            root = tk.Tk()
            root.withdraw()
            messagebox.showerror(APP_TITLE, f"Erreur lors de l'initialisation:\n{exc}")
            root.destroy()
        except Exception:
            print(f"Erreur lors de l'initialisation: {exc}", file=sys.stderr)
        return 1

    try:
        from views.main_window import MainWindow
    except Exception as exc:
        print(f"Erreur lors du chargement de l'interface: {exc}", file=sys.stderr)
        return 1

    root = tk.Tk()
    try:
        MainWindow(root)

        def _on_close() -> None:
            try:
                from services.settings_service import get_setting
                from services.backup_service import create_backup

                if get_setting("auto_backup", "0") == "1":
                    create_backup()
            except Exception:
                # Ne pas bloquer la fermeture si la sauvegarde auto échoue.
                pass
            root.destroy()

        root.protocol("WM_DELETE_WINDOW", _on_close)
        root.mainloop()
    except Exception as exc:
        messagebox.showerror(APP_TITLE, f"Erreur inattendue:\n{exc}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
