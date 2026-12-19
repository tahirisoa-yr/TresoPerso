"""Vue Paramètres."""

from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, ttk

from config import APP_VERSION, DB_PATH, DEFAULT_CURRENCY
from services import backup_service, settings_service
from views.base_view import BaseView


class SettingsView(BaseView):
    title = "Paramètres"
    subtitle = "Configurez l'application, la devise et les sauvegardes."

    def __init__(self, master, app, **kwargs):
        super().__init__(master, app, **kwargs)
        self.currency_var = tk.StringVar(value=settings_service.get_setting("currency", DEFAULT_CURRENCY) or DEFAULT_CURRENCY)
        self.auto_backup_var = tk.BooleanVar(value=settings_service.get_setting("auto_backup", "0") == "1")
        self._build()

    def _build(self) -> None:
        # Général
        general = ttk.Frame(self, style="Card.TFrame", padding=16)
        general.pack(fill="x")
        ttk.Label(general, text="Général", style="CardTitle.TLabel").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 8))
        ttk.Label(general, text="Devise par défaut").grid(row=1, column=0, sticky="w", pady=4, padx=(0, 12))
        ttk.Entry(general, textvariable=self.currency_var, width=12).grid(row=1, column=1, sticky="w", pady=4)
        ttk.Label(general, text="(Affichage/devise des nouveaux comptes. Les montants sont stockés en entiers.)", style="Muted.TLabel").grid(row=2, column=0, columnspan=2, sticky="w")
        ttk.Checkbutton(general, text="Sauvegarde automatique à la fermeture", variable=self.auto_backup_var).grid(row=3, column=0, columnspan=2, sticky="w", pady=(10, 0))
        ttk.Button(general, text="Enregistrer les paramètres", command=self._save_settings).grid(row=4, column=0, sticky="w", pady=(12, 0))

        # Sauvegarde
        backup = ttk.Frame(self, style="Card.TFrame", padding=16)
        backup.pack(fill="x", pady=(16, 0))
        ttk.Label(backup, text="Sauvegarde et restauration", style="CardTitle.TLabel").pack(anchor="w")
        ttk.Label(backup, text=f"Base de données : {DB_PATH}", style="Muted.TLabel").pack(anchor="w", pady=(6, 10))

        btns = ttk.Frame(backup, style="Card.TFrame")
        btns.pack(anchor="w")
        ttk.Button(btns, text="Créer une sauvegarde maintenant", command=self._backup_now).pack(side="left")
        ttk.Button(btns, text="Restaurer une sauvegarde...", command=self._restore).pack(side="left", padx=8)

        ttk.Label(
            backup,
            text="La restauration remplace la base actuelle (une copie de sécurité est créée automatiquement avant restauration).",
            style="Muted.TLabel",
            wraplength=900,
            justify="left",
        ).pack(anchor="w", pady=(10, 0))

        # À propos
        about = ttk.Frame(self, style="Card.TFrame", padding=16)
        about.pack(fill="x", pady=(16, 0))
        ttk.Label(about, text="À propos", style="CardTitle.TLabel").pack(anchor="w")
        ttk.Label(about, text=f"TrésoPerso v{APP_VERSION}", style="Muted.TLabel").pack(anchor="w", pady=(6, 0))
        ttk.Label(about, text="Application locale de gestion de trésorerie personnelle (Tkinter + SQLite).", style="Muted.TLabel").pack(anchor="w")

        self.status_var = tk.StringVar(value="")
        ttk.Label(self, textvariable=self.status_var, style="Muted.TLabel").pack(anchor="w", pady=(10, 0))

    def _save_settings(self) -> None:
        try:
            currency = (self.currency_var.get() or DEFAULT_CURRENCY).strip().upper() or DEFAULT_CURRENCY
            settings_service.set_setting("currency", currency)
            settings_service.set_setting("auto_backup", "1" if self.auto_backup_var.get() else "0")
            self.status_var.set("Paramètres enregistrés.")
            self.app.show_message("Succès", "Paramètres enregistrés.")
        except Exception as exc:
            self.app.show_message("Erreur", str(exc), "error")

    def _backup_now(self) -> None:
        path = filedialog.asksaveasfilename(
            title="Enregistrer la sauvegarde",
            defaultextension=".db",
            filetypes=[("Base SQLite", "*.db"), ("Tous les fichiers", "*.*")],
            initialfile="tresoperso_backup.db",
        )
        if not path:
            return
        try:
            dest = backup_service.create_backup(path)
            self.status_var.set(f"Sauvegarde créée : {dest}")
            self.app.show_message("Succès", f"Sauvegarde créée :\n{dest}")
        except Exception as exc:
            self.app.show_message("Erreur", str(exc), "error")

    def _restore(self) -> None:
        path = filedialog.askopenfilename(
            title="Sélectionner une sauvegarde à restaurer",
            filetypes=[("Base SQLite", "*.db"), ("Tous les fichiers", "*.*")],
        )
        if not path:
            return
        if not self.app.confirm(
            "Confirmation de restauration",
            "Restaurer cette sauvegarde ?\n\nLa base actuelle sera remplacée. Une copie de sécurité sera créée avant restauration.",
        ):
            return
        try:
            backup_service.restore_backup(path)
            self.status_var.set("Sauvegarde restaurée. Redémarrez l'application pour recharger toutes les données.")
            self.app.show_message(
                "Restauration effectuée",
                "La sauvegarde a été restaurée.\n\nVeuillez redémarrer l'application pour recharger les données.",
            )
        except Exception as exc:
            self.app.show_message("Erreur", str(exc), "error")
