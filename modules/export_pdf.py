"""PDF export module for CAP AI T&E audit."""

import io
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak

from modules.policy_rules import (
    check_policy_violations,
    check_missing_bills,
    check_approval_violations,
)
from modules.duplicate_detection import duplicate_summary
from modules.risk_engine import compute_risk_scores, risk_distribution

PRIMARY = colors.HexColor("#1F4E79")
ACCENT = colors.HexColor("#00B0F0")


def _header_style():
    styles = getSampleStyleSheet()
    return ParagraphStyle(
        "CAPHeader",
        parent=styles["Heading1"],
        fontSize=22,
        textColor=PRIMARY,
        spaceAfter=12,
    )


def _sub_style():
    styles = getSampleStyleSheet()
    return ParagraphStyle(
        "CAPSub",
        parent=styles["Normal"],
        fontSize=11,
        textColor=colors.grey,
        spaceAfter=20,
    )


def export_pdf_report(df) -> bytes:
    """Generate PDF audit report."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(A4),
                            rightMargin=40, leftMargin=40,
                            topMargin=40, bottomMargin=40)
    elements = []
    styles = getSampleStyleSheet()

    elements.append(Paragraph("CAP AI – Travel & Expense Audit Report", _header_style()))
    elements.append(Paragraph(
        f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')} | Version 1.0.0",
        _sub_style(),
    ))

    scored = compute_risk_scores(df)
    dist = risk_distribution(df)
    dup = duplicate_summary(df)

    kpi_data = [
        ["Metric", "Value"],
        ["Total Claims", str(len(df))],
        ["Total Expense Value", f"₹{df['Expense_Amount'].sum():,.2f}"],
        ["Policy Violations", str(len(check_policy_violations(df)))],
        ["Missing Bills", str(len(check_missing_bills(df)))],
        ["Duplicate Records", str(dup["total_duplicate_records"])],
        ["High Risk Claims", str(dist.get("High", 0))],
        ["Approval Violations", str(len(check_approval_violations(df)))],
    ]
    kpi_table = Table(kpi_data, colWidths=[3 * inch, 2.5 * inch])
    kpi_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), PRIMARY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("ALIGN", (0, 0), (-1, -1), "LEFT"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F4F8FC")]),
    ]))
    elements.append(Paragraph("Executive Summary", styles["Heading2"]))
    elements.append(kpi_table)
    elements.append(Spacer(1, 20))

    elements.append(Paragraph("Risk Distribution", styles["Heading2"]))
    risk_data = [["Risk Band", "Count"], ["Low", str(dist.get("Low", 0))],
                 ["Medium", str(dist.get("Medium", 0))], ["High", str(dist.get("High", 0))]]
    risk_table = Table(risk_data, colWidths=[2 * inch, 1.5 * inch])
    risk_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), ACCENT),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
    ]))
    elements.append(risk_table)
    elements.append(PageBreak())

    elements.append(Paragraph("Top High-Risk Claims", styles["Heading2"]))
    high_risk = scored[scored["Risk_Band"] == "High"].head(20)
    if not high_risk.empty:
        cols = ["Employee_Name", "Expense_Type", "Expense_Amount", "Risk_Score", "Risk_Factors"]
        table_data = [cols] + high_risk[cols].values.tolist()
        detail_table = Table(table_data, repeatRows=1)
        detail_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), PRIMARY),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F4F8FC")]),
        ]))
        elements.append(detail_table)
    else:
        elements.append(Paragraph("No high-risk claims identified.", styles["Normal"]))

    elements.append(Spacer(1, 30))
    elements.append(Paragraph(
        "Powered by CAP AI | Intelligent Audit & Compliance Solutions",
        ParagraphStyle("Footer", parent=styles["Normal"], fontSize=9, textColor=colors.grey),
    ))

    doc.build(elements)
    buffer.seek(0)
    return buffer.getvalue()
