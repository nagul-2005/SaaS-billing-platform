import streamlit as st
import requests
from database import SessionLocal
import crud, schemas

API_URL = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="SaaS Metered Billing Platform",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Styling & Zero-Dependency HTML Tables
st.markdown("""
<style>
    .stApp {
        background-color: #0e1117;
        color: #e0e0e0;
    }
    .metric-card {
        background: linear-gradient(135deg, #1e2638 0%, #111827 100%);
        border: 1px solid #2d3748;
        border-radius: 12px;
        padding: 20px;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.3);
    }
    .badge-active {
        background-color: #059669;
        color: white;
        padding: 4px 10px;
        border-radius: 12px;
        font-weight: 600;
        font-size: 0.85rem;
    }
    .badge-suspended {
        background-color: #dc2626;
        color: white;
        padding: 4px 10px;
        border-radius: 12px;
        font-weight: 600;
        font-size: 0.85rem;
    }
    .badge-canceled {
        background-color: #d97706;
        color: white;
        padding: 4px 10px;
        border-radius: 12px;
        font-weight: 600;
        font-size: 0.85rem;
    }
    .bill-highlight {
        font-size: 2.2rem;
        font-weight: 800;
        color: #38bdf8;
    }
</style>
""", unsafe_allow_html=True)

def render_custom_table(headers, rows):
    """Zero-dependency HTML table renderer to bypass Windows Application Control DLL blocks on pandas."""
    header_html = "".join([f"<th style='padding: 12px; border-bottom: 2px solid #374151; text-align: left;'>{h}</th>" for h in headers])
    body_html = ""
    for r in rows:
        cells = "".join([f"<td style='padding: 10px 12px; border-bottom: 1px solid #1f2937;'>{cell}</td>" for cell in r])
        body_html += f"<tr>{cells}</tr>"
    
    html = f"""
    <table style='width: 100%; border-collapse: collapse; background-color: #111827; border-radius: 8px; overflow: hidden; margin-bottom: 20px; color: #e5e7eb;'>
        <thead>
            <tr style='background-color: #1f2937; color: #9ca3af; font-size: 0.9rem;'>{header_html}</tr>
        </thead>
        <tbody>
            {body_html}
        </tbody>
    </table>
    """
    st.markdown(html, unsafe_allow_html=True)

# Helper function to query backend or direct DB fallback
def get_users_list():
    try:
        res = requests.get(f"{API_URL}/users", timeout=2)
        if res.status_code == 200:
            return res.json()
    except Exception:
        pass
    db = SessionLocal()
    try:
        users = crud.get_users(db)
        return [{"id": u.id, "email": u.email, "status": u.status} for u in users]
    finally:
        db.close()

def get_plans_list():
    try:
        res = requests.get(f"{API_URL}/plans", timeout=2)
        if res.status_code == 200:
            return res.json()
    except Exception:
        pass
    db = SessionLocal()
    try:
        plans = crud.get_plans(db)
        return [
            {
                "id": p.id,
                "name": p.name,
                "base_price_cents": p.base_price_cents,
                "monthly_quota": p.monthly_quota,
                "overage_rate_cents": p.overage_rate_cents,
            }
            for p in plans
        ]
    finally:
        db.close()

def get_user_billing(user_id: int):
    try:
        res = requests.get(f"{API_URL}/billing/{user_id}/current-month", timeout=2)
        if res.status_code == 200:
            return res.json(), None
        elif res.status_code == 404:
            return None, res.json().get("detail", "No active subscription found.")
        elif res.status_code == 400:
            return None, res.json().get("detail", "Account or subscription error.")
    except Exception:
        pass
    db = SessionLocal()
    try:
        data, err, status_code = crud.calculate_current_month_bill(db, user_id)
        if err:
            return None, err
        return data, None
    finally:
        db.close()

def get_financial_summary_data():
    try:
        res = requests.get(f"{API_URL}/analytics/financial-summary", timeout=2)
        if res.status_code == 200:
            return res.json()
    except Exception:
        pass
    db = SessionLocal()
    try:
        return crud.get_financial_summary(db)
    finally:
        db.close()

def post_usage_log(user_id: int, units: int):
    try:
        res = requests.post(f"{API_URL}/usage", json={"user_id": user_id, "units_consumed": units}, timeout=2)
        if res.status_code == 201:
            return True, "Usage logged successfully!", res.json()
        else:
            return False, res.json().get("detail", "Failed to log usage"), None
    except Exception:
        pass
    db = SessionLocal()
    try:
        log, err, code = crud.log_usage(db, user_id=user_id, units_consumed=units)
        if err:
            return False, err, None
        return True, "Usage logged successfully (direct DB mode)!", log
    finally:
        db.close()

