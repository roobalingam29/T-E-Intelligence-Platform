"""AI-powered insights generator for CAP AI T&E audit."""

import pandas as pd

from modules.policy_rules import check_policy_violations, check_missing_bills, check_personal_expenses, check_approval_violations
from modules.duplicate_detection import duplicate_summary
from modules.outlier_analysis import outlier_employee_count
from modules.risk_engine import compute_risk_scores, risk_distribution


def generate_insights(df: pd.DataFrame, prev_df: pd.DataFrame | None = None) -> list[dict]:
    """Generate automated audit observations."""
    insights = []

    policy_viol = check_policy_violations(df)
    if not policy_viol.empty:
        insights.append({
            "icon": "🚨",
            "title": "Policy Limit Exceeded",
            "text": f"{len(policy_viol)} claims exceeded policy limits, totaling ₹{policy_viol['Variance'].sum():,.0f} in excess spend.",
            "severity": "danger",
        })

    missing = check_missing_bills(df)
    if not missing.empty:
        insights.append({
            "icon": "📄",
            "title": "Missing Supporting Bills",
            "text": f"{len(missing)} claims lack supporting documentation, representing {len(missing)/len(df)*100:.1f}% of all claims.",
            "severity": "warning",
        })

    dup_stats = duplicate_summary(df)
    dup_text = f"{dup_stats['total_duplicate_records']} duplicate claims detected ({dup_stats['duplicate_rate_pct']}% of total)."
    if prev_df is not None and not prev_df.empty:
        prev_stats = duplicate_summary(prev_df)
        if prev_stats["duplicate_rate_pct"] > 0:
            change = ((dup_stats["duplicate_rate_pct"] - prev_stats["duplicate_rate_pct"])
                      / prev_stats["duplicate_rate_pct"] * 100)
            dup_text += f" Duplicate claims {'increased' if change > 0 else 'decreased'} by {abs(change):.0f}% compared to previous period."
    insights.append({
        "icon": "🔁",
        "title": "Duplicate Detection",
        "text": dup_text,
        "severity": "warning" if dup_stats["total_duplicate_records"] > 0 else "success",
    })

    emp_spend = df.groupby("Employee_ID")["Expense_Amount"].sum().sort_values(ascending=False)
    if len(emp_spend) >= 5:
        top5_pct = emp_spend.head(5).sum() / emp_spend.sum() * 100
        insights.append({
            "icon": "👥",
            "title": "Concentration Risk",
            "text": f"5 employees account for {top5_pct:.0f}% of total expenses (₹{emp_spend.head(5).sum():,.0f}).",
            "severity": "warning" if top5_pct > 40 else "info",
        })

    scored = compute_risk_scores(df)
    dept_risk = scored.groupby("Department")["Risk_Score"].mean().sort_values(ascending=False)
    if not dept_risk.empty:
        insights.append({
            "icon": "📊",
            "title": "Department Risk Profile",
            "text": f"{dept_risk.index[0]} department shows the highest average risk score ({dept_risk.iloc[0]:.1f}/100).",
            "severity": "info",
        })

    personal = check_personal_expenses(df)
    if not personal.empty:
        insights.append({
            "icon": "🎭",
            "title": "Personal Expense Flags",
            "text": f"{len(personal)} claims flagged for personal/non-business expense keywords.",
            "severity": "danger",
        })

    approval = check_approval_violations(df)
    if not approval.empty:
        compliance = (1 - len(approval) / len(df)) * 100
        insights.append({
            "icon": "✅",
            "title": "Approval Compliance",
            "text": f"Approval compliance at {compliance:.1f}%. {len(approval)} claims have hierarchy violations.",
            "severity": "warning" if compliance < 90 else "success",
        })

    dist = risk_distribution(df)
    high_risk = dist.get("High", 0)
    if high_risk > 0:
        insights.append({
            "icon": "⚠️",
            "title": "High Risk Claims",
            "text": f"{high_risk} claims classified as High Risk requiring immediate audit attention.",
            "severity": "danger",
        })

    outlier_count = outlier_employee_count(df)
    if outlier_count > 0:
        insights.append({
            "icon": "📈",
            "title": "Behavioral Outliers",
            "text": f"{outlier_count} employees exhibit outlier spending patterns compared to peers.",
            "severity": "warning",
        })

    if not insights:
        insights.append({
            "icon": "✨",
            "title": "Clean Audit",
            "text": "No significant anomalies detected in the current dataset.",
            "severity": "success",
        })

    return insights
