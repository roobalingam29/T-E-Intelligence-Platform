"""Duplicate claim detection for CAP AI T&E audit."""

import pandas as pd
import numpy as np


DUPLICATE_KEYS = ["Employee_ID", "Expense_Date", "Expense_Amount", "Expense_Type"]


def find_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    """Find duplicate claims based on key fields."""
    dup_mask = df.duplicated(subset=DUPLICATE_KEYS, keep=False)
    duplicates = df[dup_mask].copy()
    duplicates = duplicates.sort_values(DUPLICATE_KEYS)
    duplicates["Duplicate_Group"] = duplicates.groupby(DUPLICATE_KEYS).ngroup()
    return duplicates.reset_index(drop=True)


def find_cross_employee_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    """Find same expense submitted by different employees."""
    cross_keys = ["Expense_Date", "Expense_Amount", "Expense_Type"]
    grouped = df.groupby(cross_keys).filter(lambda x: x["Employee_ID"].nunique() > 1)
    if grouped.empty:
        return grouped
    grouped = grouped.sort_values(cross_keys)
    grouped["Cross_Employee_Dup"] = True
    return grouped.reset_index(drop=True)


def find_cross_period_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    """Find same employee submitting identical claims in different months."""
    keys = ["Employee_ID", "Expense_Amount", "Expense_Type"]
    grouped = df.groupby(keys).filter(lambda x: x["Claim_Month"].nunique() > 1)
    if grouped.empty:
        return grouped
    grouped = grouped.sort_values(keys + ["Claim_Month"])
    grouped["Cross_Period_Dup"] = True
    return grouped.reset_index(drop=True)


def duplicate_summary(df: pd.DataFrame) -> dict:
    """Summary statistics for duplicate detection."""
    within = find_duplicates(df)
    cross_emp = find_cross_employee_duplicates(df)
    cross_period = find_cross_period_duplicates(df)

    return {
        "total_duplicate_records": len(within),
        "duplicate_groups": within["Duplicate_Group"].nunique() if not within.empty else 0,
        "cross_employee_duplicates": len(cross_emp),
        "cross_period_duplicates": len(cross_period),
        "duplicate_rate_pct": round(len(within) / max(len(df), 1) * 100, 2),
    }


def duplicate_heatmap_data(df: pd.DataFrame) -> pd.DataFrame:
    """Pivot data for duplicate heatmap by department and expense type."""
    dup_mask = df.duplicated(subset=DUPLICATE_KEYS, keep=False)
    dup_df = df[dup_mask]
    if dup_df.empty:
        return pd.DataFrame()
    pivot = dup_df.pivot_table(
        index="Department",
        columns="Expense_Type",
        values="Expense_Amount",
        aggfunc="count",
        fill_value=0,
    )
    return pivot
