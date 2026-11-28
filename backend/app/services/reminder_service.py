from typing import List, Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from app.models.entities import Interaction, Lead, Notification, Reminder, now_ist
from app.schemas.schemas import ReminderCreate, ReminderUpdate
from app.utils.formatters import today_ist


def _next_reminder_code(db: Session) -> str:
    last = db.query(Reminder).order_by(Reminder.id.desc()).first()
    next_num = (last.id + 4001) if last else 4001
    while db.query(Reminder).filter(Reminder.reminder_code == f"RM-{next_num}").first():
        next_num += 1
    return f"RM-{next_num}"


def list_reminders(
    db: Session,
    bucket: Optional[str] = None,
    priority: Optional[str] = None,
    status_filter: Optional[str] = None,
    lead_id: Optional[int] = None,
) -> List[Reminder]:
    today_str = today_ist().strftime("%Y-%m-%d")
    q = db.query(Reminder)

    if status_filter and status_filter != "All":
        q = q.filter(Reminder.status == status_filter)
    if priority and priority != "All":
        q = q.filter(Reminder.priority == priority)
    if lead_id:
        q = q.filter(Reminder.lead_id == lead_id)

    if bucket == "overdue":
        q = q.filter(Reminder.status == "Pending", Reminder.due_date < today_str)
    elif bucket == "today":
        q = q.filter(Reminder.status == "Pending", Reminder.due_date == today_str)
    elif bucket == "upcoming":
        q = q.filter(Reminder.status == "Pending", Reminder.due_date > today_str)
    elif bucket == "completed":
        q = q.filter(Reminder.status == "Completed")

    return q.order_by(Reminder.due_date.asc(), Reminder.due_time.asc()).all()


def create_reminder(db: Session, payload: ReminderCreate) -> Reminder:
    customer_name = payload.customer_name
    lead = None
    if payload.lead_id:
        lead = db.query(Lead).filter(Lead.id == payload.lead_id).first()
        if not lead:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Associated lead not found")
        customer_name = customer_name or lead.customer_name
        lead.next_follow_up_date = payload.due_date
        lead.updated_at = now_ist()

    reminder = Reminder(
        reminder_code=_next_reminder_code(db),
        lead_id=payload.lead_id,
        customer_name=customer_name,
        title=payload.title,
        description=payload.description,
        due_date=payload.due_date,
        due_time=payload.due_time,
        priority=payload.priority,
        status=payload.status,
    )
    db.add(reminder)
    db.flush()

    if lead:
        db.add(
            Interaction(
                lead_id=lead.id,
                interaction_type="Follow-up",
                direction="Internal",
                summary=f"Follow-up reminder created for {payload.due_date} at {payload.due_time} IST",
                outcome="Pending",
                notes=payload.title,
            )
        )
    db.add(
        Notification(
            title="Follow-up Reminder Scheduled",
            message=f"{payload.title} ({customer_name or 'General'}) due on {payload.due_date} at {payload.due_time} IST.",
            notification_type="Reminder",
            is_read=False,
            related_entity_type="reminder",
            related_entity_id=reminder.id,
        )
    )
    db.commit()
    db.refresh(reminder)
    return reminder


def update_reminder(db: Session, reminder_id: int, payload: ReminderUpdate) -> Reminder:
    reminder = db.query(Reminder).filter(Reminder.id == reminder_id).first()
    if not reminder:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reminder not found")

    prev_status = reminder.status
    updates = payload.model_dump(exclude_unset=True)
    for k, v in updates.items():
        setattr(reminder, k, v)
    reminder.updated_at = now_ist()

    if reminder.lead_id and prev_status != "Completed" and reminder.status == "Completed":
        db.add(
            Interaction(
                lead_id=reminder.lead_id,
                interaction_type="Follow-up",
                direction="Internal",
                summary=f"Follow-up completed: {reminder.title}",
                outcome="Completed",
            )
        )

    db.commit()
    db.refresh(reminder)
    return reminder


def delete_reminder(db: Session, reminder_id: int) -> None:
    reminder = db.query(Reminder).filter(Reminder.id == reminder_id).first()
    if not reminder:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reminder not found")
    db.delete(reminder)
    db.commit()
