"""Policy validation rules for CAP AI T&E audit."""

import pandas as pd

PERSONAL_KEYWORDS = [
    "movie", "netflix", "amazon shopping", "personal", "family",
    "gift", "party", "entertainment", "mall", "vacation",
]

APPROVAL_THRESHOLDS = [
    (5000, "Manager"),
    (25000, "Senior Manager"),
    (float("inf"), "Director"),
]

APPROVAL_RANK = {"Manager": 1, "Senior Manager": 2, "Director": 3, "VP": 4}


def required_approval_level(amount: float) -> str:
    for threshold, level in APPROVAL_THRESHOLDS:
        if amount <= threshold:
            return level
    return "Director"


def check_policy_violations(df: pd.DataFrame) -> pd.DataFrame:
    violations = df[df["Expense_Amount"] > df["Policy_Limit"]].copy()
    violations["Variance"] = violations["Expense_Amount"] - violations["Policy_Limit"]
    violations["Risk Level"] = violations["Variance"].apply(
        lambda v: "High" if v > 2000 else ("Medium" if v > 500 else "Low")
    )
    return violations[
        ["Employee_Name", "Expense_Amount", "Policy_Limit", "Variance", "Risk Level",
         "Expense_Type", "Department", "Employee_ID"]
    ].reset_index(drop=True)


def check_missing_bills(df: pd.DataFrame) -> pd.DataFrame:
    missing = df[df["Bill_Attached"].str.lower().isin(["no", "n", "false", "0"])].copy()
    missing["Risk Score"] = missing["Expense_Amount"].apply(
        lambda a: min(100, int(40 + a / 500))
    )
    return missing[
        ["Employee_Name", "Expense_Type", "Expense_Amount", "Expense_Date",
         "Risk Score", "Employee_ID", "Department"]
    ].reset_index(drop=True)


def check_personal_expenses(df: pd.DataFrame) -> pd.DataFrame:
    pattern = "|".join(PERSONAL_KEYWORDS)
    mask = df["Expense_Description"].str.lower().str.contains(pattern, na=False)
    personal = df[mask].copy()
    personal["Suspicion Score"] = personal["Expense_Description"].apply(_suspicion_score)
    return personal[
        ["Employee_Name", "Expense_Description", "Expense_Amount",
         "Suspicion Score", "Employee_ID", "Department"]
    ].reset_index(drop=True)


def _suspicion_score(description: str) -> int:
    desc_lower = description.lower()
    score = 50
    for kw in PERSONAL_KEYWORDS:
        if kw in desc_lower:
            score += 10
    return min(100, score)


def check_approval_violations(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, row in df.iterrows():
        amount = float(row["Expense_Amount"])
        required = required_approval_level(amount)
        actual = str(row["Approval_Level"])
        approved = str(row["Manager_Approved"]).lower() in ("yes", "y", "true", "1")
        actual_rank = APPROVAL_RANK.get(actual, 0)
        required_rank = APPROVAL_RANK.get(required, 0)
        violated = actual_rank < required_rank or not approved
        if violated:
            rows.append({
                "Employee_Name": row["Employee_Name"],
                "Claim Value": amount,
                "Required Approval": required,
                "Actual Approval": actual,
                "Status": "Violation" if actual_rank < required_rank else "Not Approved",
                "Employee_ID": row["Employee_ID"],
                "Department": row["Department"],
            })
    return pd.DataFrame(rows)


def check_high_value_without_approval(df: pd.DataFrame, threshold: float = 25000) -> pd.DataFrame:
    high = df[df["Expense_Amount"] >= threshold].copy()
    high = high[high["Manager_Approved"].str.lower().isin(["no", "n", "false", "0"])]
    return high.reset_index(drop=True)
