from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RegisterRequest(BaseModel):
    organization_name: str
    slug: str
    owner_name: str
    owner_email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = 'bearer'


class PlanOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    monthly_price: int
    customer_limit: int
    features: str


class OrganizationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    industry: str
    created_at: datetime


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    org_id: int
    name: str
    email: str
    role: str
    is_active: bool
    created_at: datetime


class CustomerCreate(BaseModel):
    name: str
    email: EmailStr = Field(default='customer@example.com')
    status: str = 'active'
    mrr: int = 0


class CustomerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    org_id: int
    name: str
    email: str
    status: str
    mrr: int
    created_at: datetime


class SubscriptionCreate(BaseModel):
    customer_id: int
    plan_code: str
    seats: int = 1
    billing_email: EmailStr = Field(default='billing@example.com')


class SubscriptionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    org_id: int
    plan_id: int
    status: str
    seats: int
    billing_email: str
    renewal_date: datetime
    created_at: datetime


class ActivityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    org_id: int
    kind: str
    title: str
    description: str
    created_at: datetime


class AuditOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    org_id: int
    actor_email: str
    action: str
    subject: str
    details: str
    created_at: datetime


class DashboardSummary(BaseModel):
    organization: OrganizationOut
    user: UserOut
    plans: list[PlanOut]
    customers: list[CustomerOut]
    subscriptions: list[SubscriptionOut]
    activities: list[ActivityOut]
    audits: list[AuditOut]
    metrics: dict