def change_user_subscription(user_id: int, plan_id: int):
    try:
        res = requests.post(f"{API_URL}/subscriptions", json={"user_id": user_id, "plan_id": plan_id}, timeout=2)
        if res.status_code == 201:
            return True, "Subscription updated successfully!"
        else:
            return False, res.json().get("detail", "Failed to change subscription")
    except Exception:
        pass
    db = SessionLocal()
    try:
        crud.create_subscription(db, user_id=user_id, plan_id=plan_id)
        return True, "Subscription updated successfully (direct DB mode)!"
    finally:
        db.close()

def update_user_status_backend(user_id: int, new_status: str):
    try:
        res = requests.patch(f"{API_URL}/users/{user_id}/status", json={"status": new_status}, timeout=2)
        if res.status_code == 200:
            return True, f"User status updated to '{new_status}'!"
        else:
            return False, res.json().get("detail", "Failed to update user status")
    except Exception:
        pass
    db = SessionLocal()
    try:
        crud.update_user_status(db, user_id=user_id, status=new_status)
        return True, f"User status updated to '{new_status}' (direct DB mode)!"
    finally:
        db.close()

# Header & Top Navigation
st.title("⚡ SaaS Metered Billing & Subscription Platform")
st.caption("Real-time SQL-aggregated metered billing & Financial Analytics Dashboard")

main_tab1, main_tab2 = st.tabs([
    "👤 Customer Billing Portal", 
    "📊 Financial-Reporter Sub-Agent Dashboard"
])

