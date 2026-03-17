from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from sqlalchemy import DateTime, Enum as SAEnum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Role(str, Enum):
    owner = 'owner'
    admin = 'admin'
    member = 'member'


class SubscriptionStatus(str, Enum):
    trialing = 'trialing'
    active = 'active'
    past_due = 'past_due'
    canceled = 'canceled'


class CustomerStatus(str, Enum):
    active = 'active'
    trial = 'trial'
    churned = 'churned'


class JobType(str, Enum):
    send_welcome_email = 'send_welcome_email'
    renew_subscription = 'renew_subscription'
    notify_trial_expiring = 'notify_trial_expiring'
    upgrade_subscription = 'upgrade_subscription'


class JobStatus(str, Enum):
    pending = 'pending'
    running = 'running'
    succeeded = 'succeeded'
    failed = 'failed'


class Organization(Base):
    __tablename__ = 'organizations'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    industry: Mapped[str] = mapped_column(String(120), default='SaaS')
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    users: Mapped[list['User']] = relationship(back_populates='organization', cascade='all, delete-orphan')
    customers: Mapped[list['Customer']] = relationship(back_populates='organization', cascade='all, delete-orphan')
    subscriptions: Mapped[list['Subscription']] = relationship(back_populates='organization', cascade='all, delete-orphan')
    activities: Mapped[list['Activity']] = relationship(back_populates='organization', cascade='all, delete-orphan')
    audits: Mapped[list['AuditEvent']] = relationship(back_populates='organization', cascade='all, delete-orphan')


class User(Base):
    __tablename__ = 'users'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    org_id: Mapped[int] = mapped_column(ForeignKey('organizations.id'))
    name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(180), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[Role] = mapped_column(SAEnum(Role), default=Role.member)
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    organization: Mapped[Organization] = relationship(back_populates='users')


class Plan(Base):
    __tablename__ = 'plans'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120))
    monthly_price: Mapped[int] = mapped_column(Integer, default=0)
    customer_limit: Mapped[int] = mapped_column(Integer, default=0)
    features: Mapped[str] = mapped_column(Text, default='[]')


class Subscription(Base):
    __tablename__ = 'subscriptions'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    org_id: Mapped[int] = mapped_column(ForeignKey('organizations.id'))
    plan_id: Mapped[int] = mapped_column(ForeignKey('plans.id'))
    status: Mapped[SubscriptionStatus] = mapped_column(SAEnum(SubscriptionStatus), default=SubscriptionStatus.trialing)
    seats: Mapped[int] = mapped_column(Integer, default=1)
    billing_email: Mapped[str] = mapped_column(String(180), default='billing@example.com')
    renewal_date: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    organization: Mapped[Organization] = relationship(back_populates='subscriptions')
    plan: Mapped[Plan] = relationship()


class Customer(Base):
    __tablename__ = 'customers'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    org_id: Mapped[int] = mapped_column(ForeignKey('organizations.id'))
    name: Mapped[str] = mapped_column(String(180))
    email: Mapped[str] = mapped_column(String(180), default='')
    status: Mapped[CustomerStatus] = mapped_column(SAEnum(CustomerStatus), default=CustomerStatus.active)
    mrr: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    organization: Mapped[Organization] = relationship(back_populates='customers')


class Activity(Base):
    __tablename__ = 'activities'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    org_id: Mapped[int] = mapped_column(ForeignKey('organizations.id'))
    kind: Mapped[str] = mapped_column(String(60))
    title: Mapped[str] = mapped_column(String(180))
    description: Mapped[str] = mapped_column(Text, default='')
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    organization: Mapped[Organization] = relationship(back_populates='activities')


class AuditEvent(Base):
    __tablename__ = 'audit_events'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    org_id: Mapped[int] = mapped_column(ForeignKey('organizations.id'))
    actor_email: Mapped[str] = mapped_column(String(180))
    action: Mapped[str] = mapped_column(String(120))
    subject: Mapped[str] = mapped_column(String(180))
    details: Mapped[str] = mapped_column(Text, default='')
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    organization: Mapped[Organization] = relationship(back_populates='audits')


class JobRun(Base):
    __tablename__ = 'job_runs'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    org_id: Mapped[int] = mapped_column(ForeignKey('organizations.id'))
    type: Mapped[JobType] = mapped_column(SAEnum(JobType))
    status: Mapped[JobStatus] = mapped_column(SAEnum(JobStatus), default=JobStatus.pending)
    payload: Mapped[str] = mapped_column(Text, default='{}')
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
