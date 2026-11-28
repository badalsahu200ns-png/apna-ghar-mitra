from datetime import timedelta
from typing import List, Optional
from fastapi import HTTPException, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session
from app.models.entities import Consultant, Conversion, Interaction, Lead, Reminder, now_ist
from app.schemas.schemas import InteractionCreate, LeadCreate, LeadUpdate


def _resolve_consultant(db: Session, assigned_agent: Optional[str], consultant_id: Optional[int]) -> tuple[str, Optional[int]]:
    """Keep assigned_agent and consultant_id consistent against the Consultant table."""
    if consultant_id is not None:
        c = db.query(Consultant).filter(Consultant.id == consultant_id).first()
        if c:
            return c.full_name, c.id
    if assigned_agent:
        c = db.query(Consultant).filter(func.lower(Consultant.full_name) == assigned_agent.strip().lower()).first()
        if c:
            return c.full_name, c.id
        return assigned_agent, None
    c = db.query(Consultant).order_by(Consultant.consultant_code.asc()).first()
    if c:
        return c.full_name, c.id
    return "Aarav Mohanty", None


def _next_lead_code(db: Session) -> str:
    last = db.query(Lead).order_by(Lead.id.desc()).first()
    next_num = (last.id + 1001) if last else 1001
    while db.query(Lead).filter(Lead.lead_code == f"LD-{next_num}").first():
        next_num += 1
    return f"LD-{next_num}"


def list_leads(
    db: Session,
    search: Optional[str] = None,
    status_filter: Optional[str] = None,
    locality: Optional[str] = None,
    min_budget: Optional[int] = None,
    max_budget: Optional[int] = None,
    priority: Optional[str] = None,
    sort_by: str = "created_desc",
) -> List[Lead]:
    q = db.query(Lead)
    if search:
        term = f"%{search.strip()}%"
        q = q.filter(
            or_(
                Lead.customer_name.ilike(term),
                Lead.lead_code.ilike(term),
                Lead.preferred_locality.ilike(term),
                Lead.configuration.ilike(term),
                Lead.notes.ilike(term),
            )
        )
    if status_filter and status_filter != "All":
        q = q.filter(Lead.status == status_filter)
    if locality and locality != "All":
        q = q.filter(Lead.preferred_locality.ilike(f"%{locality}%"))
    if priority and priority != "All":
        q = q.filter(Lead.priority == priority)
    if min_budget is not None:
        q = q.filter(or_(Lead.max_budget.is_(None), Lead.max_budget >= min_budget))
    if max_budget is not None:
        q = q.filter(or_(Lead.max_budget.is_(None), Lead.max_budget <= max_budget))

    if sort_by == "created_asc":
        q = q.order_by(Lead.created_at.asc())
    elif sort_by == "budget_desc":
        q = q.order_by(Lead.max_budget.desc().nullslast())
    elif sort_by == "name_asc":
        q = q.order_by(Lead.customer_name.asc())
    else:
        q = q.order_by(Lead.created_at.desc(), Lead.id.desc())
    return q.all()


def get_lead(db: Session, lead_id: int) -> Lead:
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lead not found")
    return lead


def find_lead_by_name(db: Session, name: str) -> Optional[Lead]:
    clean = name.strip()
    if not clean:
        return None
    exact = db.query(Lead).filter(func.lower(Lead.customer_name) == clean.lower()).first()
    if exact:
        return exact
    return (
        db.query(Lead)
        .filter(Lead.customer_name.ilike(f"%{clean}%"))
        .order_by(Lead.created_at.desc())
        .first()
    )


def find_duplicate_lead(db: Session, payload: LeadCreate) -> Optional[Lead]:
    clean_name = payload.customer_name.strip().lower()
    candidates = db.query(Lead).filter(func.lower(Lead.customer_name) == clean_name).all()
    for candidate in candidates:
        same_phone = bool(payload.phone and candidate.phone and payload.phone.strip() == candidate.phone.strip())
        same_loc = bool(
            payload.preferred_locality
            and candidate.preferred_locality
            and payload.preferred_locality.strip().lower() == candidate.preferred_locality.strip().lower()
        )
        same_cfg = bool(
            payload.configuration
            and candidate.configuration
            and payload.configuration.strip().lower() == candidate.configuration.strip().lower()
        )
        if same_phone or (same_loc and same_cfg) or (not payload.phone and not payload.preferred_locality):
            return candidate
    if payload.phone:
        by_phone = db.query(Lead).filter(Lead.phone == payload.phone.strip()).first()
        if by_phone:
            return by_phone
    return None


