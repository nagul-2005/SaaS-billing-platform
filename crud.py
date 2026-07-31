from datetime import datetime, timezone
import calendar
from typing import Optional, List, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import func
from models import User, Plan, Subscription, UsageLog
import schemas

# --- User Operations ---
def get_user(db: Session, user_id: int) -> Optional[User]:
    return db.query(User).filter(User.id == user_id).first()

def get_user_by_email(db: Session, email: str) -> Optional[User]:
    return db.query(User).filter(User.email == email).first()

def get_users(db: Session, skip: int = 0, limit: int = 100) -> List[User]:
    return db.query(User).offset(skip).limit(limit).all()

def create_user(db: Session, user: schemas.UserCreate) -> User:
    db_user = User(email=user.email, status=user.status)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

def update_user_status(db: Session, user_id: int, status: str) -> Optional[User]:
    db_user = get_user(db, user_id)
    if db_user:
        db_user.status = status
        db.commit()
        db.refresh(db_user)
    return db_user

# --- Plan Operations ---
def get_plan(db: Session, plan_id: int) -> Optional[Plan]:
    return db.query(Plan).filter(Plan.id == plan_id).first()

def get_plans(db: Session, skip: int = 0, limit: int = 100) -> List[Plan]:
    return db.query(Plan).offset(skip).limit(limit).all()

def create_plan(db: Session, plan: schemas.PlanCreate) -> Plan:
    db_plan = Plan(
        name=plan.name,
        base_price_cents=plan.base_price_cents,
        monthly_quota=plan.monthly_quota,
        overage_rate_cents=plan.overage_rate_cents,
    )
    db.add(db_plan)
    db.commit()
    db.refresh(db_plan)
    return db_plan

# --- Subscription Operations ---
def get_active_subscription(db: Session, user_id: int) -> Optional[Subscription]:
    """Returns the single active subscription for a user, if present."""
    return (
        db.query(Subscription)
        .filter(Subscription.user_id == user_id, Subscription.status == "active")
        .first()
    )

def create_subscription(db: Session, user_id: int, plan_id: int) -> Tuple[Subscription, str]:
    """
    Subscribes a user to a plan. 
    Rule: A user may only have ONE active subscription at a time.
    If an existing active subscription is found, cancel it first.
    """
    # Deactivate any previous active subscriptions
    active_sub = get_active_subscription(db, user_id)
    if active_sub:
        active_sub.status = "canceled"
        db.add(active_sub)

    new_sub = Subscription(
        user_id=user_id,
        plan_id=plan_id,
        start_date=datetime.now(timezone.utc),
        status="active",
    )
    db.add(new_sub)
    db.commit()
    db.refresh(new_sub)
    return new_sub, "Subscribed successfully"

def cancel_subscription(db: Session, user_id: int) -> Optional[Subscription]:
    active_sub = get_active_subscription(db, user_id)
    if active_sub:
        active_sub.status = "canceled"
        db.commit()
        db.refresh(active_sub)
    return active_sub

# --- Usage Log Operations ---
def log_usage(db: Session, user_id: int, units_consumed: int) -> Tuple[Optional[UsageLog], str, int]:
    """
    Rule: Check user's subscription status and user status.
    If canceled or user suspended, strictly reject with error message and status code (400).
    Returns (UsageLog, error_message, status_code).
    """
    user = get_user(db, user_id)
    if not user:
        return None, f"User with ID {user_id} not found.", 404

    if user.status == "suspended":
        return None, f"Usage log rejected: User '{user.email}' is suspended.", 400

    active_sub = get_active_subscription(db, user_id)
    if not active_sub:
        return None, f"Usage log rejected: User '{user.email}' has no active subscription or subscription is canceled.", 400

    usage_log = UsageLog(
        subscription_id=active_sub.id,
        timestamp=datetime.now(timezone.utc),
        units_consumed=units_consumed,
    )
    db.add(usage_log)
    db.commit()
    db.refresh(usage_log)
    return usage_log, "", 201

