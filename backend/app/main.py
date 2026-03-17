from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import Base, SessionLocal, engine
from app.deps import get_current_user, get_db, require_internal_token, require_role
from app.models import Activity, AuditEvent, Customer, CustomerStatus, JobType, Organization, Plan, Role, Subscription, SubscriptionStatus, User
from app.schemas import ActivityOut, AuditOut, CustomerCreate, CustomerOut, DashboardSummary, LoginRequest, OrganizationOut, PlanOut, RegisterRequest, SubscriptionCreate, SubscriptionOut, TokenResponse, UserOut
from app.services.audit import record_activity, record_audit
from app.services.demo import ensure_default_plans, seed_demo_workspace
from app.services.queue import enqueue_job
from app.services.security import create_access_token, hash_password, verify_password

Base.metadata.create_all(bind=engine)
with SessionLocal() as db:
    ensure_default_plans(db)
    if not db.query(Organization).count():
        seed_demo_workspace(db)

app = FastAPI(title=settings.app_name, version=settings.api_version)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.cors_origins.split(',')],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)


def _token_for(user: User) -> TokenResponse:
    return TokenResponse(access_token=create_access_token(str(user.id), {'org_id': user.org_id, 'role': user.role.value}))


def _workspace_ready_summary(db: Session, user: User):
    org = db.get(Organization, user.org_id)
    plans = db.query(Plan).order_by(Plan.monthly_price.asc()).all()
    customers = db.query(Customer).filter(Customer.org_id == user.org_id).order_by(Customer.id.desc()).all()
    subscriptions = db.query(Subscription).filter(Subscription.org_id == user.org_id).order_by(Subscription.id.desc()).all()
    activities = db.query(Activity).filter(Activity.org_id == user.org_id).order_by(Activity.id.desc()).limit(10).all()
    audits = db.query(AuditEvent).filter(AuditEvent.org_id == user.org_id).order_by(AuditEvent.id.desc()).limit(10).all()
    metrics = {
        'customers': len(customers),
        'subscriptions': len(subscriptions),
        'mrr': sum(c.mrr for c in customers),
        'trialing': len([s for s in subscriptions if s.status == SubscriptionStatus.trialing]),
        'active': len([s for s in subscriptions if s.status == SubscriptionStatus.active]),
        'past_due': len([s for s in subscriptions if s.status == SubscriptionStatus.past_due]),
    }
    return DashboardSummary(
        organization=OrganizationOut.model_validate(org),
        user=UserOut.model_validate(user),
        plans=[PlanOut.model_validate(p) for p in plans],
        customers=[CustomerOut.model_validate(c) for c in customers],
        subscriptions=[SubscriptionOut.model_validate(s) for s in subscriptions],
        activities=[ActivityOut.model_validate(a) for a in activities],
        audits=[AuditOut.model_validate(a) for a in audits],
        metrics=metrics,
    ).model_dump()


@app.get('/')
def root():
    return {'name': settings.app_name, 'version': settings.api_version, 'message': 'TenantFlow API is running'}


@app.get('/health')
def health():
    return {'status': 'ok', 'service': 'tenantflow-api'}


@app.get('/metrics')
def metrics(db: Session = Depends(get_db)):
    return {
        'organizations': db.query(Organization).count(),
        'users': db.query(User).count(),
        'customers': db.query(Customer).count(),
        'subscriptions': db.query(Subscription).count(),
    }


@app.get('/billing/plans')
def plans(db: Session = Depends(get_db)):
    return [PlanOut.model_validate(plan).model_dump() for plan in db.query(Plan).order_by(Plan.monthly_price.asc()).all()]


@app.post('/auth/login', response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail='Invalid credentials')
    return _token_for(user)