def create_lead(db: Session, payload: LeadCreate) -> Lead:
    if not payload.allow_duplicate:
        dup = find_duplicate_lead(db, payload)
        if dup:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"A matching lead already exists ({dup.lead_code}: {dup.customer_name}).",
            )

    data = payload.model_dump(exclude={"allow_duplicate"})
    if data.get("data_source") == "Verified by Authorized Source":
        data["data_source"] = "Broker Supplied"
    if data.get("verification_status") == "Verified":
        data["verification_status"] = "Pending Verification"
    resolved_name, resolved_cid = _resolve_consultant(db, data.get("assigned_agent"), data.get("consultant_id"))
    data["assigned_agent"] = resolved_name
    data["consultant_id"] = resolved_cid
    if "last_interaction_at" not in data or data.get("last_interaction_at") is None:
        data["last_interaction_at"] = now_ist()
    lead = Lead(lead_code=_next_lead_code(db), **data)
    db.add(lead)
    db.flush()

    if lead.status == "Converted":
        db.add(
            Conversion(
                conversion_code=f"CV-{lead.id:03d}",
                lead_id=lead.id,
                consultant_id=lead.consultant_id,
                deal_value=lead.deal_value or lead.max_budget or 5000000,
                booking_date=now_ist().strftime("%Y-%m-%d"),
            )
        )

    db.add(
        Interaction(
            lead_id=lead.id,
            interaction_type="Note",
            direction="Internal",
            summary=f"Lead created via {lead.lead_source}",
            outcome=lead.status,
            notes=lead.notes or f"Requirement: {lead.configuration or 'Any'} in {lead.preferred_locality or 'Bhubaneswar'}",
        )
    )
    db.commit()
    db.refresh(lead)
    return lead


def update_lead(db: Session, lead_id: int, payload: LeadUpdate) -> Lead:
    lead = get_lead(db, lead_id)
    prev_status = lead.status
    updates = payload.model_dump(exclude_unset=True)
    if "assigned_agent" in updates or "consultant_id" in updates:
        resolved_name, resolved_cid = _resolve_consultant(
            db,
            updates.get("assigned_agent", lead.assigned_agent),
            updates.get("consultant_id", lead.consultant_id if "assigned_agent" not in updates else None),
        )
        updates["assigned_agent"] = resolved_name
        updates["consultant_id"] = resolved_cid

    for k, v in updates.items():
        setattr(lead, k, v)
    lead.updated_at = now_ist()

    if lead.status == "Converted" and not lead.conversion:
        _, cid = _resolve_consultant(db, lead.assigned_agent, lead.consultant_id)
        db.add(
            Conversion(
                conversion_code=f"CV-{lead.id:03d}",
                lead_id=lead.id,
                consultant_id=cid,
                deal_value=lead.deal_value or lead.max_budget or 5000000,
                booking_date=now_ist().strftime("%Y-%m-%d"),
            )
        )

    if "status" in updates and updates["status"] != prev_status:
        lead.last_interaction_at = now_ist()
        if lead.status in ("Converted", "Lost"):
            pending_rems = (
                db.query(Reminder)
                .filter(Reminder.lead_id == lead.id, Reminder.status == "Pending")
                .all()
            )
            for rem in pending_rems:
                rem.status = "Completed" if lead.status == "Converted" else "Cancelled"
                rem.updated_at = now_ist()
        db.add(
            Interaction(
                lead_id=lead.id,
                interaction_type="Status Change",
                direction="Internal",
                summary=f"Status updated from {prev_status} to {lead.status}",
                outcome=lead.status,
            )
        )
    db.commit()
    db.refresh(lead)
    return lead


def find_uncontacted_leads(db: Session, days: int = 7) -> List[Lead]:
    """Return active pipeline leads with no recorded interaction within the last N days."""
    cutoff = now_ist() - timedelta(days=days)
    active = (
        db.query(Lead)
        .filter(Lead.status.notin_(["Converted", "Lost"]))
        .all()
    )
    stale: List[Lead] = []
    for lead in active:
        last_touch = lead.last_interaction_at or lead.created_at
        if last_touch and last_touch <= cutoff:
            stale.append(lead)
    stale.sort(key=lambda l: (l.last_interaction_at or l.created_at))
    return stale


def delete_lead(db: Session, lead_id: int) -> None:
    lead = get_lead(db, lead_id)
    db.delete(lead)
    db.commit()


def add_interaction(db: Session, lead_id: int, payload: InteractionCreate) -> Interaction:
    lead = get_lead(db, lead_id)
    interaction = Interaction(lead_id=lead_id, **payload.model_dump())
    lead.last_interaction_at = now_ist()
    lead.updated_at = now_ist()
    db.add(interaction)
    db.commit()
    db.refresh(interaction)
    return interaction