# --- Billing Calculations ---
def calculate_current_month_bill(db: Session, user_id: int) -> Tuple[Optional[dict], str, int]:
    """
    Calculates bill dynamically on the fly using SQL aggregation.
    Sum all units_consumed for current calendar month.
    Subtract plan's monthly_quota (overage >= 0).
    Multiply overage by overage_rate_cents. Add base_price_cents.
    Format final total as standard dollar amount.
    """
    user = get_user(db, user_id)
    if not user:
        return None, f"User with ID {user_id} not found.", 404

    active_sub = get_active_subscription(db, user_id)
    if not active_sub:
        return None, f"No active subscription found for user '{user.email}'.", 404

    plan = active_sub.plan
    if not plan:
        return None, "Plan details not found for active subscription.", 500

    # Determine calendar month start and end boundaries
    now = datetime.now(timezone.utc)
    start_of_month = datetime(now.year, now.month, 1, 0, 0, 0, tzinfo=timezone.utc)
    
    # Calculate end of current month
    _, last_day = calendar.monthrange(now.year, now.month)
    end_of_month = datetime(now.year, now.month, last_day, 23, 59, 59, 999999, tzinfo=timezone.utc)

    # SQL Aggregation query for sum of units_consumed in current month
    total_units_result = (
        db.query(func.coalesce(func.sum(UsageLog.units_consumed), 0))
        .filter(
            UsageLog.subscription_id == active_sub.id,
            UsageLog.timestamp >= start_of_month,
            UsageLog.timestamp <= end_of_month,
        )
        .scalar()
    )

    total_units_consumed = int(total_units_result)
    overage_units = max(0, total_units_consumed - plan.monthly_quota)
    overage_charge_cents = overage_units * plan.overage_rate_cents
    total_cents = plan.base_price_cents + overage_charge_cents

    quota_used_pct = round((total_units_consumed / plan.monthly_quota * 100), 2) if plan.monthly_quota > 0 else 100.0

    billing_period_str = f"{start_of_month.strftime('%Y-%m-%d')} to {end_of_month.strftime('%Y-%m-%d')}"

    bill_detail = {
        "user_id": user.id,
        "user_email": user.email,
        "user_status": user.status,
        "plan_id": plan.id,
        "plan_name": plan.name,
        "base_price_cents": plan.base_price_cents,
        "monthly_quota": plan.monthly_quota,
        "overage_rate_cents": plan.overage_rate_cents,
        "units_consumed": total_units_consumed,
        "overage_units": overage_units,
        "quota_used_percentage": quota_used_pct,
        "base_price_formatted": f"${plan.base_price_cents / 100:.2f}",
        "overage_charge_formatted": f"${overage_charge_cents / 100:.2f}",
        "total_bill_formatted": f"${total_cents / 100:.2f}",
        "total_cents": total_cents,
        "billing_period": billing_period_str,
    }

    return bill_detail, "", 200

# --- Financial Operations & Platform Analytics ---
def get_financial_summary(db: Session) -> dict:
    """
    Computes overall SaaS financial and metrics summary across active accounts.
    Calculates MRR, ARR, active overage revenue, Gross Monthly Revenue (GMR), and ARPU.
    """
    users = get_users(db)
    plans = get_plans(db)
    active_users = [u for u in users if u.status == "active"]

    total_mrr_cents = 0
    total_overage_cents = 0
    user_billings = []

    for user in users:
        bill_data, err, _ = calculate_current_month_bill(db, user.id)
        if bill_data:
            user_billings.append(bill_data)
            if user.status == "active":
                total_mrr_cents += bill_data["base_price_cents"]
                total_overage_cents += bill_data["overage_units"] * bill_data["overage_rate_cents"]

    gmr_cents = total_mrr_cents + total_overage_cents
    arr_cents = total_mrr_cents * 12
    active_count = len(active_users)
    arpu_cents = (gmr_cents // active_count) if active_count > 0 else 0

    # Cohort breakdown by plan
    cohorts = []
    for plan in plans:
        plan_subs = [b for b in user_billings if b["plan_id"] == plan.id and b["user_status"] == "active"]
        p_users_count = len(plan_subs)
        p_base_cents = p_users_count * plan.base_price_cents
        p_overage_cents = sum(b["overage_units"] * b["overage_rate_cents"] for b in plan_subs)
        p_total_cents = p_base_cents + p_overage_cents
        p_avg_util = round(sum(b["quota_used_percentage"] for b in plan_subs) / p_users_count, 2) if p_users_count > 0 else 0.0

        cohorts.append({
            "plan_name": plan.name,
            "monthly_quota": plan.monthly_quota,
            "base_price_formatted": f"${plan.base_price_cents / 100:.2f}",
            "active_users": p_users_count,
            "base_revenue_formatted": f"${p_base_cents / 100:.2f}",
            "overage_revenue_formatted": f"${p_overage_cents / 100:.2f}",
            "total_revenue_formatted": f"${p_total_cents / 100:.2f}",
            "avg_quota_utilization_pct": p_avg_util,
        })

    # Sort top usage accounts by units_consumed descending
    sorted_users = sorted(user_billings, key=lambda x: x["units_consumed"], reverse=True)[:5]

    return {
        "mrr_formatted": f"${total_mrr_cents / 100:.2f}",
        "arr_formatted": f"${arr_cents / 100:.2f}",
        "overage_revenue_formatted": f"${total_overage_cents / 100:.2f}",
        "gmr_formatted": f"${gmr_cents / 100:.2f}",
        "arpu_formatted": f"${arpu_cents / 100:.2f}",
        "active_users_count": active_count,
        "total_users_count": len(users),
        "cohorts": cohorts,
        "top_users": sorted_users,
    }

