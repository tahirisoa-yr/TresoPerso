"""Vue Rapports."""

from __future__ import annotations

import tkinter as tk
from datetime import date
from tkinter import filedialog, ttk

from services import report_service
from views.base_view import BaseView


class ReportsView(BaseView):
    title = "Rapports"
    subtitle = "Générez vos rapports financiers et exportez-les en CSV ou PDF."

    def __init__(self, master, app, **kwargs):
        super().__init__(master, app, **kwargs)
        today = date.today()
        self.month_var = tk.StringVar(value=str(today.month))
        self.year_var = tk.StringVar(value=str(today.year))
        self.period_type_var = tk.StringVar(value="monthly")
        self._build()

    def _build(self) -> None:
        card = ttk.Frame(self, style="Card.TFrame", padding=20)
        card.pack(fill="x")

        ttk.Label(card, text="Période du rapport", style="CardTitle.TLabel").grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 10))

        ttk.Radiobutton(card, text="Mensuel", variable=self.period_type_var, value="monthly").grid(row=1, column=0, sticky="w")
        ttk.Radiobutton(card, text="Annuel", variable=self.period_type_var, value="yearly").grid(row=1, column=1, sticky="w", padx=(10, 0))

        ttk.Label(card, text="Mois:").grid(row=2, column=0, sticky="w", pady=(10, 4))
        ttk.Combobox(card, textvariable=self.month_var, width=6, state="readonly", values=[str(i) for i in range(1, 13)]).grid(row=2, column=1, sticky="w", pady=(10, 4))

        ttk.Label(card, text="Année:").grid(row=3, column=0, sticky="w", pady=4)
        ttk.Entry(card, textvariable=self.year_var, width=10).grid(row=3, column=1, sticky="w", pady=4)

        actions = ttk.Frame(self, style="Content.TFrame")
        actions.pack(fill="x", pady=(16, 0))

        ttk.Button(actions, text="Exporter les transactions (CSV)", command=self._export_transactions).pack(side="left")
        ttk.Button(actions, text="Exporter rapport (CSV)", command=self._export_summary_csv).pack(side="left", padx=8)
        ttk.Button(actions, text="Exporter rapport (PDF)", command=self._export_summary_pdf).pack(side="left")

        note = ttk.Frame(self, style="Card.TFrame", padding=16)
        note.pack(fill="x", pady=(16, 0))
        ttk.Label(note, text="Informations", style="CardTitle.TLabel").pack(anchor="w")
        ttk.Label(
            note,
            text=(
                "• L'export transactions CSV inclut l'historique complet (toutes périodes).\n"
                "• Les rapports CSV/PDF utilisent la période sélectionnée (mensuelle ou annuelle).\n"
                "• Les fichiers sont enregistrés dans le dossier exports/ par défaut, ou à l'emplacement choisi."
            ),
            style="Muted.TLabel",
            justify="left",
        ).pack(anchor="w", pady=(8, 0))

        self.status_var = tk.StringVar(value="")
        ttk.Label(self, textvariable=self.status_var, style="Muted.TLabel").pack(anchor="w", pady=(10, 0))

    def _get_period(self) -> tuple[int, int | None]:
        year = int(self.year_var.get().strip())
        if self.period_type_var.get() == "monthly":
            month = int(self.month_var.get().strip())
            return year, month
        return year, None

    def _export_transactions(self) -> None:
        path = filedialog.asksaveasfilename(
            title="Exporter les transactions",
            defaultextension=".csv",
            filetypes=[("CSV", "*.csv")],
            initialfile="transactions_export.csv",
        )
        if not path:
            return
        try:
            dest = report_service.export_transactions_csv(destination=path)
            self.status_var.set(f"Export créé : {dest}")
            self.app.show_message("Succès", f"Transactions exportées vers :\n{dest}")
        except Exception as exc:
            self.app.show_message("Erreur", str(exc), "error")

    def _export_summary_csv(self) -> None:
        try:
            year, month = self._get_period()
        except Exception:
            self.app.show_message("Erreur", "Période invalide.", "error")
            return
        path = filedialog.asksaveasfilename(title="Exporter rapport CSV", defaultextension=".csv", filetypes=[("CSV", "*.csv")], initialfile="rapport.csv")
        if not path:
            return
        try:
            dest = report_service.export_summary_csv(destination=path, year=year, month=month)
            self.status_var.set(f"Rapport CSV créé : {dest}")
            self.app.show_message("Succès", f"Rapport exporté vers :\n{dest}")
        except Exception as exc:
            self.app.show_message("Erreur", str(exc), "error")

    def _export_summary_pdf(self) -> None:
        try:
            year, month = self._get_period()
        except Exception:
            self.app.show_message("Erreur", "Période invalide.", "error")
            return
        path = filedialog.asksaveasfilename(title="Exporter rapport PDF", defaultextension=".pdf", filetypes=[("PDF", "*.pdf")], initialfile="rapport.pdf")
        if not path:
            return
        try:
            dest = report_service.export_summary_pdf(destination=path, year=year, month=month)
            self.status_var.set(f"Rapport PDF créé : {dest}")
            self.app.show_message("Succès", f"Rapport PDF exporté vers :\n{dest}")
        except Exception as exc:
            self.app.show_message("Erreur", str(exc), "error")
