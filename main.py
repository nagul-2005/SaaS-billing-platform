from typing import List
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from database import get_db, engine, Base
import models
import schemas
import crud

# Ensure database tables exist
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="SaaS Metered Billing & Subscription Platform",
    description="FastAPI backend for metered billing, dynamic monthly bill aggregation, and subscription management.",
    version="1.0.0",
)

# Enable CORS for Streamlit frontend interaction
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {
        "status": "healthy",
        "service": "SaaS Metered Billing API",
        "docs_url": "/docs",
    }

# --- User Endpoints ---

@app.post("/users", response_model=schemas.UserResponse, status_code=status.HTTP_201_CREATED, tags=["Users"])
def create_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    db_user = crud.get_user_by_email(db, email=user.email)
    if db_user:
        raise HTTPException(status_code=400, detail="User with this email already exists.")
    return crud.create_user(db=db, user=user)

@app.get("/users", response_model=List[schemas.UserResponse], tags=["Users"])
def read_users(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return crud.get_users(db, skip=skip, limit=limit)

@app.get("/users/{user_id}", response_model=schemas.UserResponse, tags=["Users"])
def read_user(user_id: int, db: Session = Depends(get_db)):
    user = crud.get_user(db, user_id=user_id)
    if not user:
        raise HTTPException(status_code=404, detail=f"User with ID {user_id} not found.")
    return user

@app.patch("/users/{user_id}/status", response_model=schemas.UserResponse, tags=["Users"])
def update_user_status(user_id: int, status_update: schemas.UserStatusUpdate, db: Session = Depends(get_db)):
    updated_user = crud.update_user_status(db, user_id=user_id, status=status_update.status)
    if not updated_user:
        raise HTTPException(status_code=404, detail=f"User with ID {user_id} not found.")
    return updated_user

# --- Plan Endpoints ---

@app.post("/plans", response_model=schemas.PlanResponse, status_code=status.HTTP_201_CREATED, tags=["Plans"])
def create_plan(plan: schemas.PlanCreate, db: Session = Depends(get_db)):
    return crud.create_plan(db=db, plan=plan)

@app.get("/plans", response_model=List[schemas.PlanResponse], tags=["Plans"])
def read_plans(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return crud.get_plans(db, skip=skip, limit=limit)

@app.get("/plans/{plan_id}", response_model=schemas.PlanResponse, tags=["Plans"])
def read_plan(plan_id: int, db: Session = Depends(get_db)):
    plan = crud.get_plan(db, plan_id=plan_id)
    if not plan:
        raise HTTPException(status_code=404, detail=f"Plan with ID {plan_id} not found.")
    return plan

# --- Subscription Endpoints ---

@app.post("/subscriptions", response_model=schemas.SubscriptionResponse, status_code=status.HTTP_201_CREATED, tags=["Subscriptions"])
def subscribe_user(sub: schemas.SubscriptionCreate, db: Session = Depends(get_db)):
    user = crud.get_user(db, user_id=sub.user_id)
    if not user:
        raise HTTPException(status_code=404, detail=f"User with ID {sub.user_id} not found.")
    
    plan = crud.get_plan(db, plan_id=sub.plan_id)
    if not plan:
        raise HTTPException(status_code=404, detail=f"Plan with ID {sub.plan_id} not found.")

    new_sub, msg = crud.create_subscription(db, user_id=sub.user_id, plan_id=sub.plan_id)
    return new_sub

@app.get("/subscriptions/user/{user_id}", response_model=schemas.SubscriptionDetailResponse, tags=["Subscriptions"])
def get_user_subscription(user_id: int, db: Session = Depends(get_db)):
    user = crud.get_user(db, user_id=user_id)
    if not user:
        raise HTTPException(status_code=404, detail=f"User with ID {user_id} not found.")

    active_sub = crud.get_active_subscription(db, user_id=user_id)
    if not active_sub:
        raise HTTPException(status_code=404, detail=f"No active subscription found for user ID {user_id}.")
    return active_sub

# --- Usage Log Endpoint ---

@app.post("/usage", response_model=schemas.UsageLogResponse, status_code=status.HTTP_201_CREATED, tags=["Usage Logs"])
def log_usage(usage: schemas.UsageLogCreate, db: Session = Depends(get_db)):
    """
    Log usage for a user.
    Rule: Query database to check user's subscription status.
    If subscription is canceled or user is suspended, strictly reject with 400 Bad Request.
    """
    log_entry, error_msg, err_status = crud.log_usage(
        db, user_id=usage.user_id, units_consumed=usage.units_consumed
    )
    if error_msg:
        raise HTTPException(status_code=err_status, detail=error_msg)
    return log_entry

# --- Billing Endpoint ---

@app.get("/billing/{user_id}/current-month", response_model=schemas.MonthlyBillResponse, tags=["Billing"])
def get_current_month_bill(user_id: int, db: Session = Depends(get_db)):
    """
    Calculate current month bill dynamically on the fly using SQL aggregation.
    """
    bill_data, error_msg, err_status = crud.calculate_current_month_bill(db, user_id=user_id)
    if error_msg:
        raise HTTPException(status_code=err_status, detail=error_msg)
    return bill_data

# --- Analytics Endpoints ---

@app.get("/analytics/financial-summary", tags=["Analytics"])
def get_financial_analytics(db: Session = Depends(get_db)):
    """
    Returns platform-wide SaaS financial metrics (MRR, ARR, ARPU, GMR, cohort analysis).
    """
    return crud.get_financial_summary(db)

