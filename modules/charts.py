"""Plotly visualization helpers for CAP AI T&E audit."""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

PRIMARY = "#1F4E79"
SECONDARY = "#4F81BD"
ACCENT = "#00B0F0"
SUCCESS = "#28A745"
WARNING = "#FFC107"
DANGER = "#DC3545"

COLOR_SEQUENCE = [PRIMARY, SECONDARY, ACCENT, SUCCESS, WARNING, DANGER]


def monthly_expense_trend(df: pd.DataFrame) -> go.Figure:
    monthly = df.groupby("Claim_Month")["Expense_Amount"].sum().reset_index()
    monthly = monthly.sort_values("Claim_Month")
    fig = px.area(
        monthly, x="Claim_Month", y="Expense_Amount",
        title="Monthly Expense Trend",
        labels={"Expense_Amount": "Total Expense (₹)", "Claim_Month": "Month"},
        color_discrete_sequence=[PRIMARY],
    )
    fig.update_layout(template="plotly_white", height=400)
    return fig


def department_breakdown(df: pd.DataFrame) -> go.Figure:
    dept = df.groupby("Department")["Expense_Amount"].sum().reset_index()
    fig = px.pie(
        dept, values="Expense_Amount", names="Department",
        title="Department Expense Breakdown",
        color_discrete_sequence=COLOR_SEQUENCE,
        hole=0.4,
    )
    fig.update_layout(template="plotly_white", height=400)
    return fig


def policy_violation_trend(df: pd.DataFrame) -> go.Figure:
    viol = df[df["Expense_Amount"] > df["Policy_Limit"]].copy()
    if viol.empty:
        fig = go.Figure()
        fig.add_annotation(text="No policy violations", showarrow=False, font_size=16)
        fig.update_layout(title="Policy Violation Trend", template="plotly_white", height=400)
        return fig
    trend = viol.groupby("Claim_Month").size().reset_index(name="Violations")
    trend = trend.sort_values("Claim_Month")
    fig = px.bar(
        trend, x="Claim_Month", y="Violations",
        title="Policy Violation Trend",
        color_discrete_sequence=[DANGER],
    )
    fig.update_layout(template="plotly_white", height=400)
    return fig


def top_claimants(df: pd.DataFrame, n: int = 10) -> go.Figure:
    top = (
        df.groupby("Employee_Name")["Expense_Amount"]
        .sum()
        .nlargest(n)
        .reset_index()
    )
    fig = px.bar(
        top, x="Expense_Amount", y="Employee_Name", orientation="h",
        title=f"Top {n} Claimants",
        color="Expense_Amount",
        color_continuous_scale=[[0, SECONDARY], [1, PRIMARY]],
    )
    fig.update_layout(template="plotly_white", height=400, yaxis={"categoryorder": "total ascending"})
    return fig


def risk_distribution_chart(dist: dict) -> go.Figure:
    labels = list(dist.keys())
    values = list(dist.values())
    colors_map = {"Low": SUCCESS, "Medium": WARNING, "High": DANGER}
    fig = go.Figure(data=[go.Pie(
        labels=labels, values=values,
        marker={"colors": [colors_map.get(l, PRIMARY) for l in labels]},
        hole=0.45,
    )])
    fig.update_layout(title="Risk Distribution", template="plotly_white", height=400)
    return fig


def approval_compliance_chart(df: pd.DataFrame) -> go.Figure:
    from modules.policy_rules import check_approval_violations
    violations = len(check_approval_violations(df))
    compliant = len(df) - violations
    fig = go.Figure(data=[go.Pie(
        labels=["Compliant", "Non-Compliant"],
        values=[compliant, violations],
        marker={"colors": [SUCCESS, DANGER]},
        hole=0.5,
    )])
    fig.update_layout(title="Approval Compliance %", template="plotly_white", height=400)
    return fig


def expense_category_analysis(df: pd.DataFrame) -> go.Figure:
    cat = df.groupby("Expense_Type").agg(
        Total=("Expense_Amount", "sum"),
        Count=("Expense_Amount", "count"),
    ).reset_index()
    fig = px.treemap(
        cat, path=["Expense_Type"], values="Total",
        title="Expense Category Analysis",
        color="Count",
        color_continuous_scale=[[0, ACCENT], [1, PRIMARY]],
    )
    fig.update_layout(template="plotly_white", height=400)
    return fig


def risk_gauge(avg_score: float) -> go.Figure:
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=avg_score,
        title={"text": "Average Risk Score"},
        gauge={
            "axis": {"range": [0, 100]},
            "bar": {"color": PRIMARY},
            "steps": [
                {"range": [0, 30], "color": "#d4edda"},
                {"range": [30, 60], "color": "#fff3cd"},
                {"range": [60, 100], "color": "#f8d7da"},
            ],
            "threshold": {"line": {"color": DANGER, "width": 4}, "thickness": 0.75, "value": 60},
        },
    ))
    fig.update_layout(template="plotly_white", height=350)
    return fig


def box_plot_outliers(df: pd.DataFrame) -> go.Figure:
    fig = px.box(
        df, x="Department", y="Expense_Amount",
        title="Expense Distribution by Department (Box Plot)",
        color="Department",
        color_discrete_sequence=COLOR_SEQUENCE,
    )
    fig.update_layout(template="plotly_white", height=400, showlegend=False)
    return fig


def scatter_outliers(df: pd.DataFrame) -> go.Figure:
    fig = px.scatter(
        df, x="Expense_Date", y="Expense_Amount",
        color="Department", size="Expense_Amount",
        hover_data=["Employee_Name", "Expense_Type"],
        title="Expense Scatter Plot",
        color_discrete_sequence=COLOR_SEQUENCE,
    )
    fig.update_layout(template="plotly_white", height=400)
    return fig


def histogram_amounts(df: pd.DataFrame) -> go.Figure:
    fig = px.histogram(
        df, x="Expense_Amount", nbins=30,
        title="Expense Amount Distribution",
        color_discrete_sequence=[SECONDARY],
    )
    fig.update_layout(template="plotly_white", height=400)
    return fig


def duplicate_heatmap(pivot: pd.DataFrame) -> go.Figure:
    if pivot.empty:
        fig = go.Figure()
        fig.add_annotation(text="No duplicates found", showarrow=False, font_size=16)
        fig.update_layout(title="Duplicate Heatmap", template="plotly_white", height=400)
        return fig
    fig = px.imshow(
        pivot.values,
        x=pivot.columns.tolist(),
        y=pivot.index.tolist(),
        title="Duplicate Heatmap (Dept × Expense Type)",
        color_continuous_scale=[[0, "#F4F8FC"], [0.5, SECONDARY], [1, DANGER]],
        aspect="auto",
    )
    fig.update_layout(template="plotly_white", height=450)
    return fig
