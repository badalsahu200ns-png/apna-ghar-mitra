from typing import List
from fastapi import APIRouter, Depends, File, Response, UploadFile
from sqlalchemy.orm import Session
from app.core.security import get_optional_auth_user, require_roles
from app.database.session import get_db
from app.models.entities import BuilderProject, Consultant
from app.schemas.schemas import (
    BuilderProjectOut,
    ConsultantOut,
    ImportCommitResponse,
    ImportPreviewResponse,
    ProvenanceUpdateRequest,
)
from app.services import data_management_service

router = APIRouter()


@router.get("/data/overview", tags=["Data Management"])
def api_data_overview(db: Session = Depends(get_db), _auth_user=Depends(get_optional_auth_user)):
    return data_management_service.get_data_overview(db)


@router.get("/data/consultants", response_model=List[ConsultantOut], tags=["Data Management"])
def api_list_consultants(db: Session = Depends(get_db), _auth_user=Depends(get_optional_auth_user)):
    return db.query(Consultant).order_by(Consultant.consultant_code.asc()).all()


@router.get("/data/projects", response_model=List[BuilderProjectOut], tags=["Data Management"])
def api_list_builder_projects(db: Session = Depends(get_db), _auth_user=Depends(get_optional_auth_user)):
    return db.query(BuilderProject).order_by(BuilderProject.project_code.asc()).all()


@router.post("/data/leads/preview", response_model=ImportPreviewResponse, tags=["Data Management"])
async def api_preview_leads_import(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _auth_user=Depends(get_optional_auth_user),
):
    content = await file.read()
    return data_management_service.preview_leads_import(db, file.filename or "leads.csv", content)


@router.post("/data/leads/import", response_model=ImportCommitResponse, tags=["Data Management"])
async def api_commit_leads_import(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _auth_user=Depends(get_optional_auth_user),
):
    content = await file.read()
    return data_management_service.commit_leads_import(db, file.filename or "leads.csv", content)


@router.get("/data/leads/export", tags=["Data Management"])
def api_export_leads_csv(db: Session = Depends(get_db), _auth_user=Depends(get_optional_auth_user)):
    csv_text = data_management_service.export_leads_csv(db)
    return Response(
        content=csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="apna_ghar_mitra_leads.csv"'},
    )


@router.post("/data/properties/preview", response_model=ImportPreviewResponse, tags=["Data Management"])
async def api_preview_properties_import(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _auth_user=Depends(get_optional_auth_user),
):
    content = await file.read()
    return data_management_service.preview_properties_import(db, file.filename or "properties.csv", content)


@router.post("/data/properties/import", response_model=ImportCommitResponse, tags=["Data Management"])
async def api_commit_properties_import(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _auth_user=Depends(get_optional_auth_user),
):
    content = await file.read()
    return data_management_service.commit_properties_import(db, file.filename or "properties.csv", content)


@router.get("/data/properties/export", tags=["Data Management"])
def api_export_properties_csv(db: Session = Depends(get_db), _auth_user=Depends(get_optional_auth_user)):
    csv_text = data_management_service.export_properties_csv(db)
    return Response(
        content=csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="apna_ghar_mitra_properties.csv"'},
    )


@router.put("/data/provenance/{entity_type}/{entity_id}", tags=["Data Management"])
def api_update_provenance(
    entity_type: str,
    entity_id: int,
    payload: ProvenanceUpdateRequest,
    db: Session = Depends(get_db),
    _role_user=Depends(require_roles("admin", "manager")),
):
    return data_management_service.update_provenance(db, entity_type, entity_id, payload)
