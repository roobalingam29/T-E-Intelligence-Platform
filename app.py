"""
CAP AI – Travel & Expense Audit Intelligence Platform
Enterprise-grade T&E audit dashboard powered by AI analytics.
"""

import os
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
from st_aggrid import AgGrid, GridOptionsBuilder, GridUpdateMode

from modules.ai_insights import generate_insights
from modules.charts import (
    approval_compliance_chart,
    box_plot_outliers,
    department_breakdown,
    duplicate_heatmap,
    expense_category_analysis,
    histogram_amounts,
    monthly_expense_trend,
    policy_violation_trend,
    risk_distribution_chart,
    risk_gauge,
    scatter_outliers,
    top_claimants,
)
from modules.data_generator import generate_sample_data, get_expected_columns
from modules.duplicate_detection import (
    duplicate_heatmap_data,
    duplicate_summary,
    find_cross_employee_duplicates,
    find_cross_period_duplicates,
    find_duplicates,
)
from modules.export_excel import export_excel_report, export_risk_summary
from modules.export_pdf import export_pdf_report
from modules.outlier_analysis import (
    compute_z_scores,
    department_comparison,
    employee_behavior,
    grade_comparison,
    outlier_employee_count,
    top_outliers,
)
from modules.policy_rules import (
    check_approval_violations,
    check_high_value_without_approval,
    check_missing_bills,
    check_personal_expenses,
    check_policy_violations,
)
from modules.risk_engine import compute_risk_scores, risk_distribution, risk_summary

APP_VERSION = "v1.0.0"
BASE_DIR = Path(__file__).parent
LOGO_PATH = BASE_DIR / "assets" / "cap-ai-logo.png"
CSS_PATH = BASE_DIR / "styles" / "custom.css"

NAV_ITEMS = [
    "Dashboard",
    "Upload Data",
    "Policy Configuration",
    "Duplicate Detection",
    "Approval Validation",
    "Outlier Analysis",
    "Risk Scoring",
    "Executive Summary",
    "Export Reports",
]


def load_css(theme: str = "light"):
    css = CSS_PATH.read_text(encoding="utf-8")
    st.markdown(
        f'<style data-theme="{theme}">{css}</style>',
        unsafe_allow_html=True,
    )