@app.post('/auth/register', response_model=TokenResponse, status_code=201)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    ensure_default_plans(db)
    if db.query(User).filter(User.email == payload.owner_email).first():
        raise HTTPException(status_code=409, detail='Email already exists')
    if db.query(Organization).filter(Organization.slug == payload.slug).first():
        raise HTTPException(status_code=409, detail='Slug already exists')

    org = Organization(name=payload.organization_name, slug=payload.slug)
    db.add(org)
    db.commit(); db.refresh(org)

    user = User(org_id=org.id, name=payload.owner_name, email=payload.owner_email, password_hash=hash_password(payload.password), role=Role.owner)
    db.add(user)
    db.commit(); db.refresh(user)

    free = db.query(Plan).filter_by(code='free').first()
    sub = Subscription(org_id=org.id, plan_id=free.id, status=SubscriptionStatus.trialing, seats=1, billing_email=payload.owner_email, renewal_date=datetime.now(timezone.utc) + timedelta(days=14))
    db.add(sub)
    record_activity(db, org.id, 'onboarding', 'Workspace created', 'Organization onboarded successfully')
    record_audit(db, org.id, user.email, 'organization.created', org.slug, 'Workspace onboarded')
    db.commit()
    enqueue_job({'type': JobType.send_welcome_email.value, 'org_id': org.id, 'user_id': user.id})
    return _token_for(user)


