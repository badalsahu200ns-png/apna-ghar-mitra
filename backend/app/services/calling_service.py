from abc import ABC, abstractmethod
from typing import Dict
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from app.models.entities import Interaction, Lead, now_ist
from app.schemas.schemas import CallSimulateRequest, CallSimulateResponse, InteractionOut, LeadOut

DEMO_CALL_NOTICE = "DEMO SIMULATION — NO REAL CALL PLACED"


class TelephonyAdapter(ABC):
    """Modular telephony adapter interface for future compliant provider integration."""

    @abstractmethod
    def place_call(self, lead: Lead, topic: str | None) -> Dict[str, str]:
        raise NotImplementedError


class DemoSimulatedTelephonyAdapter(TelephonyAdapter):
    def place_call(self, lead: Lead, topic: str | None) -> Dict[str, str]:
        return {
            "mode": "demo_simulation",
            "notice": DEMO_CALL_NOTICE,
            "script": (
                f"Namaste {lead.customer_name} ji, main Aarav bol raha hoon Odisha Homes se. "
                f"Aapke {lead.configuration or 'property'} requirement in {lead.preferred_locality or 'Bhubaneswar'} "
                f"ke baare mein baat karni thi"
                + (f" — especially {topic}." if topic else ". Kya aap site visit ke liye available hain?")
            ),
        }


telephony_adapter = DemoSimulatedTelephonyAdapter()

OUTCOME_STATUS_MAP = {
    "Interested": "Qualified",
    "Site visit requested": "Qualified",
    "Not interested": "Lost",
    "Call back later": "Contacted",
    "No response": "Contacted",
}


def simulate_call(db: Session, payload: CallSimulateRequest) -> CallSimulateResponse:
    lead = db.query(Lead).filter(Lead.id == payload.lead_id).first()
    if not lead:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lead not found")

    adapter_meta = telephony_adapter.place_call(lead, payload.script_topic)

    interaction = Interaction(
        lead_id=lead.id,
        interaction_type="Simulated Call",
        direction="Outbound",
        summary=f"Simulated call — Outcome: {payload.outcome}",
        outcome=payload.outcome,
        duration_seconds=payload.duration_seconds,
        notes=payload.notes or f"Simulated call workflow completed. {DEMO_CALL_NOTICE}",
        metadata_json={
            "demo_simulation": True,
            "notice": DEMO_CALL_NOTICE,
            "script_topic": payload.script_topic or "Site visit & requirement check",
            "adapter_mode": adapter_meta["mode"],
        },
    )
    db.add(interaction)

    # Progress lead status intelligently without regressing further stages
    stage_order = {
        "New": 1,
        "Contacted": 2,
        "Qualified": 3,
        "Property Matched": 4,
        "Site Visit Scheduled": 5,
        "Negotiation": 6,
        "Converted": 7,
        "Lost": 0,
    }
    suggested_status = OUTCOME_STATUS_MAP.get(payload.outcome)
    if suggested_status:
        if payload.outcome == "Not interested":
            lead.status = "Lost"
        elif stage_order.get(suggested_status, 0) > stage_order.get(lead.status, 0):
            lead.status = suggested_status

    if payload.next_follow_up_date:
        lead.next_follow_up_date = payload.next_follow_up_date

    lead.last_interaction_at = now_ist()
    lead.updated_at = now_ist()
    db.commit()
    db.refresh(interaction)
    db.refresh(lead)

    if payload.outcome == "Site visit requested":
        next_action = f"Check available calendar slots and book a site visit for {lead.customer_name}."
    elif payload.outcome == "Interested":
        next_action = f"Share matching properties or schedule a site visit with {lead.customer_name}."
    elif payload.outcome == "Call back later":
        next_action = f"Schedule a follow-up reminder for {lead.customer_name}."
    elif payload.outcome == "No response":
        next_action = f"Set a retry follow-up reminder for tomorrow."
    else:
        next_action = "Interaction recorded in lead history."

    return CallSimulateResponse(
        interaction=InteractionOut.model_validate(interaction),
        lead=LeadOut.model_validate(lead),
        demo_notice=DEMO_CALL_NOTICE,
        suggested_next_action=next_action,
    )


def get_call_interaction(db: Session, interaction_id: int) -> Interaction:
    interaction = (
        db.query(Interaction)
        .filter(Interaction.id == interaction_id, Interaction.interaction_type == "Simulated Call")
        .first()
    )
    if not interaction:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulated call record not found")
    return interaction
