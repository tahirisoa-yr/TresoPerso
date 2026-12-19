"""Service de rapports et exports (CSV/PDF)."""

from __future__ import annotations

import csv
from datetime import date
from pathlib import Path

import config
from services import account_service, budget_service, debt_service, savings_service, transaction_service
from services.settings_service import get_currency
from utils.currency import format_amount
from utils.date_utils import format_date


def _ensure_export_path(path: str | Path | None, default_name: str) -> Path:
    config.ensure_runtime_dirs()
    if path is None:
        dest = config.EXPORTS_DIR / default_name
    else:
        dest = Path(path)
        if dest.exists() and dest.is_dir():
            dest = dest / default_name
    dest.parent.mkdir(parents=True, exist_ok=True)
    return dest


def export_transactions_csv(
    *,
    destination: str | Path | None = None,
    account_id: int | None = None,
    category_id: int | None = None,
    transaction_type: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    search: str | None = None,
) -> Path:
    txs = transaction_service.list_transactions(
        account_id=account_id,
        category_id=category_id,
        transaction_type=transaction_type,
        date_from=date_from,
        date_to=date_to,
        search=search,
    )
    dest = _ensure_export_path(destination, "transactions_export.csv")
    with dest.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerow(["Date", "Libellé", "Type", "Catégorie", "Compte", "Montant", "Devise", "Description"])
        for tx in txs:
            signed = tx.signed_amount
            writer.writerow([
                format_date(tx.transaction_date),
                tx.label,
                tx.type_label,
                tx.category_name or "",
                tx.account_name or "",
                signed,
                get_currency(),
                tx.description or "",
            ])
    return dest


def build_financial_summary(*, year: int, month: int | None = None) -> dict:
    accounts = account_service.list_accounts(include_inactive=False, with_balances=True)
    total_balance = sum(a.current_balance for a in accounts)

    if month:
        start = date(year, month, 1).isoformat()
        if month == 12:
            end = date(year + 1, 1, 1).fromordinal(date(year + 1, 1, 1).toordinal() - 1).isoformat()
        else:
            end = date(year, month + 1, 1).fromordinal(date(year, month + 1, 1).toordinal() - 1).isoformat()
        period_label = f"{month:02d}/{year}"
    else:
        start = date(year, 1, 1).isoformat()
        end = date(year, 12, 31).isoformat()
        period_label = str(year)

    txs = transaction_service.list_transactions(date_from=start, date_to=end)
    incomes = [t for t in txs if t.transaction_type == "income"]
    expenses = [t for t in txs if t.transaction_type == "expense"]
    total_income = sum(t.amount for t in incomes)
    total_expense = sum(t.amount for t in expenses)

    by_category: dict[str, int] = {}
    for t in expenses:
        name = t.category_name or "Sans catégorie"
        by_category[name] = by_category.get(name, 0) + t.amount

    debts = debt_service.list_debts()
    payable = sum(d.remaining_amount for d in debts if d.debt_type == "payable" and d.status in {"active", "late"})
    receivable = sum(d.remaining_amount for d in debts if d.debt_type == "receivable" and d.status in {"active", "late"})

    goals = savings_service.list_goals(include_done=False)
    savings_total = sum(g.current_amount for g in goals)

    budgets = []
    if month:
        budgets = budget_service.list_budgets(month=month, year=year)

    return {
        "period_label": period_label,
        "start": start,
        "end": end,
        "accounts": accounts,
        "total_balance": total_balance,
        "total_income": total_income,
        "total_expense": total_expense,
        "net": total_income - total_expense,
        "expenses_by_category": sorted(by_category.items(), key=lambda x: x[1], reverse=True),
        "debts_payable": payable,
        "debts_receivable": receivable,
        "savings_total": savings_total,
        "budgets": budgets,
        "transactions_count": len(txs),
    }