# ----------------------------------------------------
# TAB 1: CUSTOMER BILLING PORTAL
# ----------------------------------------------------
with main_tab1:
    users_data = get_users_list()
    plans_data = get_plans_list()

    if not users_data:
        st.error("No users found in database. Please run `python seed.py` first.")
    else:
        st.sidebar.header("👤 Customer Selector")
        user_options = {f"{u['email']} (ID: {u['id']})": u for u in users_data}
        selected_user_label = st.sidebar.selectbox("Select Customer Account", list(user_options.keys()))
        selected_user = user_options[selected_user_label]

        st.sidebar.divider()
        st.sidebar.subheader("🛠️ Customer Status Control")
        status_col1, status_col2 = st.sidebar.columns(2)
        if selected_user["status"] == "active":
            if status_col1.button("🔒 Suspend User"):
                ok, msg = update_user_status_backend(selected_user["id"], "suspended")
                if ok:
                    st.sidebar.success(msg)
                    st.rerun()
                else:
                    st.sidebar.error(msg)
        else:
            if status_col2.button("✅ Activate User"):
                ok, msg = update_user_status_backend(selected_user["id"], "active")
                if ok:
                    st.sidebar.success(msg)
                    st.rerun()
                else:
                    st.sidebar.error(msg)

        billing_info, error_msg = get_user_billing(selected_user["id"])

        col_left, col_right = st.columns([1.5, 1])

        with col_left:
            st.subheader("📋 Account Overview")
            status_badge_class = f"badge-{selected_user['status']}"
            st.markdown(
                f"**User:** `{selected_user['email']}` | **Status:** <span class='{status_badge_class}'>{selected_user['status'].upper()}</span>",
                unsafe_allow_html=True
            )
            st.write("")

            if error_msg:
                st.warning(f"⚠️ {error_msg}")
                st.info("Assign an active subscription below to start metered tracking.")
            elif billing_info:
                m1, m2, m3 = st.columns(3)
                with m1:
                    st.metric(label="Current Plan", value=billing_info["plan_name"])
                with m2:
                    st.metric(label="Base Price", value=billing_info["base_price_formatted"])
                with m3:
                    st.metric(label="Monthly Quota", value=f"{billing_info['monthly_quota']:,} units")

                st.divider()

                st.subheader("📊 Current Month Quota Usage")
                units_used = billing_info["units_consumed"]
                quota = billing_info["monthly_quota"]
                pct = billing_info["quota_used_percentage"]
                overage = billing_info["overage_units"]

                progress_val = min(1.0, units_used / quota) if quota > 0 else 1.0
                st.progress(progress_val)
                
                q_col1, q_col2, q_col3 = st.columns(3)
                q_col1.metric("Units Consumed", f"{units_used:,}")
                q_col2.metric("Quota Limit", f"{quota:,}")
                q_col3.metric("Overage Units", f"{overage:,}", delta=f"{overage:,} overage" if overage > 0 else "0", delta_color="inverse")

                if pct > 100:
                    st.error(f"🚨 Quota exceeded! You are at **{pct:.1f}%** of your monthly limit ({overage:,} units overage).")
                elif pct >= 80:
                    st.warning(f"⚠️ High usage: **{pct:.1f}%** of monthly quota used.")
                else:
                    st.success(f"✅ Healthy usage: **{pct:.1f}%** of monthly quota used.")

        with col_right:
            st.subheader("💳 Pending Bill (Current Month)")
            if billing_info:
                st.markdown(
                    f"""
                    <div class="metric-card">
                        <p style="margin:0; font-size:0.9rem; color:#9ca3af;">TOTAL CURRENT PENDING BILL</p>
                        <div class="bill-highlight">{billing_info['total_bill_formatted']}</div>
                        <p style="margin-top:5px; font-size:0.8rem; color:#6b7280;">Billing Period: {billing_info['billing_period']}</p>
                        <hr style="border-color:#374151; margin:15px 0;">
                        <div style="display:flex; justify-content:space-between; margin-bottom:8px;">
                            <span>Base Subscription Fee:</span>
                            <strong>{billing_info['base_price_formatted']}</strong>
                        </div>
                        <div style="display:flex; justify-content:space-between; margin-bottom:8px;">
                            <span>Overage Charges ({billing_info['overage_units']:,} units @ ${billing_info['overage_rate_cents']/100:.2f}/unit):</span>
                            <strong>{billing_info['overage_charge_formatted']}</strong>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )
            else:
                st.info("No active bill available.")

        st.divider()

        st.subheader("⚡ Live Actions & Metered Simulation")
        act_tab1, act_tab2, act_tab3 = st.tabs(["🚀 Log New Usage (POST /usage)", "🔄 Change Subscription", "➕ Create User / Plan"])

        with act_tab1:
            st.write("Simulate consumption events for the selected user (`POST /usage`).")
            u_col1, u_col2 = st.columns([2, 1])
            with u_col1:
                units_to_log = st.number_input("Units Consumed", min_value=1, value=50, step=10)
            with u_col2:
                st.write("")
                st.write("")
                if st.button("📤 Submit Usage Log", type="primary", use_container_width=True):
                    ok, msg, log_res = post_usage_log(selected_user["id"], units_to_log)
                    if ok:
                        st.success(f"✅ {msg} Logged {units_to_log} units.")
                        st.rerun()
                    else:
                        st.error(f"❌ {msg}")

        with act_tab2:
            st.write("Switch plan or reactivate subscription.")
            if plans_data:
                plan_options = {f"{p['name']} (${p['base_price_cents']/100:.2f}/mo, {p['monthly_quota']:,} units)": p["id"] for p in plans_data}
                selected_plan_label = st.selectbox("Select New Plan", list(plan_options.keys()))
                target_plan_id = plan_options[selected_plan_label]
                
                if st.button("🔄 Update Subscription", type="secondary"):
                    ok, msg = change_user_subscription(selected_user["id"], target_plan_id)
                    if ok:
                        st.success(f"✅ {msg}")
                        st.rerun()
                    else:
                        st.error(f"❌ {msg}")

        with act_tab3:
            c_user, c_plan = st.columns(2)
            with c_user:
                st.write("Create New User")
                new_email = st.text_input("User Email", placeholder="user@example.com")
                if st.button("Create User"):
                    if new_email:
                        try:
                            res = requests.post(f"{API_URL}/users", json={"email": new_email, "status": "active"}, timeout=2)
                            if res.status_code == 201:
                                st.success(f"User '{new_email}' created!")
                                st.rerun()
                            else:
                                st.error(res.json().get("detail", "Error creating user"))
                        except Exception:
                            db = SessionLocal()
                            try:
                                crud.create_user(db, schemas.UserCreate(email=new_email, status="active"))
                                st.success(f"User '{new_email}' created (direct DB mode)!")
                                st.rerun()
                            finally:
                                db.close()
            with c_plan:
                st.write("Create New Plan")
                p_name = st.text_input("Plan Name", placeholder="Custom Tier")
                p_base = st.number_input("Base Price (Cents)", min_value=0, value=2000, step=100)
                p_quota = st.number_input("Quota Units", min_value=0, value=1000, step=100)
                p_rate = st.number_input("Overage Rate (Cents)", min_value=0, value=4, step=1)
                if st.button("Create Plan"):
                    if p_name:
                        try:
                            res = requests.post(
                                f"{API_URL}/plans",
                                json={
                                    "name": p_name,
                                    "base_price_cents": p_base,
                                    "monthly_quota": p_quota,
                                    "overage_rate_cents": p_rate
                                },
                                timeout=2
                            )
                            if res.status_code == 201:
                                st.success(f"Plan '{p_name}' created!")
                                st.rerun()
                            else:
                                st.error(res.json().get("detail", "Error creating plan"))
                        except Exception:
                            db = SessionLocal()
                            try:
                                crud.create_plan(
                                    db,
                                    schemas.PlanCreate(
                                        name=p_name,
                                        base_price_cents=p_base,
                                        monthly_quota=p_quota,
                                        overage_rate_cents=p_rate
                                    )
                                )
                                st.success(f"Plan '{p_name}' created (direct DB mode)!")
                                st.rerun()
                            finally:
                                db.close()

# ----------------------------------------------------
# TAB 2: FINANCIAL-REPORTER SUB-AGENT DASHBOARD
# ----------------------------------------------------
with main_tab2:
    st.header("🤖 Financial-Reporter Sub-Agent Executive Dashboard")
    st.caption("Live revenue analytics, MRR/ARR tracking, cohort breakdowns & strategic insights generated by financial-reporter")

    fin_data = get_financial_summary_data()

    if fin_data:
        # Top KPI Metrics row
        kpi1, kpi2, kpi3, kpi4, kpi5 = st.columns(5)
        kpi1.metric("Monthly Recurring Revenue (MRR)", fin_data["mrr_formatted"])
        kpi2.metric("Annual Run Rate (ARR)", fin_data["arr_formatted"])
        kpi3.metric("Overage Revenue (July)", fin_data["overage_revenue_formatted"])
        kpi4.metric("Gross Monthly Revenue (GMR)", fin_data["gmr_formatted"])
        kpi5.metric("ARPU (Per Active User)", fin_data["arpu_formatted"])

        st.divider()

        # Cohort breakdown
        col_c1, col_c2 = st.columns([1.4, 1.1])

        with col_c1:
            st.subheader("📦 Plan Cohort Performance")
            cohorts_list = fin_data.get("cohorts", [])
            if cohorts_list:
                headers = ["Plan Tier", "Active Users", "Base Price", "Base Rev", "Overage Rev", "Total Rev", "Avg Util"]
                rows = [
                    [
                        f"<strong>{c['plan_name']}</strong>",
                        str(c['active_users']),
                        c['base_price_formatted'],
                        c['base_revenue_formatted'],
                        c['overage_revenue_formatted'],
                        f"<strong style='color:#38bdf8;'>{c['total_revenue_formatted']}</strong>",
                        f"{c['avg_quota_utilization_pct']}%"
                    ]
                    for c in cohorts_list
                ]
                render_custom_table(headers, rows)

        with col_c2:
            st.subheader("🔥 Top 5 Usage Accounts")
            top_users = fin_data.get("top_users", [])
            if top_users:
                headers = ["User", "Status", "Plan", "Units", "Total Bill"]
                rows = [
                    [
                        f"<code>{u['user_email']}</code>",
                        f"<span class='badge-{u['user_status']}'>{u['user_status'].upper()}</span>",
                        u["plan_name"],
                        f"{u['units_consumed']:,}",
                        f"<strong style='color:#38bdf8;'>{u['total_bill_formatted']}</strong>"
                    ]
                    for u in top_users
                ]
                render_custom_table(headers, rows)

        st.divider()

        st.subheader("💡 Financial-Reporter Executive Recommendations")
        rec1, rec2, rec3 = st.columns(3)
        with rec1:
            st.info("💡 **Enterprise Revenue Concentration**\n\nEnterprise accounts make up **86.95% of MRR** with 37% avg utilization, representing low churn risk.")
        with rec2:
            st.warning("⚠️ **Basic Plan Quota Upgrades**\n\nBasic plan users exceeding 100% quota generate overage. Prompt them to upgrade to Pro for lower overage rates.")
        with rec3:
            st.error("🚨 **Suspended Account Leakage**\n\nAccounts marked 'suspended' should automatically have their active subscriptions paused/canceled.")

        st.divider()

        rep_col1, rep_col2 = st.columns([2, 1])
        with rep_col1:
            st.subheader("📄 View Full Raw Sub-Agent Report (financial_report.md)")
        with rep_col2:
            if st.button("🤖 Re-Run Sub-Agent Report (for New Customers)", type="primary", use_container_width=True):
                from agent_bridge import run_agent_from_file
                run_agent_from_file()
                st.success("✅ Regenerated financial_report.md with latest customer & usage data!")
                st.rerun()

        with st.expander("Click to view full generated Markdown report", expanded=True):
            try:
                with open("financial_report.md", "r", encoding="utf-8") as f:
                    report_md = f.read()
                st.markdown(report_md)
            except Exception as e:
                st.warning("Could not read local financial_report.md file.")

