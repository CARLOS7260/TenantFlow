from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models import Customer, CustomerStatus, JobType, Organization, Plan, Role, Subscription, SubscriptionStatus, User
from app.services.audit import record_activity, record_audit
from app.services.queue import enqueue_job
from app.services.security import hash_password

DEFAULT_PLANS = [
    {'code': 'free', 'name': 'Free', 'monthly_price': 0, 'customer_limit': 3, 'features': '["Starter dashboard", "1 workspace", "Basic emails"]'},
    {'code': 'pro', 'name': 'Pro', 'monthly_price': 4900, 'customer_limit': 50, 'features': '["Unlimited seats", "Automations", "Priority support"]'},
    {'code': 'enterprise', 'name': 'Enterprise', 'monthly_price': 14900, 'customer_limit': 500, 'features': '["SLA", "SSO", "Advanced audit"]'},
]


def ensure_default_plans(db: Session) -> list[Plan]:
    plans = db.query(Plan).order_by(Plan.id.asc()).all()
    if plans:
        return plans
    for plan in DEFAULT_PLANS:
        db.add(Plan(**plan))
    db.commit()
    return db.query(Plan).order_by(Plan.id.asc()).all()


def seed_demo_workspace(db: Session) -> tuple[Organization, User]:
    ensure_default_plans(db)
    org = db.query(Organization).filter_by(slug='acme-studio').first()
    if org:
        user = db.query(User).filter_by(email='owner@acme-studio.dev').first()
        return org, user

    org = Organization(name='Acme Studio', slug='acme-studio', industry='Design SaaS')
    db.add(org)
    db.commit(); db.refresh(org)

    owner = User(org_id=org.id, name='Carla Mendes', email='owner@acme-studio.dev', password_hash=hash_password('demo1234'), role=Role.owner)
    db.add(owner)
    db.commit(); db.refresh(owner)

    free = db.query(Plan).filter_by(code='free').first()
    trial = Subscription(org_id=org.id, plan_id=free.id, status=SubscriptionStatus.trialing, seats=1, billing_email=owner.email, renewal_date=datetime.now(timezone.utc) + timedelta(days=14))
    db.add(trial)
    db.commit()

    for idx, name in enumerate(['Northwind Studio', 'Pixel Works', 'Blue Labs'], start=1):
        db.add(Customer(org_id=org.id, name=name, email=f'contact{idx}@example.com', status=CustomerStatus.active, mrr=4900 * idx))
    db.commit()

    record_activity(db, org.id, 'onboarding', 'Workspace criado', 'Ambiente inicial para demonstração e validação do fluxo SaaS')
    record_audit(db, org.id, owner.email, 'organization.seeded', org.slug, 'Demo workspace created')
    db.commit()

    enqueue_job({'type': JobType.send_welcome_email.value, 'org_id': org.id, 'user_id': owner.id})
    return org, owner
