"""Excel export module for CAP AI T&E audit."""

import io
from datetime import datetime

import pandas as pd

from modules.policy_rules import (
    check_policy_violations,
    check_missing_bills,
    check_personal_expenses,
    check_approval_violations,
)
from modules.duplicate_detection import find_duplicates, duplicate_summary
from modules.risk_engine import compute_risk_scores, risk_summary


def export_excel_report(df: pd.DataFrame) -> bytes:
    """Generate comprehensive Excel audit report."""
    buffer = io.BytesIO()
    scored = compute_risk_scores(df)

    with pd.ExcelWriter(buffer, engine="xlsxwriter") as writer:
        df.to_excel(writer, sheet_name="All Claims", index=False)
        check_policy_violations(df).to_excel(writer, sheet_name="Policy Violations", index=False)
        check_missing_bills(df).to_excel(writer, sheet_name="Missing Bills", index=False)
        find_duplicates(df).to_excel(writer, sheet_name="Duplicates", index=False)
        check_personal_expenses(df).to_excel(writer, sheet_name="Personal Expenses", index=False)
        check_approval_violations(df).to_excel(writer, sheet_name="Approval Violations", index=False)
        scored.to_excel(writer, sheet_name="Risk Scored Claims", index=False)
        risk_summary(df).to_excel(writer, sheet_name="Risk Summary", index=False)

        summary_data = {
            "Metric": [
                "Report Generated",
                "Total Claims",
                "Total Expense Value",
                "Policy Violations",
                "Missing Bills",
                "Duplicate Records",
                "High Risk Claims",
            ],
            "Value": [
                datetime.now().strftime("%Y-%m-%d %H:%M"),
                len(df),
                f"₹{df['Expense_Amount'].sum():,.2f}",
                len(check_policy_violations(df)),
                len(check_missing_bills(df)),
                duplicate_summary(df)["total_duplicate_records"],
                (scored["Risk_Band"] == "High").sum(),
            ],
        }
        pd.DataFrame(summary_data).to_excel(writer, sheet_name="Executive Summary", index=False)

    buffer.seek(0)
    return buffer.getvalue()


def export_risk_summary(df: pd.DataFrame) -> bytes:
    """Generate risk summary Excel report."""
    buffer = io.BytesIO()
    scored = compute_risk_scores(df)
    summary = risk_summary(df)

    with pd.ExcelWriter(buffer, engine="xlsxwriter") as writer:
        summary.to_excel(writer, sheet_name="Employee Risk Summary", index=False)
        scored[scored["Risk_Band"] == "High"].to_excel(writer, sheet_name="High Risk Claims", index=False)
        scored.groupby("Risk_Band").size().reset_index(name="Count").to_excel(
            writer, sheet_name="Risk Distribution", index=False
        )

    buffer.seek(0)
    return buffer.getvalue()
