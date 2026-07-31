from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, EmailStr, Field, ConfigDict

# --- User Schemas ---
class UserBase(BaseModel):
    email: EmailStr
    status: str = Field(default="active", pattern="^(active|suspended)$")

class UserCreate(UserBase):
    pass

class UserStatusUpdate(BaseModel):
    status: str = Field(..., pattern="^(active|suspended)$")

class UserResponse(UserBase):
    id: int
    model_config = ConfigDict(from_attributes=True)

# --- Plan Schemas ---
class PlanBase(BaseModel):
    name: str
    base_price_cents: int = Field(ge=0, description="Monthly base price in cents")
    monthly_quota: int = Field(ge=0, description="Included quota units per month")
    overage_rate_cents: int = Field(ge=0, description="Overage price per unit in cents")

class PlanCreate(PlanBase):
    pass

class PlanResponse(PlanBase):
    id: int
    model_config = ConfigDict(from_attributes=True)

# --- Subscription Schemas ---
class SubscriptionCreate(BaseModel):
    user_id: int
    plan_id: int

class SubscriptionResponse(BaseModel):
    id: int
    user_id: int
    plan_id: int
    start_date: datetime
    status: str
    model_config = ConfigDict(from_attributes=True)

class SubscriptionDetailResponse(SubscriptionResponse):
    plan: PlanResponse
    model_config = ConfigDict(from_attributes=True)

# --- Usage Log Schemas ---
class UsageLogCreate(BaseModel):
    user_id: int
    units_consumed: int = Field(gt=0, description="Units consumed must be greater than 0")

class UsageLogResponse(BaseModel):
    id: int
    subscription_id: int
    timestamp: datetime
    units_consumed: int
    model_config = ConfigDict(from_attributes=True)

# --- Billing Schemas ---
class MonthlyBillResponse(BaseModel):
    user_id: int
    user_email: str
    user_status: str
    plan_id: int
    plan_name: str
    base_price_cents: int
    monthly_quota: int
    overage_rate_cents: int
    units_consumed: int
    overage_units: int
    quota_used_percentage: float
    base_price_formatted: str
    overage_charge_formatted: str
    total_bill_formatted: str
    total_cents: int
    billing_period: str
