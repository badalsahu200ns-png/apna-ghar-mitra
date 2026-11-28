from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session
from app.core.security import get_optional_auth_user
from app.database.session import get_db
from app.schemas.schemas import (
    AppointmentCreate,
    AppointmentOut,
    AppointmentUpdate,
    AvailableSlotsResponse,
    CallSimulateRequest,
    CallSimulateResponse,
    InteractionOut,
    ReminderCreate,
    ReminderOut,
    ReminderUpdate,
)
from app.services import appointment_service, calling_service, reminder_service

router = APIRouter()


# --- Appointments ---
@router.get("/appointments/available-slots", response_model=AvailableSlotsResponse, tags=["Appointments"])
def api_available_slots(
    date: str = Query(..., pattern=r"^\d{4}-\d{2}-\d{2}$"),
    assigned_agent: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    _auth_user=Depends(get_optional_auth_user),
):
    return appointment_service.get_available_slots(db, date, assigned_agent)


@router.get("/appointments", response_model=List[AppointmentOut], tags=["Appointments"])
def api_list_appointments(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    date: Optional[str] = None,
    lead_id: Optional[int] = None,
    db: Session = Depends(get_db),
    _auth_user=Depends(get_optional_auth_user),
):
    return appointment_service.list_appointments(db, status_filter, date, lead_id)


@router.post("/appointments", response_model=AppointmentOut, status_code=status.HTTP_201_CREATED, tags=["Appointments"])
def api_create_appointment(payload: AppointmentCreate, db: Session = Depends(get_db), _auth_user=Depends(get_optional_auth_user)):
    return appointment_service.create_appointment(db, payload)


@router.put("/appointments/{appointment_id}", response_model=AppointmentOut, tags=["Appointments"])
def api_update_appointment(appointment_id: int, payload: AppointmentUpdate, db: Session = Depends(get_db), _auth_user=Depends(get_optional_auth_user)):
    return appointment_service.update_appointment(db, appointment_id, payload)


@router.delete("/appointments/{appointment_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Appointments"])
def api_delete_appointment(appointment_id: int, db: Session = Depends(get_db), _auth_user=Depends(get_optional_auth_user)):
    appointment_service.delete_appointment(db, appointment_id)


# --- Reminders / Follow-ups ---
@router.get("/reminders", response_model=List[ReminderOut], tags=["Follow-ups"])
def api_list_reminders(
    bucket: Optional[str] = None,
    priority: Optional[str] = None,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    lead_id: Optional[int] = None,
    db: Session = Depends(get_db),
    _auth_user=Depends(get_optional_auth_user),
):
    return reminder_service.list_reminders(db, bucket, priority, status_filter, lead_id)


@router.post("/reminders", response_model=ReminderOut, status_code=status.HTTP_201_CREATED, tags=["Follow-ups"])
def api_create_reminder(payload: ReminderCreate, db: Session = Depends(get_db), _auth_user=Depends(get_optional_auth_user)):
    return reminder_service.create_reminder(db, payload)


@router.put("/reminders/{reminder_id}", response_model=ReminderOut, tags=["Follow-ups"])
def api_update_reminder(reminder_id: int, payload: ReminderUpdate, db: Session = Depends(get_db), _auth_user=Depends(get_optional_auth_user)):
    return reminder_service.update_reminder(db, reminder_id, payload)


@router.delete("/reminders/{reminder_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Follow-ups"])
def api_delete_reminder(reminder_id: int, db: Session = Depends(get_db), _auth_user=Depends(get_optional_auth_user)):
    reminder_service.delete_reminder(db, reminder_id)


# --- Simulated Calling ---
@router.post("/calls/simulate", response_model=CallSimulateResponse, tags=["Calling"])
def api_simulate_call(payload: CallSimulateRequest, db: Session = Depends(get_db), _auth_user=Depends(get_optional_auth_user)):
    return calling_service.simulate_call(db, payload)


@router.get("/calls/{interaction_id}", response_model=InteractionOut, tags=["Calling"])
def api_get_call(interaction_id: int, db: Session = Depends(get_db), _auth_user=Depends(get_optional_auth_user)):
    return calling_service.get_call_interaction(db, interaction_id)
