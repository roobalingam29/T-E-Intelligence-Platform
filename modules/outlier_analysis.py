"""Outlier analysis for CAP AI T&E audit."""

import pandas as pd
import numpy as np
from scipy import stats


def compute_z_scores(df: pd.DataFrame) -> pd.DataFrame:
    """Compute Z-scores for expense amounts per employee."""
    result = df.copy()
    amounts = result["Expense_Amount"].astype(float)
    mean = amounts.mean()
    std = amounts.std()
    if std == 0:
        result["Z_Score"] = 0.0
    else:
        result["Z_Score"] = (amounts - mean) / std
    result["Is_Outlier"] = result["Z_Score"].abs() > 2
    return result


def department_comparison(df: pd.DataFrame) -> pd.DataFrame:
    """Department-wise expense statistics."""
    return (
        df.groupby("Department")["Expense_Amount"]
        .agg(["count", "mean", "median", "std", "sum"])
        .round(2)
        .reset_index()
        .rename(columns={"count": "Claim Count", "mean": "Avg Amount",
                         "median": "Median", "std": "Std Dev", "sum": "Total"})
    )


def grade_comparison(df: pd.DataFrame) -> pd.DataFrame:
    """Grade-wise expense statistics."""
    return (
        df.groupby("Grade")["Expense_Amount"]
        .agg(["count", "mean", "median", "std", "sum"])
        .round(2)
        .reset_index()
        .rename(columns={"count": "Claim Count", "mean": "Avg Amount",
                         "median": "Median", "std": "Std Dev", "sum": "Total"})
    )


def employee_behavior(df: pd.DataFrame) -> pd.DataFrame:
    """Per-employee behavior summary."""
    behavior = (
        df.groupby(["Employee_ID", "Employee_Name", "Department"])
        .agg(
            Claim_Count=("Expense_Amount", "count"),
            Total_Spend=("Expense_Amount", "sum"),
            Avg_Claim=("Expense_Amount", "mean"),
            Max_Claim=("Expense_Amount", "max"),
            Std_Dev=("Expense_Amount", "std"),
        )
        .reset_index()
    )
    behavior["Std_Dev"] = behavior["Std_Dev"].fillna(0).round(2)
    behavior["Avg_Claim"] = behavior["Avg_Claim"].round(2)
    behavior["Total_Spend"] = behavior["Total_Spend"].round(2)
    behavior["Max_Claim"] = behavior["Max_Claim"].round(2)

    dept_avg = df.groupby("Department")["Expense_Amount"].mean()
    behavior["Dept_Avg"] = behavior["Department"].map(dept_avg).round(2)
    behavior["Vs_Dept_Avg"] = ((behavior["Avg_Claim"] - behavior["Dept_Avg"]) / behavior["Dept_Avg"] * 100).round(1)
    return behavior


def top_outliers(df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    """Top N outlier employees by total spend vs department average."""
    behavior = employee_behavior(df)
    z_scored = compute_z_scores(df)
    outlier_emps = z_scored[z_scored["Is_Outlier"]]["Employee_ID"].unique()
    outliers = behavior[behavior["Employee_ID"].isin(outlier_emps)].copy()
    if outliers.empty:
        outliers = behavior.nlargest(n, "Total_Spend")
    else:
        outliers = outliers.nlargest(n, "Total_Spend")
    outliers["Outlier_Score"] = outliers["Vs_Dept_Avg"].abs().round(1)
    return outliers.head(n).reset_index(drop=True)


def outlier_employee_count(df: pd.DataFrame) -> int:
    z_scored = compute_z_scores(df)
    return int(z_scored.groupby("Employee_ID")["Is_Outlier"].any().sum())
