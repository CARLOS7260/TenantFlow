from __future__ import annotations

import json
import os
import time
from datetime import datetime, timedelta, timezone

import redis
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.models import Activity, AuditEvent, Customer, JobType, Organization, Plan, Subscription, SubscriptionStatus

redis_client = redis.from_url(os.getenv('REDIS_URL', 'redis://localhost:6379/0'), decode_responses=True)
api_base_url = os.getenv('API_BASE_URL', 'http://localhost:8000')
jobs_key = os.getenv('JOBS_KEY', 'tenantflow:jobs')


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def ensure_org(db: Session, org_id: int) -> Organization | None:
    return db.get(Organization, org_id)


def add_activity(db: Session, org_id: int, kind: str, title: str, description: str = ''):
    db.add(Activity(org_id=org_id, kind=kind, title=title, description=description))


def add_audit(db: Session, org_id: int, action: str, subject: str, details: str = ''):
    db.add(AuditEvent(org_id=org_id, actor_email='worker@tenantflow.dev', action=action, subject=subject, details=details))


def process_job(job: dict[str, object]) -> None:
    job_type = str(job.get('type', ''))
    with SessionLocal() as db:
        if job_type == JobType.send_welcome_email.value:
            org_id = int(job.get('org_id', 0))
            org = ensure_org(db, org_id)
            if not org:
                return
            add_activity(db, org_id, 'notification.sent', 'Welcome email delivered', 'Email enviado para o workspace e novos contatos')
            add_audit(db, org_id, 'notification.sent', org.slug, 'Welcome email queued and marked as sent')
            db.commit()
            print(f'[{now()}] welcome email sent org={org.slug}')
            return

        if job_type == JobType.renew_subscription.value:
            sub_id = int(job.get('subscription_id', 0))
            sub = db.get(Subscription, sub_id)
            if not sub:
                return
            sub.status = SubscriptionStatus.active
            sub.renewal_date = datetime.now(timezone.utc) + timedelta(days=30)
            add_activity(db, sub.org_id, 'billing.renewed', f'Subscription {sub.id} renewed', 'Worker processed a renewal event')
            add_audit(db, sub.org_id, 'billing.renewed', str(sub.id), 'Renewed by background worker')
            db.commit()
            print(f'[{now()}] renewal processed sub={sub.id}')
            return

        if job_type == JobType.notify_trial_expiring.value:
            sub_id = int(job.get('subscription_id', 0))
            sub = db.get(Subscription, sub_id)
            if not sub:
                return
            add_activity(db, sub.org_id, 'billing.trial_notice', f'Subscription {sub.id} is expiring', 'Trial expiring notification generated')
            add_audit(db, sub.org_id, 'billing.trial.notice', str(sub.id), 'Trial ending notification simulated')
            db.commit()
            print(f'[{now()}] trial notice processed sub={sub.id}')
            return

        if job_type == JobType.upgrade_subscription.value:
            sub_id = int(job.get('subscription_id', 0))
            plan_code = str(job.get('plan_code', ''))
            sub = db.get(Subscription, sub_id)
            if not sub:
                return
            plan = db.query(Plan).filter_by(code=plan_code).first()
            if plan:
                sub.plan_id = plan.id
                sub.status = SubscriptionStatus.active
                add_activity(db, sub.org_id, 'billing.upgrade.worker', f'Subscription {sub.id} aligned', f'Plan synchronized to {plan.name}')
                add_audit(db, sub.org_id, 'billing.upgraded.worker', str(sub.id), f'Plan {plan.code} synchronized')
                db.commit()
                print(f'[{now()}] upgrade synced sub={sub.id} plan={plan.code}')
            return

        print(f'[{now()}] unknown job={job}')


def run() -> None:
    print(f'[{now()}] tenantflow worker started')
    while True:
        try:
            _, payload = redis_client.blpop(jobs_key, timeout=5) or (None, None)
            if not payload:
                continue
            process_job(json.loads(payload))
        except Exception as exc:
            print(f'[{now()}] worker error: {exc}')
            time.sleep(2)


if __name__ == '__main__':
    run()