def export_summary_csv(*, destination: str | Path | None = None, year: int, month: int | None = None) -> Path:
    summary = build_financial_summary(year=year, month=month)
    dest = _ensure_export_path(destination, f"rapport_{summary['period_label'].replace('/', '-')}.csv")
    with dest.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Rapport financier TrésoPerso"])
        w.writerow(["Période", summary["period_label"]])
        w.writerow([])
        w.writerow(["Indicateur", "Valeur"])
        w.writerow(["Solde total des comptes actifs", summary["total_balance"]])
        w.writerow(["Revenus", summary["total_income"]])
        w.writerow(["Dépenses", summary["total_expense"]])
        w.writerow(["Solde net période", summary["net"]])
        w.writerow(["Dettes à rembourser (restant)", summary["debts_payable"]])
        w.writerow(["Créances à récupérer (restant)", summary["debts_receivable"]])
        w.writerow(["Épargne (objectifs actifs)", summary["savings_total"]])
        w.writerow([])
        w.writerow(["Dépenses par catégorie"])
        w.writerow(["Catégorie", "Montant"])
        for name, amount in summary["expenses_by_category"]:
            w.writerow([name, amount])
    return dest


def export_summary_pdf(*, destination: str | Path | None = None, year: int, month: int | None = None) -> Path:
    # Import local pour éviter coût si non utilisé
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    summary = build_financial_summary(year=year, month=month)
    dest = _ensure_export_path(destination, f"rapport_{summary['period_label'].replace('/', '-')}.pdf")

    styles = getSampleStyleSheet()
    story = []
    story.append(Paragraph("TrésoPerso — Rapport financier", styles["Title"]))
    story.append(Paragraph(f"Période : {summary['period_label']}", styles["Normal"]))
    story.append(Paragraph(f"Généré le : {format_date(date.today())}", styles["Normal"]))
    story.append(Spacer(1, 0.5 * cm))

    data = [
        ["Indicateur", "Valeur"],
        ["Solde total des comptes actifs", format_amount(summary["total_balance"])],
        ["Revenus", format_amount(summary["total_income"])],
        ["Dépenses", format_amount(summary["total_expense"])],
        ["Solde net de la période", format_amount(summary["net"])],
        ["Dettes à rembourser (restant)", format_amount(summary["debts_payable"])],
        ["Créances à récupérer (restant)", format_amount(summary["debts_receivable"])],
        ["Épargne (objectifs actifs)", format_amount(summary["savings_total"])],
        ["Nombre d'opérations", str(summary["transactions_count"])],
    ]
    table = Table(data, colWidths=[10 * cm, 6 * cm])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f766e")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f4f6")]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#d1d5db")),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(table)
    story.append(Spacer(1, 0.6 * cm))

    story.append(Paragraph("Dépenses par catégorie", styles["Heading2"]))
    cat_data = [["Catégorie", "Montant"]]
    if summary["expenses_by_category"]:
        for name, amount in summary["expenses_by_category"]:
            cat_data.append([name, format_amount(amount)])
    else:
        cat_data.append(["Aucune dépense sur la période", "—"])
    cat_table = Table(cat_data, colWidths=[10 * cm, 6 * cm])
    cat_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#374151")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f9fafb")]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#d1d5db")),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(cat_table)

    if summary["budgets"]:
        story.append(Spacer(1, 0.6 * cm))
        story.append(Paragraph("Budgets du mois", styles["Heading2"]))
        b_data = [["Budget", "Prévu", "Dépensé", "Restant"]]
        for b in summary["budgets"]:
            b_data.append([b.label, format_amount(b.amount), format_amount(b.spent_amount), format_amount(b.remaining_amount)])
        b_table = Table(b_data, colWidths=[6 * cm, 3.3 * cm, 3.3 * cm, 3.3 * cm])
        b_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#374151")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f9fafb")]),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#d1d5db")),
            ("PADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(b_table)

    doc = SimpleDocTemplate(str(dest), pagesize=A4, leftMargin=1.5 * cm, rightMargin=1.5 * cm, topMargin=1.5 * cm, bottomMargin=1.5 * cm)
    doc.build(story)
    return dest
