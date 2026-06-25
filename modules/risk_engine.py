"""Risk scoring engine for CAP AI T&E audit."""

import pandas as pd
import numpy as np

from modules.policy_rules import (
    check_policy_violations,
    check_missing_bills,
    check_personal_expenses,
    check_approval_violations,
    PERSONAL_KEYWORDS,
    required_approval_level,
    APPROVAL_RANK,
)
from modules.duplicate_detection import DUPLICATE_KEYS
from modules.outlier_analysis import compute_z_scores

SCORE_WEIGHTS = {
    "policy_breach": 30,
    "missing_bill": 20,
    "duplicate": 40,
    "personal": 25,
    "approval_violation": 35,
    "outlier": 30,
}


def risk_band(score: float) -> str:
    if score <= 30:
        return "Low"
    if score <= 60:
        return "Medium"
    return "High"


def compute_risk_scores(df: pd.DataFrame) -> pd.DataFrame:
    """Compute composite risk score for each claim."""
    result = df.copy()
    result["Risk_Score"] = 0
    result["Risk_Factors"] = ""

    policy_viol = set(
        check_policy_violations(df).index.tolist()
        if not check_policy_violations(df).empty else []
    )
    policy_idx = set(df[df["Expense_Amount"] > df["Policy_Limit"]].index)

    missing_idx = set(
        df[df["Bill_Attached"].str.lower().isin(["no", "n", "false", "0"])].index
    )

    dup_mask = df.duplicated(subset=DUPLICATE_KEYS, keep=False)
    dup_idx = set(df[dup_mask].index)

    pattern = "|".join(PERSONAL_KEYWORDS)
    personal_idx = set(
        df[df["Expense_Description"].str.lower().str.contains(pattern, na=False)].index
    )

    approval_viol = check_approval_violations(df)
    approval_ids = set(approval_viol["Employee_ID"].tolist()) if not approval_viol.empty else set()

    z_scored = compute_z_scores(df)
    outlier_idx = set(z_scored[z_scored["Is_Outlier"]].index)

    for idx in result.index:
        score = 0
        factors = []

        if idx in policy_idx:
            score += SCORE_WEIGHTS["policy_breach"]
            factors.append("Policy Breach")

        if idx in missing_idx:
            score += SCORE_WEIGHTS["missing_bill"]
            factors.append("Missing Bill")

        if idx in dup_idx:
            score += SCORE_WEIGHTS["duplicate"]
            factors.append("Duplicate")

        if idx in personal_idx:
            score += SCORE_WEIGHTS["personal"]
            factors.append("Personal Expense")

        emp_id = result.at[idx, "Employee_ID"]
        amount = float(result.at[idx, "Expense_Amount"])
        required = required_approval_level(amount)
        actual = str(result.at[idx, "Approval_Level"])
        approved = str(result.at[idx, "Manager_Approved"]).lower() in ("yes", "y", "true", "1")
        if emp_id in approval_ids or APPROVAL_RANK.get(actual, 0) < APPROVAL_RANK.get(required, 0) or not approved:
            if APPROVAL_RANK.get(actual, 0) < APPROVAL_RANK.get(required, 0) or not approved:
                score += SCORE_WEIGHTS["approval_violation"]
                factors.append("Approval Violation")

        if idx in outlier_idx:
            score += SCORE_WEIGHTS["outlier"]
            factors.append("Outlier")

        result.at[idx, "Risk_Score"] = min(100, score)
        result.at[idx, "Risk_Factors"] = ", ".join(factors) if factors else "None"
        result.at[idx, "Risk_Band"] = risk_band(min(100, score))

    return result


def risk_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Risk summary table grouped by employee."""
    scored = compute_risk_scores(df)
    summary = (
        scored.groupby(["Employee_ID", "Employee_Name", "Department"])
        .agg(
            Claims=("Risk_Score", "count"),
            Avg_Risk=("Risk_Score", "mean"),
            Max_Risk=("Risk_Score", "max"),
            High_Risk_Claims=("Risk_Band", lambda x: (x == "High").sum()),
        )
        .reset_index()
    )
    summary["Avg_Risk"] = summary["Avg_Risk"].round(1)
    summary["Max_Risk"] = summary["Max_Risk"].round(0).astype(int)
    summary["Overall_Band"] = summary["Max_Risk"].apply(risk_band)
    return summary.sort_values("Max_Risk", ascending=False).reset_index(drop=True)


def risk_distribution(df: pd.DataFrame) -> dict:
    """Risk band distribution counts."""
    scored = compute_risk_scores(df)
    counts = scored["Risk_Band"].value_counts().to_dict()
    return {
        "Low": counts.get("Low", 0),
        "Medium": counts.get("Medium", 0),
        "High": counts.get("High", 0),
    }
