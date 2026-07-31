# ⚡ SaaS Metered Billing & Subscription Platform

A FastAPI & SQLite (SQLAlchemy) metered billing platform with integer-cent monetary precision, dynamic SQL bill aggregation, automated unit test coverage, and a Streamlit frontend dashboard with a built-in Financial-Reporter Sub-Agent.

---

## 🚀 How to Run in VS Code Terminal

### 1. Open VS Code Terminal
* Shortcut: Press **`Ctrl + ~`** (or go to **Terminal → New Terminal**).
* Ensure your terminal working directory is the project root: `Saas project`.

---

### 2. Activate Virtual Environment (`venv`)

**In PowerShell:**
```powershell
.\venv\Scripts\Activate.ps1
```
*(If you see an ExecutionPolicy error in PowerShell, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` first, or use `.\venv\Scripts\activate.bat`)*

---

### 3. Seed / Reset Database Data

Populates SQLite `saas_billing.db` with 3 plans, 5 users, active/canceled subscriptions, and ~2,500 usage logs spread across the last 30 days:
```powershell
python seed.py
```

---

### 4. Launch FastAPI Backend Server

In your **1st Terminal tab**, run:
```powershell
uvicorn main:app --reload --port 8000
```
* **Swagger Interactive API Documentation:** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
* **API Root:** [http://127.0.0.1:8000/](http://127.0.0.1:8000/)

---

### 5. Launch Streamlit Frontend Dashboard

Open a **2nd Terminal tab** in VS Code (click the **`+`** icon in the terminal panel) and run:
```powershell
streamlit run app.py
```
* **Streamlit Web Application:** [http://localhost:8501](http://localhost:8501)

---

### 6. Run Pytest Automated Suite

In any terminal tab:
```powershell
pytest test_main.py -v
```

---

### 7. Re-run Financial Reporter Sub-Agent Script

Re-evaluates database metrics for new customers and updates `financial_report.md`:
```powershell
python generate_report.py
```

---

## 📁 Project Structure

```
Saas project/
├── database.py       # SQLAlchemy engine & session maker
├── models.py         # SQLAlchemy ORM schemas (Users, Plans, Subscriptions, UsageLogs)
├── schemas.py        # Pydantic validation & response DTOs
├── crud.py           # Core business logic & SQL bill aggregation
├── main.py           # FastAPI routes & REST endpoints
├── seed.py           # Database seeder (2,500+ usage logs across 30 days)
├── app.py            # Streamlit dashboard & Sub-Agent reporter view
├── generate_report.py# Dynamic Markdown financial report generator
├── test_main.py      # Automated pytest suite (10 test cases)
├── requirements.txt  # Project dependencies
└── saas_billing.db   # SQLite database file
```
