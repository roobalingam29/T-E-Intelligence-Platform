# CAP AI – Travel & Expense Audit Intelligence Platform

Enterprise-grade Streamlit application for AI-powered T&E audit analytics.

## Quick Start

```bash
# 1. Navigate to project directory
cd cap-ai-audit-platform

# 2. Create virtual environment (recommended)
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the application
streamlit run app.py
```

The app opens at **http://localhost:8501**

## Project Structure

```
cap-ai-audit-platform/
├── app.py                  # Main Streamlit application
├── requirements.txt        # Python dependencies
├── assets/
│   └── cap-ai-logo.png     # CAP AI company logo
├── styles/
│   └── custom.css          # Glassmorphism & enterprise theme
└── modules/
    ├── data_generator.py   # Sample dataset generator
    ├── policy_rules.py     # Policy & approval validation rules
    ├── duplicate_detection.py
    ├── outlier_analysis.py
    ├── risk_engine.py      # Composite risk scoring engine
    ├── ai_insights.py      # Automated audit observations
    ├── charts.py           # Plotly visualizations
    ├── export_excel.py     # Excel report generation
    └── export_pdf.py       # PDF audit report generation
```

## Features

- **10 Audit Rules**: Policy limits, missing bills, duplicates, personal expenses, approval hierarchy, outliers, risk scoring
- **Interactive Dashboard**: KPI cards, Plotly charts, AgGrid tables
- **AI Insights**: Automated audit observations
- **Export**: Excel, PDF, CSV reports
- **Filters**: Date range, department, employee, expense type, risk level, amount range
- **Dark/Light Mode**: Toggle in sidebar

## Sample Data

Click **Load Sample Dataset** on the Upload Data page to generate 500 sample expense claims with embedded anomalies.

## Deployment

### Streamlit Community Cloud

1. Push the project to a GitHub repository
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Connect your GitHub account and select the repository
4. Set main file path to `app.py`
5. Deploy

### Docker

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8501
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
```

```bash
docker build -t cap-ai-audit .
docker run -p 8501:8501 cap-ai-audit
```

### Azure / AWS / GCP

Deploy the Docker container to any cloud container service (Azure Container Apps, AWS ECS, Google Cloud Run).

## Expected Data Columns

| Column | Description |
|--------|-------------|
| Employee_ID | Unique employee identifier |
| Employee_Name | Employee full name |
| Department | Department name |
| Grade | Employee grade/level |
| Expense_Date | Date of expense (YYYY-MM-DD) |
| Expense_Type | Category of expense |
| Expense_Amount | Claim amount |
| Policy_Limit | Policy limit for expense type |
| Bill_Attached | Yes/No |
| Approval_Level | Actual approval level |
| Manager_Approved | Yes/No |
| Expense_Description | Description text |
| Claim_Month | Claim period (YYYY-MM) |

## Version

v1.0.0 — Powered by CAP AI | Intelligent Audit & Compliance Solutions
