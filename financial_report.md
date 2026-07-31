# Executive SaaS Financial & Revenue Operations Report
**Billing Database Source:** `saas_billing.db`  
**Reporting Period:** July 2026  
**Generated At:** July 30, 2026  

---

> [!IMPORTANT]
> **Executive Summary:**  
> The SaaS platform currently tracks **6 total accounts** (**5 active users**). Base Monthly Recurring Revenue (MRR) stands at **$150.00**, yielding an Annual Run Rate (ARR) of **$1800.00**. Including **$43.19** in active metered overage charges, Gross Monthly Revenue (GMR) totals **$193.19** with an Average Revenue Per User (ARPU) of **$38.63**.

---

## 1. Core SaaS Financial Metrics

| Metric | Primary Active Value | Calculation Basis / Notes |
| :--- | :---: | :--- |
| **Monthly Recurring Revenue (MRR)** | **$150.00** | Sum of base subscription prices across active user accounts |
| **Annual Run Rate (ARR)** | **$1800.00** | Annualized MRR ($150.00 × 12 months) |
| **Metered Overage Revenue** | **$43.19** | Sum of current month overage charges for units exceeding quota |
| **Gross Monthly Revenue (GMR)** | **$193.19** | Active Base MRR + Metered Overage Revenue |
| **Average Revenue Per User (ARPU)** | **$38.63** | Gross Monthly Revenue / 5 Active Users |

---

## 2. Plan Cohort Performance Analysis

| Plan Tier | Active User Count | Base Revenue ($) | Active Overage ($) | Total Revenue ($) | Avg Quota Utilization (%) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Basic** ($$10.00/mo, 500 quota) | 2 | $20.00 | $25.70 | $45.70 | 151.4% |
| **Pro** ($$30.00/mo, 2,500 quota) | 1 | $30.00 | $17.49 | $47.49 | 123.32% |
| **Enterprise** ($$100.00/mo, 10,000 quota) | 1 | $100.00 | $0.00 | $100.00 | 74.56% |

---

## 3. Top Customer Accounts by Consumption & Revenue

| Rank | Customer Email | Account Status | Active Plan | Units Consumed | Base Price ($) | Overage Charge ($) | Total Bill ($) |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **1** | `diana@example.com` | Active | Enterprise | 7,456 | $100.00 | $0.00 | **$100.00** |
| **2** | `alice@example.com` | Active | Pro | 3,083 | $30.00 | $17.49 | **$47.49** |
| **3** | `bob@example.com` | Active | Basic | 944 | $10.00 | $22.20 | **$32.20** |
| **4** | `grok12232@gmail.com` | Active | Basic | 570 | $10.00 | $3.50 | **$13.50** |
| **5** | `charlie@example.com` | Suspended | Basic | 432 | $10.00 | $0.00 | **$10.00** |

---

## 4. Agent Decision Log

> [!WARNING]
> **Primary Action:** recommend_upgrade  
> Users alice@example.com, bob@example.com, grok12232@gmail.com are above plan quota and should be prompted for an upgrade.

> [!CAUTION]
> **Secondary Action:** escalate  
> Suspended accounts charlie@example.com still appear in active subscription analysis and should be reviewed.

---
*Report generated dynamically by the FinancialReporter autonomous agent.*
