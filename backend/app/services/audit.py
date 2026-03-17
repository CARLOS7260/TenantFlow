from sqlalchemy.orm import Session

from app.models import Activity, AuditEvent


def record_activity(db: Session, org_id: int, kind: str, title: str, description: str = '') -> Activity:
    activity = Activity(org_id=org_id, kind=kind, title=title, description=description)
    db.add(activity)
    return activity


def record_audit(db: Session, org_id: int, actor_email: str, action: str, subject: str, details: str = '') -> AuditEvent:
    audit = AuditEvent(org_id=org_id, actor_email=actor_email, action=action, subject=subject, details=details)
    db.add(audit)
    return audit
