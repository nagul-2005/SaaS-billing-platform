import os
from datetime import datetime, timezone
from database import SessionLocal
import crud


class SubAgentConfig:
    def __init__(self):
        self.name = "financial_reporter"
        self.description = "Analyzes SaaS financial health, flags quota risks, and generates executive reports."
        self.system_prompt = (
            "You are a financial reporting sub-agent. Collect financial context, analyze risk signals, "
            "branch into relevant actions, and generate a structured markdown report."
        )
        self.permissions = ["read_database", "write_report", "analyze_metrics"]


class FinancialReporterSubAgent:
    def __init__(self):
        self.config = SubAgentConfig()
        self.tools = {
            "collect_financial_context": self._collect_financial_context,
            "analyze_quota_risk": self._analyze_quota_risk,
            "analyze_subscription_leaks": self._analyze_subscription_leaks,
            "generate_markdown_report": self._build_markdown_report,
        }

    def _collect_financial_context(self, db):
        summary = crud.get_financial_summary(db)
        return {
            "summary": summary,
            "generated_at": datetime.now(timezone.utc).strftime("%B %d, %Y"),
            "reporting_period": datetime.now(timezone.utc).strftime("%B %Y"),
        }

    def _analyze_quota_risk(self, top_users):
        over_quota = [u for u in top_users if u["quota_used_percentage"] > 100]
        if over_quota:
            return {
                "action": "recommend_upgrade",
                "severity": "high",
                "message": f"Users {', '.join([u['user_email'] for u in over_quota])} are above plan quota and should be prompted for an upgrade.",
            }
        return {"action": "monitor", "severity": "low", "message": "No quota overruns detected; monitor usage trends."}

    def _analyze_subscription_leaks(self, top_users):
        leaked = [u for u in top_users if u["user_status"] == "suspended"]
        if leaked:
            return {
                "action": "escalate",
                "severity": "medium",
                "message": f"Suspended accounts {', '.join([u['user_email'] for u in leaked])} still appear in active subscription analysis and should be reviewed.",
            }
        return {"action": "monitor", "severity": "low", "message": "No suspended-account subscription leakage detected."}

    def _build_markdown_report(self, context, decision, secondary_decision):
        summary = context["summary"]
        now = datetime.now(timezone.utc)
        current_month_name = now.strftime("%B %Y")
        today_date_str = now.strftime("%B %d, %Y")

        cohorts = summary.get("cohorts", [])
        top_users = summary.get("top_users", [])

        cohort_table_rows = []
        for c in cohorts:
            cohort_table_rows.append(
                f"| **{c['plan_name']}** (${c['base_price_formatted']}/mo, {c['monthly_quota']:,} quota) | {c['active_users']} | {c['base_revenue_formatted']} | {c['overage_revenue_formatted']} | {c['total_revenue_formatted']} | {c['avg_quota_utilization_pct']}% |"
            )
        cohort_table_md = "\n".join(cohort_table_rows)

        top_users_rows = []
        for i, u in enumerate(top_users, start=1):
            top_users_rows.append(
                f"| **{i}** | `{u['user_email']}` | {u['user_status'].capitalize()} | {u['plan_name']} | {u['units_consumed']:,} | {u['base_price_formatted']} | {u['overage_charge_formatted']} | **{u['total_bill_formatted']}** |"
            )
        top_users_md = "\n".join(top_users_rows)

        return f"""# Executive SaaS Financial & Revenue Operations Report
**Billing Database Source:** `saas_billing.db`  
**Reporting Period:** {current_month_name}  
**Generated At:** {today_date_str}  

---

> [!IMPORTANT]
> **Executive Summary:**  
> The SaaS platform currently tracks **{summary['total_users_count']} total accounts** (**{summary['active_users_count']} active users**). Base Monthly Recurring Revenue (MRR) stands at **{summary['mrr_formatted']}**, yielding an Annual Run Rate (ARR) of **{summary['arr_formatted']}**. Including **{summary['overage_revenue_formatted']}** in active metered overage charges, Gross Monthly Revenue (GMR) totals **{summary['gmr_formatted']}** with an Average Revenue Per User (ARPU) of **{summary['arpu_formatted']}**.

---

## 1. Core SaaS Financial Metrics

| Metric | Primary Active Value | Calculation Basis / Notes |
| :--- | :---: | :--- |
| **Monthly Recurring Revenue (MRR)** | **{summary['mrr_formatted']}** | Sum of base subscription prices across active user accounts |
| **Annual Run Rate (ARR)** | **{summary['arr_formatted']}** | Annualized MRR ({summary['mrr_formatted']} × 12 months) |
| **Metered Overage Revenue** | **{summary['overage_revenue_formatted']}** | Sum of current month overage charges for units exceeding quota |
| **Gross Monthly Revenue (GMR)** | **{summary['gmr_formatted']}** | Active Base MRR + Metered Overage Revenue |
| **Average Revenue Per User (ARPU)** | **{summary['arpu_formatted']}** | Gross Monthly Revenue / {summary['active_users_count']} Active Users |

---

## 2. Plan Cohort Performance Analysis

| Plan Tier | Active User Count | Base Revenue ($) | Active Overage ($) | Total Revenue ($) | Avg Quota Utilization (%) |
| :--- | :---: | :---: | :---: | :---: | :---: |
{cohort_table_md}

---

## 3. Top Customer Accounts by Consumption & Revenue

| Rank | Customer Email | Account Status | Active Plan | Units Consumed | Base Price ($) | Overage Charge ($) | Total Bill ($) |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
{top_users_md}

---

## 4. Agent Decision Log

> [!WARNING]
> **Primary Action:** {decision['action']}  
> {decision['message']}

> [!CAUTION]
> **Secondary Action:** {secondary_decision['action']}  
> {secondary_decision['message']}

---
*Report generated dynamically by the FinancialReporter autonomous agent.*
"""

    def execute(self):
        db = SessionLocal()
        try:
            context = self.tools["collect_financial_context"](db)
            top_users = context["summary"].get("top_users", [])

            primary_decision = self.tools["analyze_quota_risk"](top_users)
            secondary_decision = self.tools["analyze_subscription_leaks"](top_users)

            report_md = self.tools["generate_markdown_report"](context, primary_decision, secondary_decision)
            report_path = os.path.join(os.getcwd(), "financial_report.md")

            with open(report_path, "w", encoding="utf-8") as f:
                f.write(report_md)

            return {
                "status": "completed",
                "phase": "completed",
                "report_path": report_path,
                "decision": primary_decision,
                "secondary_decision": secondary_decision,
                "phase_results": {
                    "financial_context": {
                        "active_users": context["summary"]["active_users_count"],
                        "mrr": context["summary"]["mrr_formatted"],
                        "gmr": context["summary"]["gmr_formatted"],
                    }
                },
                "sub_agent": self.config.name,
            }
        finally:
            db.close()


def run_autonomous_financial_report_agent():
    agent = FinancialReporterSubAgent()
    return agent.execute()


def generate_financial_report_markdown():
    result = run_autonomous_financial_report_agent()
    return result["status"] == "completed"


if __name__ == "__main__":
    run_autonomous_financial_report_agent()
