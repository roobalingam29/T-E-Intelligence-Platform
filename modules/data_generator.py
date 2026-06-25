"""Sample T&E dataset generator for CAP AI Audit Platform."""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta


EXPENSE_TYPES = [
    "Travel - Flight",
    "Travel - Hotel",
    "Travel - Taxi",
    "Meals & Entertainment",
    "Office Supplies",
    "Client Meeting",
    "Training",
    "Communication",
    "Miscellaneous",
]

DEPARTMENTS = ["Finance", "Marketing", "Sales", "IT", "Operations", "HR", "Legal"]
GRADES = ["Analyst", "Senior Analyst", "Manager", "Senior Manager", "Director", "VP"]

PERSONAL_KEYWORDS = [
    "Movie", "Netflix", "Amazon Shopping", "Personal", "Family",
    "Gift", "Party", "Entertainment", "Mall", "Vacation",
]

POLICY_LIMITS = {
    "Travel - Flight": 15000,
    "Travel - Hotel": 8000,
    "Travel - Taxi": 2000,
    "Meals & Entertainment": 3000,
    "Office Supplies": 1500,
    "Client Meeting": 5000,
    "Training": 10000,
    "Communication": 1000,
    "Miscellaneous": 2000,
}


def _required_approval(amount: float) -> str:
    if amount <= 5000:
        return "Manager"
    if amount <= 25000:
        return "Senior Manager"
    return "Director"


def _approval_level_rank(level: str) -> int:
    ranks = {"Manager": 1, "Senior Manager": 2, "Director": 3, "VP": 4}
    return ranks.get(level, 0)


def generate_sample_data(n_records: int = 500, seed: int = 42) -> pd.DataFrame:
    """Generate a realistic sample expense claims dataset with embedded anomalies."""
    rng = np.random.default_rng(seed)
    base_date = datetime(2024, 1, 1)

    records = []
    for i in range(n_records):
        emp_id = f"EMP{rng.integers(1, 81):04d}"
        dept = rng.choice(DEPARTMENTS)
        grade = rng.choice(GRADES)
        exp_type = rng.choice(EXPENSE_TYPES)
        policy_limit = POLICY_LIMITS[exp_type]

        amount = float(rng.lognormal(mean=7.5, sigma=0.8))
        amount = round(min(amount, policy_limit * 1.5), 2)

        expense_date = base_date + timedelta(days=int(rng.integers(0, 365)))
        claim_month = expense_date.strftime("%Y-%m")

        bill_attached = "Yes" if rng.random() > 0.12 else "No"
        required = _required_approval(amount)

        if rng.random() < 0.08:
            approval_level = "Manager"
            manager_approved = "Yes" if amount <= 5000 else "No"
        else:
            if amount <= 5000:
                approval_level = "Manager"
            elif amount <= 25000:
                approval_level = rng.choice(["Manager", "Senior Manager"])
            else:
                approval_level = rng.choice(["Senior Manager", "Director"])
            manager_approved = "Yes" if _approval_level_rank(approval_level) >= _approval_level_rank(required) else "No"

        descriptions = [
            f"{exp_type} for {dept} project",
            f"Business {exp_type.lower()} - client visit",
            f"Official {exp_type.lower()} reimbursement",
            f"Team {exp_type.lower()} expense",
        ]
        description = rng.choice(descriptions)

        if rng.random() < 0.05:
            description = f"{rng.choice(PERSONAL_KEYWORDS)} - {description}"

        if rng.random() < 0.06:
            amount = round(policy_limit * rng.uniform(1.05, 1.45), 2)

        records.append({
            "Employee_ID": emp_id,
            "Employee_Name": f"Employee {emp_id[-3:]}",
            "Department": dept,
            "Grade": grade,
            "Expense_Date": expense_date.strftime("%Y-%m-%d"),
            "Expense_Type": exp_type,
            "Expense_Amount": amount,
            "Policy_Limit": policy_limit,
            "Bill_Attached": bill_attached,
            "Approval_Level": approval_level,
            "Manager_Approved": manager_approved,
            "Expense_Description": description,
            "Claim_Month": claim_month,
        })

    df = pd.DataFrame(records)

    dup_indices = rng.choice(n_records, size=15, replace=False)
    for idx in dup_indices:
        dup_row = df.iloc[idx].copy()
        dup_row["Employee_ID"] = f"EMP{rng.integers(1, 81):04d}"
        dup_row["Employee_Name"] = f"Employee {dup_row['Employee_ID'][-3:]}"
        df = pd.concat([df, pd.DataFrame([dup_row])], ignore_index=True)

    return df.reset_index(drop=True)


def get_expected_columns() -> list[str]:
    return [
        "Employee_ID", "Employee_Name", "Department", "Grade",
        "Expense_Date", "Expense_Type", "Expense_Amount", "Policy_Limit",
        "Bill_Attached", "Approval_Level", "Manager_Approved",
        "Expense_Description", "Claim_Month",
    ]