def init_session_state():
    defaults = {
        "df": None,
        "prev_df": None,
        "dark_mode": False,
        "policy_limits": {},
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def render_header():
    logo_b64 = ""
    if LOGO_PATH.exists():
        import base64
        logo_b64 = base64.b64encode(LOGO_PATH.read_bytes()).decode()
        logo_html = f'<img src="data:image/png;base64,{logo_b64}" class="cap-logo" alt="CAP AI Logo">'
    else:
        logo_html = '<div class="cap-logo" style="font-size:3rem;">🏢</div>'

    st.markdown(f"""
    <div class="cap-header">
        {logo_html}
        <h1 class="cap-title">CAP AI</h1>
        <p class="cap-subtitle">Travel & Expense Audit Intelligence Platform</p>
        <p class="cap-tagline">AI-powered continuous monitoring of employee expense claims.</p>
    </div>
    """, unsafe_allow_html=True)


def render_footer():
    st.markdown(f"""
    <div class="cap-footer">
        Powered by <strong>CAP AI</strong> | Intelligent Audit & Compliance Solutions<br>
        <span style="font-size:0.75rem;">{APP_VERSION}</span>
    </div>
    """, unsafe_allow_html=True)


def render_kpi_cards(df: pd.DataFrame):
    scored = compute_risk_scores(df)
    dup_stats = duplicate_summary(df)
    policy_viol = len(check_policy_violations(df))
    missing_bills = len(check_missing_bills(df))
    high_risk = (scored["Risk_Band"] == "High").sum()
    outliers = outlier_employee_count(df)

    kpis = [
        ("📋", "Total Claims", f"{len(df):,}", ""),
        ("💰", "Total Expense Value", f"₹{df['Expense_Amount'].sum():,.0f}", ""),
        ("🚨", "Policy Violations", f"{policy_viol:,}", "danger" if policy_viol else ""),
        ("🔁", "Duplicate Claims", f"{dup_stats['total_duplicate_records']:,}", "warning" if dup_stats['total_duplicate_records'] else ""),
        ("⚠️", "High Risk Claims", f"{high_risk:,}", "danger" if high_risk else ""),
        ("📈", "Outlier Employees", f"{outliers:,}", "warning" if outliers else ""),
        ("📊", "Average Claim Value", f"₹{df['Expense_Amount'].mean():,.0f}", ""),
        ("📄", "Missing Bills", f"{missing_bills:,}", "warning" if missing_bills else ""),
    ]

    cols = st.columns(4)
    for i, (icon, label, value, css_class) in enumerate(kpis):
        with cols[i % 4]:
            st.markdown(f"""
            <div class="kpi-card {css_class}">
                <div class="kpi-icon">{icon}</div>
                <div class="kpi-value">{value}</div>
                <div class="kpi-label">{label}</div>
            </div>
            """, unsafe_allow_html=True)


def aggrid_table(df: pd.DataFrame, height: int = 400, highlight_col: str | None = None):
    if df.empty:
        st.info("No records to display.")
        return
    gb = GridOptionsBuilder.from_dataframe(df)
    gb.configure_pagination(paginationAutoPageSize=False, paginationPageSize=15)
    gb.configure_default_column(filterable=True, sortable=True, resizable=True)
    gb.configure_grid_options(enableRangeSelection=True)
    if highlight_col and highlight_col in df.columns:
        gb.configure_column(highlight_col, cellStyle={"color": "#DC3545", "fontWeight": "bold"})
    grid_options = gb.build()
    AgGrid(
        df, gridOptions=grid_options, height=height,
        update_mode=GridUpdateMode.NO_UPDATE,
        theme="streamlit",
        allow_unsafe_jscode=True,
    )


def apply_filters(df: pd.DataFrame) -> pd.DataFrame:
    st.markdown('<div class="filter-bar">', unsafe_allow_html=True)
    st.markdown("**Advanced Filters**")
    c1, c2, c3 = st.columns(3)
    c4, c5, c6 = st.columns(3)

    with c1:
        depts = ["All"] + sorted(df["Department"].unique().tolist())
        dept_filter = st.selectbox("Department", depts, key="f_dept")
    with c2:
        emps = ["All"] + sorted(df["Employee_Name"].unique().tolist())
        emp_filter = st.selectbox("Employee", emps, key="f_emp")
    with c3:
        types = ["All"] + sorted(df["Expense_Type"].unique().tolist())
        type_filter = st.selectbox("Expense Type", types, key="f_type")
    with c4:
        dates = pd.to_datetime(df["Expense_Date"])
        min_d, max_d = dates.min().date(), dates.max().date()
        date_range = st.date_input("Date Range", value=(min_d, max_d), key="f_date")
    with c5:
        risk_levels = ["All", "Low", "Medium", "High"]
        risk_filter = st.selectbox("Risk Level", risk_levels, key="f_risk")
    with c6:
        amt_range = st.slider(
            "Claim Amount Range (₹)",
            float(df["Expense_Amount"].min()),
            float(df["Expense_Amount"].max()),
            (float(df["Expense_Amount"].min()), float(df["Expense_Amount"].max())),
            key="f_amt",
        )
    st.markdown('</div>', unsafe_allow_html=True)

    filtered = df.copy()
    if dept_filter != "All":
        filtered = filtered[filtered["Department"] == dept_filter]
    if emp_filter != "All":
        filtered = filtered[filtered["Employee_Name"] == emp_filter]
    if type_filter != "All":
        filtered = filtered[filtered["Expense_Type"] == type_filter]
    if len(date_range) == 2:
        filtered = filtered[
            (pd.to_datetime(filtered["Expense_Date"]).dt.date >= date_range[0])
            & (pd.to_datetime(filtered["Expense_Date"]).dt.date <= date_range[1])
        ]
    if risk_filter != "All":
        scored = compute_risk_scores(filtered)
        filtered = scored[scored["Risk_Band"] == risk_filter]
    filtered = filtered[
        (filtered["Expense_Amount"] >= amt_range[0])
        & (filtered["Expense_Amount"] <= amt_range[1])
    ]
    return filtered


def render_insights(df: pd.DataFrame):
    st.markdown('<p class="section-header">🤖 AI Insights</p>', unsafe_allow_html=True)
    insights = generate_insights(df, st.session_state.get("prev_df"))
    for insight in insights:
        st.markdown(f"""
        <div class="insight-card {insight['severity']}">
            <div class="insight-title">{insight['icon']} {insight['title']}</div>
            <div class="insight-text">{insight['text']}</div>
        </div>
        """, unsafe_allow_html=True)


def page_dashboard(df: pd.DataFrame):
    filtered = apply_filters(df)
    render_kpi_cards(filtered)
    render_insights(filtered)

    c1, c2 = st.columns(2)
    with c1:
        st.plotly_chart(monthly_expense_trend(filtered), use_container_width=True)
    with c2:
        st.plotly_chart(department_breakdown(filtered), use_container_width=True)

    c3, c4 = st.columns(2)
    with c3:
        scored = compute_risk_scores(filtered)
        st.plotly_chart(risk_distribution_chart(risk_distribution(filtered)), use_container_width=True)
    with c4:
        st.plotly_chart(approval_compliance_chart(filtered), use_container_width=True)


def page_upload():
    st.markdown('<p class="section-header">📤 Upload Expense Data</p>', unsafe_allow_html=True)

    col1, col2 = st.columns([2, 1])
    with col1:
        uploaded = st.file_uploader(
            "Upload Excel or CSV file",
            type=["xlsx", "xls", "csv"],
            help="Expected columns: Employee_ID, Employee_Name, Department, Grade, etc.",
        )
    with col2:
        st.markdown("### Or use sample data")
        if st.button("Load Sample Dataset", use_container_width=True):
            with st.spinner("Generating sample data..."):
                st.session_state.df = generate_sample_data(500)
                st.session_state.prev_df = generate_sample_data(400, seed=99)
            st.success("Sample dataset loaded (500 records)!")
            st.rerun()

    if uploaded:
        with st.spinner("Processing uploaded file..."):
            try:
                if uploaded.name.endswith(".csv"):
                    df = pd.read_csv(uploaded)
                else:
                    df = pd.read_excel(uploaded)
                expected = get_expected_columns()
                missing = [c for c in expected if c not in df.columns]
                if missing:
                    st.error(f"Missing required columns: {', '.join(missing)}")
                else:
                    st.session_state.df = df
                    st.success(f"✅ **{uploaded.name}** loaded successfully!")
                    st.info(f"📊 **{len(df):,}** rows | **{len(df.columns)}** columns")
            except Exception as e:
                st.error(f"Error reading file: {e}")

    st.markdown("### Expected Columns")
    st.code(", ".join(get_expected_columns()), language=None)


def page_policy_config():
    st.markdown('<p class="section-header">⚙️ Policy Configuration</p>', unsafe_allow_html=True)
    st.markdown("""
    <div class="glass-card">
    Configure expense policy limits and approval hierarchy thresholds.
    </div>
    """, unsafe_allow_html=True)

    st.subheader("Approval Hierarchy")
    st.table(pd.DataFrame({
        "Claim Amount (₹)": ["0 – 5,000", "5,001 – 25,000", "25,001+"],
        "Required Approval": ["Manager", "Senior Manager", "Director"],
    }))

    st.subheader("Default Policy Limits by Expense Type")
    from modules.data_generator import POLICY_LIMITS
    limits_df = pd.DataFrame([
        {"Expense Type": k, "Policy Limit (₹)": v} for k, v in POLICY_LIMITS.items()
    ])
    edited = st.data_editor(limits_df, num_rows="dynamic", use_container_width=True)
    st.session_state.policy_limits = dict(zip(edited["Expense Type"], edited["Policy Limit (₹)"]))

    st.subheader("Personal Expense Keywords")
    from modules.policy_rules import PERSONAL_KEYWORDS
    st.write(", ".join(f"`{kw}`" for kw in PERSONAL_KEYWORDS))


def page_policy_validation(df: pd.DataFrame):
    filtered = apply_filters(df)
    st.markdown('<p class="section-header">🚨 Policy Limit Validation</p>', unsafe_allow_html=True)

    violations = check_policy_violations(filtered)
    if violations.empty:
        st.success("No policy limit violations detected.")
    else:
        st.markdown(f"""
        <div class="violation-banner">
            ⚠️ {len(violations)} claims exceed policy limits
        </div>
        """, unsafe_allow_html=True)
        display_cols = ["Employee_Name", "Expense_Amount", "Policy_Limit", "Variance", "Risk Level"]
        aggrid_table(violations[display_cols], highlight_col="Variance")

    st.subheader("Missing Bill Detection")
    missing = check_missing_bills(filtered)
    if missing.empty:
        st.success("All claims have supporting bills attached.")
    else:
        st.warning(f"⚠️ {len(missing)} claims missing supporting documentation")
        aggrid_table(missing)

    st.subheader("Personal Expense Detection")
    personal = check_personal_expenses(filtered)
    if personal.empty:
        st.success("No personal expense keywords detected.")
    else:
        st.error(f"🎭 {len(personal)} claims flagged for personal expenses")
        aggrid_table(personal, highlight_col="Suspicion Score")


def page_duplicates(df: pd.DataFrame):
    filtered = apply_filters(df)
    st.markdown('<p class="section-header">🔁 Duplicate Claim Detection</p>', unsafe_allow_html=True)

    stats = duplicate_summary(filtered)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Duplicate Records", stats["total_duplicate_records"])
    c2.metric("Duplicate Groups", stats["duplicate_groups"])
    c3.metric("Cross-Employee", stats["cross_employee_duplicates"])
    c4.metric("Cross-Period", stats["cross_period_duplicates"])

    st.subheader("Within-Employee Duplicates")
    dups = find_duplicates(filtered)
    aggrid_table(dups)

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Duplicate Heatmap")
        pivot = duplicate_heatmap_data(filtered)
        st.plotly_chart(duplicate_heatmap(pivot), use_container_width=True)
    with c2:
        st.subheader("Cross-Employee Duplicates")
        cross_emp = find_cross_employee_duplicates(filtered)
        if cross_emp.empty:
            st.info("No cross-employee duplicates found.")
        else:
            aggrid_table(cross_emp, height=350)

    st.subheader("Cross-Period Duplicates")
    cross_period = find_cross_period_duplicates(filtered)
    if cross_period.empty:
        st.info("No cross-period duplicates found.")
    else:
        aggrid_table(cross_period)


def page_approval(df: pd.DataFrame):
    filtered = apply_filters(df)
    st.markdown('<p class="section-header">✅ Approval Hierarchy Validation</p>', unsafe_allow_html=True)

    st.table(pd.DataFrame({
        "Claim Amount (₹)": ["0 – 5,000", "5,001 – 25,000", "25,001+"],
        "Required Approval": ["Manager", "Senior Manager", "Director"],
    }))

    violations = check_approval_violations(filtered)
    if violations.empty:
        st.success("All claims comply with approval hierarchy.")
    else:
        st.warning(f"⚠️ {len(violations)} approval hierarchy violations detected")
        aggrid_table(violations, highlight_col="Status")

    st.subheader("High-Value Claims Without Proper Approval (₹25,000+)")
    high_val = check_high_value_without_approval(filtered)
    if high_val.empty:
        st.success("No unapproved high-value claims.")
    else:
        st.error(f"🚨 {len(high_val)} high-value claims lack proper approval")
        aggrid_table(high_val[["Employee_Name", "Expense_Amount", "Approval_Level", "Manager_Approved", "Department"]])


def page_outliers(df: pd.DataFrame):
    filtered = apply_filters(df)
    st.markdown('<p class="section-header">📈 Outlier Analysis</p>', unsafe_allow_html=True)

    c1, c2, c3 = st.columns(3)
    with c1:
        st.plotly_chart(box_plot_outliers(filtered), use_container_width=True)
    with c2:
        st.plotly_chart(scatter_outliers(filtered), use_container_width=True)
    with c3:
        st.plotly_chart(histogram_amounts(filtered), use_container_width=True)

    st.subheader("Top 10 Outlier Employees")
    outliers = top_outliers(filtered, 10)
    aggrid_table(outliers)

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Department Comparison")
        st.dataframe(department_comparison(filtered), use_container_width=True)
    with c2:
        st.subheader("Grade Comparison")
        st.dataframe(grade_comparison(filtered), use_container_width=True)

    st.subheader("Employee Behavior Analysis")
    st.dataframe(employee_behavior(filtered), use_container_width=True)


def page_risk_scoring(df: pd.DataFrame):
    filtered = apply_filters(df)
    st.markdown('<p class="section-header">⚠️ Risk Scoring Engine</p>', unsafe_allow_html=True)

    scored = compute_risk_scores(filtered)
    avg_risk = scored["Risk_Score"].mean()

    c1, c2 = st.columns(2)
    with c1:
        st.plotly_chart(risk_gauge(avg_risk), use_container_width=True)
    with c2:
        st.plotly_chart(risk_distribution_chart(risk_distribution(filtered)), use_container_width=True)

    st.markdown("""
    **Scoring Weights:** Policy Breach (+30) | Missing Bill (+20) | Duplicate (+40) |
    Personal Expense (+25) | Approval Violation (+35) | Outlier (+30)
    """)
    st.markdown("**Risk Bands:** 0–30 Low | 31–60 Medium | 61–100 High")

    st.subheader("Risk Summary by Employee")
    aggrid_table(risk_summary(filtered))

    st.subheader("All Scored Claims")
    display_cols = [
        "Employee_Name", "Department", "Expense_Type", "Expense_Amount",
        "Risk_Score", "Risk_Band", "Risk_Factors",
    ]
    aggrid_table(scored[display_cols], height=500)


def page_executive(df: pd.DataFrame):
    filtered = apply_filters(df)
    st.markdown('<p class="section-header">📊 Executive Summary</p>', unsafe_allow_html=True)

    c1, c2 = st.columns(2)
    with c1:
        st.plotly_chart(monthly_expense_trend(filtered), use_container_width=True)
    with c2:
        st.plotly_chart(policy_violation_trend(filtered), use_container_width=True)

    c3, c4 = st.columns(2)
    with c3:
        st.plotly_chart(top_claimants(filtered), use_container_width=True)
    with c4:
        st.plotly_chart(expense_category_analysis(filtered), use_container_width=True)

    c5, c6 = st.columns(2)
    with c5:
        st.plotly_chart(risk_distribution_chart(risk_distribution(filtered)), use_container_width=True)
    with c6:
        st.plotly_chart(approval_compliance_chart(filtered), use_container_width=True)

    render_insights(filtered)


def page_export(df: pd.DataFrame):
    st.markdown('<p class="section-header">📥 Export Reports</p>', unsafe_allow_html=True)

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("#### Excel Audit Report")
        st.write("Comprehensive workbook with all audit findings across multiple sheets.")
        excel_data = export_excel_report(df)
        st.download_button(
            "📊 Download Excel Report",
            data=excel_data,
            file_name=f"CAP_AI_Audit_Report_{datetime.now():%Y%m%d}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )

        st.markdown("#### Risk Summary Report")
        risk_data = export_risk_summary(df)
        st.download_button(
            "⚠️ Download Risk Summary",
            data=risk_data,
            file_name=f"CAP_AI_Risk_Summary_{datetime.now():%Y%m%d}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )

    with col2:
        st.markdown("#### PDF Audit Report")
        st.write("Executive PDF with KPIs, risk distribution, and high-risk claim details.")
        pdf_data = export_pdf_report(df)
        st.download_button(
            "📄 Download PDF Report",
            data=pdf_data,
            file_name=f"CAP_AI_Audit_Report_{datetime.now():%Y%m%d}.pdf",
            mime="application/pdf",
            use_container_width=True,
        )

        st.markdown("#### Executive Dashboard Snapshot")
        st.write("Download filtered data as CSV for external analysis.")
        csv_data = compute_risk_scores(df).to_csv(index=False).encode("utf-8")
        st.download_button(
            "📸 Download Dashboard Snapshot (CSV)",
            data=csv_data,
            file_name=f"CAP_AI_Snapshot_{datetime.now():%Y%m%d}.csv",
            mime="text/csv",
            use_container_width=True,
        )


def render_sidebar() -> str:
    with st.sidebar:
        if LOGO_PATH.exists():
            st.image(str(LOGO_PATH), width=80)
        st.markdown('<div class="sidebar-brand-text">CAP AI Audit</div>', unsafe_allow_html=True)
        st.caption("T&E Intelligence Platform")

        st.divider()

        dark = st.toggle("🌙 Dark Mode", value=st.session_state.dark_mode)
        st.session_state.dark_mode = dark

        page = st.radio("Navigation", NAV_ITEMS, label_visibility="collapsed")

        st.divider()
        st.caption(f"Version {APP_VERSION}")
        if st.session_state.df is not None:
            st.success(f"📊 {len(st.session_state.df):,} claims loaded")
        else:
            st.info("No data loaded")

    return page


def main():
    st.set_page_config(
        page_title="CAP AI – T&E Audit Intelligence",
        page_icon="🏢",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    init_session_state()
    theme = "dark" if st.session_state.dark_mode else "light"
    load_css(theme)

    page = render_sidebar()
    render_header()

    df = st.session_state.df

    if df is None and page != "Upload Data":
        st.warning("⚠️ No data loaded. Please upload a file or load sample data from the **Upload Data** page.")
        page_upload()
    elif page == "Upload Data":
        page_upload()
    elif page == "Policy Configuration":
        page_policy_config()
    elif page == "Duplicate Detection":
        page_duplicates(df)
    elif page == "Approval Validation":
        page_approval(df)
    elif page == "Outlier Analysis":
        page_outliers(df)
    elif page == "Risk Scoring":
        page_risk_scoring(df)
    elif page == "Executive Summary":
        page_executive(df)
    elif page == "Export Reports":
        page_export(df)
    else:
        page_dashboard(df)

    render_footer()


if __name__ == "__main__":
    main()
