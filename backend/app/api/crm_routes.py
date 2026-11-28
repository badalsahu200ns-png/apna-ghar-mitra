from pathlib import Path
from typing import List, Optional
import uuid
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session
from app.core.security import get_optional_auth_user, mask_email, mask_phone
from app.database.session import get_db
from app.schemas.schemas import (
    InteractionCreate,
    InteractionOut,
    LeadCreate,
    LeadDetailOut,
    LeadOut,
    LeadUpdate,
    MatchedPropertyItem,
    PropertyCompareRequest,
    PropertyCompareResponse,
    PropertyCreate,
    PropertyMatchRequest,
    PropertyMatchResponse,
    PropertyOut,
    PropertyUpdate,
)
from app.services import lead_service, property_service

router = APIRouter()


def _redact_unauth_lead(lead_out: LeadOut, auth_user) -> LeadOut:
    """Never expose raw contact info of non-demo customer leads on unauthenticated endpoints."""
    if auth_user is None and lead_out.data_source != "Synthetic Demo Data":
        lead_out.phone = mask_phone(lead_out.phone) if lead_out.phone else None
        lead_out.email = mask_email(lead_out.email) if lead_out.email else None
    return lead_out


# --- Leads ---
@router.get("/leads", response_model=List[LeadOut], tags=["Leads"])
def api_list_leads(
    search: Optional[str] = None,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    locality: Optional[str] = None,
    min_budget: Optional[int] = None,
    max_budget: Optional[int] = None,
    priority: Optional[str] = None,
    sort_by: str = "created_desc",
    db: Session = Depends(get_db),
    auth_user=Depends(get_optional_auth_user),
):
    leads = lead_service.list_leads(db, search, status_filter, locality, min_budget, max_budget, priority, sort_by)
    return [_redact_unauth_lead(LeadOut.model_validate(l), auth_user) for l in leads]


@router.post("/leads", response_model=LeadOut, status_code=status.HTTP_201_CREATED, tags=["Leads"])
def api_create_lead(
    payload: LeadCreate,
    db: Session = Depends(get_db),
    _auth_user=Depends(get_optional_auth_user),
):
    return lead_service.create_lead(db, payload)


@router.get("/leads/{lead_id}", response_model=LeadDetailOut, tags=["Leads"])
def api_get_lead(
    lead_id: int,
    db: Session = Depends(get_db),
    auth_user=Depends(get_optional_auth_user),
):
    lead = lead_service.get_lead(db, lead_id)
    out = LeadDetailOut.model_validate(lead)
    _redact_unauth_lead(out, auth_user)
    return out


@router.put("/leads/{lead_id}", response_model=LeadOut, tags=["Leads"])
def api_update_lead(
    lead_id: int,
    payload: LeadUpdate,
    db: Session = Depends(get_db),
    _auth_user=Depends(get_optional_auth_user),
):
    return lead_service.update_lead(db, lead_id, payload)


@router.delete("/leads/{lead_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Leads"])
def api_delete_lead(
    lead_id: int,
    db: Session = Depends(get_db),
    _auth_user=Depends(get_optional_auth_user),
):
    lead_service.delete_lead(db, lead_id)


@router.get("/leads/{lead_id}/history", response_model=List[InteractionOut], tags=["Leads"])
def api_get_lead_history(
    lead_id: int,
    db: Session = Depends(get_db),
    _auth_user=Depends(get_optional_auth_user),
):
    lead = lead_service.get_lead(db, lead_id)
    return lead.interactions


@router.post("/leads/{lead_id}/interactions", response_model=InteractionOut, status_code=status.HTTP_201_CREATED, tags=["Leads"])
def api_add_lead_interaction(
    lead_id: int,
    payload: InteractionCreate,
    db: Session = Depends(get_db),
    _auth_user=Depends(get_optional_auth_user),
):
    return lead_service.add_interaction(db, lead_id, payload)


# --- Properties ---
@router.get("/properties", response_model=List[PropertyOut], tags=["Properties"])
def api_list_properties(
    search: Optional[str] = None,
    location: Optional[str] = None,
    configuration: Optional[str] = None,
    property_type: Optional[str] = None,
    availability: Optional[str] = None,
    transaction_type: Optional[str] = None,
    min_price: Optional[int] = None,
    max_price: Optional[int] = None,
    db: Session = Depends(get_db),
    _auth_user=Depends(get_optional_auth_user),
):
    return property_service.list_properties(
        db, search, location, configuration, property_type, availability, transaction_type, min_price, max_price
    )


@router.post("/properties", response_model=PropertyOut, status_code=status.HTTP_201_CREATED, tags=["Properties"])
def api_create_property(
    payload: PropertyCreate,
    db: Session = Depends(get_db),
    _auth_user=Depends(get_optional_auth_user),
):
    return property_service.create_property(db, payload)


@router.post("/properties/upload-image", tags=["Properties"])
async def api_upload_property_image(
    file: UploadFile = File(...),
    _auth_user=Depends(get_optional_auth_user),
):
    allowed = {"image/jpeg", "image/png", "image/webp", "image/jpg"}
    if file.content_type not in allowed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only JPEG, PNG, and WebP images are supported.",
        )
    content = await file.read()
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File size exceeds the 5MB limit.",
        )
    ext = file.filename.split(".")[-1] if (file.filename and "." in file.filename) else "jpg"
    filename = f"prop_{uuid.uuid4().hex[:12]}.{ext}"
    out_dir = Path("data/uploads/properties")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / filename
    out_path.write_bytes(content)
    return {"url": f"/uploads/properties/{filename}", "filename": filename}


@router.post("/properties/match", response_model=PropertyMatchResponse, tags=["Properties"])
def api_match_properties(
    payload: PropertyMatchRequest,
    db: Session = Depends(get_db),
    _auth_user=Depends(get_optional_auth_user),
):
    return property_service.match_properties(db, payload)


@router.post("/properties/compare", response_model=PropertyCompareResponse, tags=["Properties"])
def api_compare_properties(
    payload: PropertyCompareRequest,
    db: Session = Depends(get_db),
    _auth_user=Depends(get_optional_auth_user),
):
    return property_service.compare_properties(db, payload)


@router.get("/properties/{property_id}", response_model=PropertyOut, tags=["Properties"])
def api_get_property(
    property_id: int,
    db: Session = Depends(get_db),
    _auth_user=Depends(get_optional_auth_user),
):
    return property_service.get_property(db, property_id)


@router.put("/properties/{property_id}", response_model=PropertyOut, tags=["Properties"])
def api_update_property(
    property_id: int,
    payload: PropertyUpdate,
    db: Session = Depends(get_db),
    _auth_user=Depends(get_optional_auth_user),
):
    return property_service.update_property(db, property_id, payload)


@router.delete("/properties/{property_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Properties"])
def api_delete_property(
    property_id: int,
    db: Session = Depends(get_db),
    _auth_user=Depends(get_optional_auth_user),
):
    property_service.delete_property(db, property_id)
