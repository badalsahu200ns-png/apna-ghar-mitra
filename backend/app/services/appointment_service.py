from datetime import datetime, timedelta
from typing import List, Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from app.models.entities import Appointment, Interaction, Lead, Notification, Property, now_ist
from app.schemas.schemas import (
    AppointmentCreate,
    AppointmentUpdate,
    AvailableSlotsResponse,
    SlotOption,
)

STANDARD_SLOTS = [
    ("09:30", "10:30", "09:30 AM – 10:30 AM"),
    ("11:00", "12:00", "11:00 AM – 12:00 PM"),
    ("12:30", "13:30", "12:30 PM – 01:30 PM"),
    ("15:00", "16:00", "03:00 PM – 04:00 PM"),
    ("16:30", "17:30", "04:30 PM – 05:30 PM"),
    ("18:00", "19:00", "06:00 PM – 07:00 PM"),
]


def _next_appointment_code(db: Session) -> str:
    last = db.query(Appointment).order_by(Appointment.id.desc()).first()
    next_num = (last.id + 3001) if last else 3001
    while db.query(Appointment).filter(Appointment.appointment_code == f"AP-{next_num}").first():
        next_num += 1
    return f"AP-{next_num}"


def _compute_end_time(start_time: str) -> str:
    dt = datetime.strptime(start_time, "%H:%M") + timedelta(hours=1)
    return dt.strftime("%H:%M")


def _times_overlap(s1: str, e1: str, s2: str, e2: str) -> bool:
    return max(s1, s2) < min(e1, e2)


def get_available_slots(
    db: Session,
    date_str: str,
    assigned_agent: Optional[str] = None,
) -> AvailableSlotsResponse:
    q = db.query(Appointment).filter(
        Appointment.appointment_date == date_str,
        Appointment.status == "Scheduled",
    )
    if assigned_agent and assigned_agent != "All":
        q = q.filter(Appointment.assigned_agent == assigned_agent)
    booked = q.all()

    slots: List[SlotOption] = []
    for s_time, e_time, label in STANDARD_SLOTS:
        conflict = next((b for b in booked if _times_overlap(s_time, e_time, b.start_time, b.end_time)), None)
        slots.append(
            SlotOption(
                start_time=s_time,
                end_time=e_time,
                label=label,
                is_available=conflict is None,
                conflict_reason=f"Booked with {conflict.customer_name}" if conflict else None,
            )
        )

    return AvailableSlotsResponse(
        date=date_str,
        timezone="Asia/Kolkata",
        assigned_agent=assigned_agent or "All Consultants",
        slots=slots,
    )


def list_appointments(
    db: Session,
    status_filter: Optional[str] = None,
    date_filter: Optional[str] = None,
    lead_id: Optional[int] = None,
) -> List[Appointment]:
    q = db.query(Appointment)
    if status_filter and status_filter != "All":
        q = q.filter(Appointment.status == status_filter)
    if date_filter:
        q = q.filter(Appointment.appointment_date == date_filter)
    if lead_id:
        q = q.filter(Appointment.lead_id == lead_id)
    return q.order_by(Appointment.appointment_date.asc(), Appointment.start_time.asc()).all()


def create_appointment(db: Session, payload: AppointmentCreate) -> Appointment:
    lead = db.query(Lead).filter(Lead.id == payload.lead_id).first()
    if not lead:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lead not found")

    prop = None
    if payload.property_id:
        prop = db.query(Property).filter(Property.id == payload.property_id).first()
        if not prop:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Property not found")

    assigned_agent = payload.assigned_agent or lead.assigned_agent or "Badal Sahu"

    end_time = payload.end_time or _compute_end_time(payload.start_time)
    if end_time <= payload.start_time:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="End time must be after start time")

    # Double-booking prevention for the same agent & overlapping time window
    existing = (
        db.query(Appointment)
        .filter(
            Appointment.appointment_date == payload.appointment_date,
            Appointment.assigned_agent == assigned_agent,
            Appointment.status == "Scheduled",
        )
        .all()
    )
    for appt in existing:
        if _times_overlap(payload.start_time, end_time, appt.start_time, appt.end_time):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"Slot conflict: {assigned_agent} already has a scheduled appointment "
                    f"({appt.appointment_code} with {appt.customer_name}) from {appt.start_time} to {appt.end_time} on {payload.appointment_date}."
                ),
            )

    appt = Appointment(
        appointment_code=_next_appointment_code(db),
        lead_id=lead.id,
        property_id=prop.id if prop else None,
        customer_name=lead.customer_name,
        property_title=prop.title if prop else None,
        appointment_date=payload.appointment_date,
        start_time=payload.start_time,
        end_time=end_time,
        meeting_location=payload.meeting_location,
        appointment_type=payload.appointment_type,
        assigned_agent=assigned_agent,
        status=payload.status,
        notes=payload.notes,
    )
    db.add(appt)
    db.flush()

    if lead.status in ("New", "Contacted", "Qualified", "Property Matched") and payload.status == "Scheduled":
        lead.status = "Site Visit Scheduled"
    lead.last_interaction_at = now_ist()
    lead.updated_at = now_ist()

    db.add(
        Interaction(
            lead_id=lead.id,
            interaction_type="Appointment",
            direction="Outbound",
            summary=f"{payload.appointment_type} scheduled on {payload.appointment_date} at {payload.start_time} IST",
            outcome="Scheduled",
            notes=f"Location: {payload.meeting_location}" + (f" | Property: {prop.title}" if prop else ""),
        )
    )
    db.add(
        Notification(
            title="New Appointment Scheduled",
            message=f"{lead.customer_name} — {payload.appointment_type} on {payload.appointment_date} at {payload.start_time} IST.",
            notification_type="Appointment",
            is_read=False,
            related_entity_type="appointment",
            related_entity_id=appt.id,
        )
    )
    db.commit()
    db.refresh(appt)
    return appt


def update_appointment(db: Session, appointment_id: int, payload: AppointmentUpdate) -> Appointment:
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")

    updates = payload.model_dump(exclude_unset=True)
    new_date = updates.get("appointment_date", appt.appointment_date)
    new_start = updates.get("start_time", appt.start_time)
    new_end = updates.get("end_time", appt.end_time)
    new_agent = updates.get("assigned_agent", appt.assigned_agent)
    new_status = updates.get("status", appt.status)

    if new_status == "Scheduled":
        others = (
            db.query(Appointment)
            .filter(
                Appointment.id != appt.id,
                Appointment.appointment_date == new_date,
                Appointment.assigned_agent == new_agent,
                Appointment.status == "Scheduled",
            )
            .all()
        )
        for other in others:
            if _times_overlap(new_start, new_end, other.start_time, other.end_time):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Slot conflict with {other.appointment_code} ({other.start_time}-{other.end_time}).",
                )

    prev_status = appt.status
    for k, v in updates.items():
        setattr(appt, k, v)
    appt.updated_at = now_ist()
    if "status" in updates and updates["status"] != prev_status:
        lead = db.query(Lead).filter(Lead.id == appt.lead_id).first()
        if lead:
            lead.last_interaction_at = now_ist()
            lead.updated_at = now_ist()
        db.add(
            Interaction(
                lead_id=appt.lead_id,
                interaction_type="Appointment",
                direction="Outbound",
                summary=f"Appointment {appt.appointment_code} marked {appt.status}",
                outcome=appt.status,
            )
        )
    db.commit()
    db.refresh(appt)
    return appt


def delete_appointment(db: Session, appointment_id: int) -> None:
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")
    db.delete(appt)
    db.commit()