@app.get('/auth/me', response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user


@app.get('/orgs/me', response_model=OrganizationOut)
def my_org(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.get(Organization, user.org_id)


@app.post('/orgs/onboard')
def onboard(payload: dict, db: Session = Depends(get_db)):
    request = RegisterRequest(
        organization_name=payload.get('organization_name', ''),
        slug=payload.get('slug', ''),
        owner_name=payload.get('owner_name', ''),
        owner_email=payload.get('owner_email', ''),
        password=payload.get('password', ''),
    )
    return register(request, db)


@app.get('/dashboard/summary')
def summary(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _workspace_ready_summary(db, user)


@app.get('/customers', response_model=list[CustomerOut])
def list_customers(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(Customer).filter(Customer.org_id == user.org_id).order_by(Customer.id.desc()).all()


@app.post('/customers', response_model=CustomerOut, status_code=201)
def create_customer(payload: CustomerCreate, user: User = Depends(require_role(Role.owner, Role.admin)), db: Session = Depends(get_db)):
    customer_limit = 0
    current_plan = db.query(Plan).join(Subscription, Subscription.plan_id == Plan.id).filter(Subscription.org_id == user.org_id).order_by(Subscription.id.desc()).first()
    if current_plan:
        customer_limit = current_plan.customer_limit
    current_customers = db.query(Customer).filter(Customer.org_id == user.org_id).count()
    if customer_limit and current_customers >= customer_limit:
        raise HTTPException(status_code=403, detail='Customer limit reached for current plan')

    customer = Customer(org_id=user.org_id, name=payload.name, email=str(payload.email), status=CustomerStatus(payload.status), mrr=payload.mrr)
    db.add(customer)
    record_activity(db, user.org_id, 'customer.created', f'Customer {payload.name}', 'Customer added to workspace')
    record_audit(db, user.org_id, user.email, 'customer.created', payload.name, payload.email)
    db.commit(); db.refresh(customer)
    enqueue_job({'type': JobType.send_welcome_email.value, 'org_id': user.org_id, 'customer_id': customer.id})
    return customer


@app.get('/subscriptions', response_model=list[SubscriptionOut])
def list_subscriptions(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(Subscription).filter(Subscription.org_id == user.org_id).order_by(Subscription.id.desc()).all()


@app.post('/subscriptions', response_model=SubscriptionOut, status_code=201)
def create_subscription(payload: SubscriptionCreate, user: User = Depends(require_role(Role.owner, Role.admin)), db: Session = Depends(get_db)):
    customer = db.query(Customer).filter(Customer.id == payload.customer_id, Customer.org_id == user.org_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail='Customer not found')
    plan = db.query(Plan).filter_by(code=payload.plan_code).first()
    if not plan:
        raise HTTPException(status_code=404, detail='Plan not found')
    sub = Subscription(org_id=user.org_id, plan_id=plan.id, status=SubscriptionStatus.trialing if plan.code == 'free' else SubscriptionStatus.active, seats=payload.seats, billing_email=str(payload.billing_email), renewal_date=datetime.now(timezone.utc) + timedelta(days=30))
    db.add(sub)
    record_activity(db, user.org_id, 'subscription.created', f'Subscription {plan.name}', f'Subscription for {customer.name}')
    record_audit(db, user.org_id, user.email, 'subscription.created', plan.code, customer.name)
    db.commit(); db.refresh(sub)
    enqueue_job({'type': JobType.upgrade_subscription.value, 'org_id': user.org_id, 'subscription_id': sub.id, 'plan_code': plan.code})
    return sub


@app.post('/billing/upgrade')
def upgrade_subscription(payload: dict, user: User = Depends(require_role(Role.owner, Role.admin)), db: Session = Depends(get_db)):
    sub_id = int(payload.get('subscription_id', 0))
    plan_code = payload.get('plan_code')
    sub = db.query(Subscription).filter(Subscription.id == sub_id, Subscription.org_id == user.org_id).first()
    plan = db.query(Plan).filter_by(code=plan_code).first()
    if not sub or not plan:
        raise HTTPException(status_code=404, detail='Subscription or plan not found')
    sub.plan_id = plan.id
    sub.status = SubscriptionStatus.active
    record_activity(db, user.org_id, 'billing.upgrade', f'Plan switched to {plan.name}', 'Upgrade applied manually')
    record_audit(db, user.org_id, user.email, 'subscription.upgraded', str(sub.id), plan.code)
    db.commit(); db.refresh(sub)
    enqueue_job({'type': JobType.upgrade_subscription.value, 'org_id': user.org_id, 'subscription_id': sub.id, 'plan_code': plan.code})
    return {'status': 'upgraded', 'subscription_id': sub.id, 'plan_code': plan.code}


@app.post('/billing/simulate-renewal')
def simulate_renewal(payload: dict, user: User = Depends(require_role(Role.owner, Role.admin)), db: Session = Depends(get_db)):
    sub_id = int(payload.get('subscription_id', 0))
    sub = db.query(Subscription).filter(Subscription.id == sub_id, Subscription.org_id == user.org_id).first()
    if not sub:
        raise HTTPException(status_code=404, detail='Subscription not found')
    enqueue_job({'type': JobType.renew_subscription.value, 'org_id': user.org_id, 'subscription_id': sub.id})
    record_activity(db, user.org_id, 'billing.queue', f'Renewal queued for {sub.id}', 'Renewal job queued')
    record_audit(db, user.org_id, user.email, 'billing.renewal.queued', str(sub.id), 'Queued for background worker')
    db.commit()
    return {'status': 'queued', 'subscription_id': sub.id}


@app.post('/billing/simulate-trial-ending')
def simulate_trial_end(payload: dict, user: User = Depends(require_role(Role.owner, Role.admin)), db: Session = Depends(get_db)):
    sub_id = int(payload.get('subscription_id', 0))
    sub = db.query(Subscription).filter(Subscription.id == sub_id, Subscription.org_id == user.org_id).first()
    if not sub:
        raise HTTPException(status_code=404, detail='Subscription not found')
    sub.status = SubscriptionStatus.past_due
    sub.renewal_date = datetime.now(timezone.utc)
    record_activity(db, user.org_id, 'billing.trial_end', f'Subscription {sub.id} expired', 'Simulated trial ending')
    record_audit(db, user.org_id, user.email, 'billing.trial.ended', str(sub.id), 'Trial simulated as ended')
    db.commit(); db.refresh(sub)
    return {'status': 'updated', 'subscription_id': sub.id}


@app.post('/demo/seed')
def demo_seed(db: Session = Depends(get_db)):
    org, user = seed_demo_workspace(db)
    return {'access_token': create_access_token(str(user.id), {'org_id': user.org_id, 'role': user.role.value}), 'organization': {'id': org.id, 'name': org.name, 'slug': org.slug}, 'user': {'id': user.id, 'email': user.email, 'role': user.role.value}}


@app.post('/internal/jobs/refresh')
def internal_refresh(_: None = Depends(require_internal_token)):
    return {'status': 'ok'}
