from typing import Any, Dict
from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.orm import Session
from app.core.security import get_optional_auth_user
from app.database.session import get_db
from app.services import portal_service

router = APIRouter()


@router.get("/integrations", tags=["Portal Integrations"])
def api_list_portals(db: Session = Depends(get_db), _auth_user=Depends(get_optional_auth_user)):
    return portal_service.list_portals(db)


@router.post("/integrations/{portal_key}/configure", tags=["Portal Integrations"])
def api_configure_portal(
    portal_key: str,
    payload: Dict[str, Any],
    db: Session = Depends(get_db),
    _auth_user=Depends(get_optional_auth_user),
):
    return portal_service.configure_portal(db, portal_key, payload)


@router.post("/integrations/{portal_key}/sync", tags=["Portal Integrations"])
def api_sync_portal(
    portal_key: str,
    db: Session = Depends(get_db),
    _auth_user=Depends(get_optional_auth_user),
):
    return portal_service.sync_portal(db, portal_key)


@router.post("/integrations/{portal_key}/disconnect", tags=["Portal Integrations"])
def api_disconnect_portal(
    portal_key: str,
    db: Session = Depends(get_db),
    _auth_user=Depends(get_optional_auth_user),
):
    return portal_service.disconnect_portal(db, portal_key)


@router.get("/integrations/{portal_key}/logs", tags=["Portal Integrations"])
def api_portal_logs(
    portal_key: str,
    db: Session = Depends(get_db),
    _auth_user=Depends(get_optional_auth_user),
):
    return portal_service.get_portal_logs(db, portal_key)


@router.post("/integrations/{portal_key}/import", tags=["Portal Integrations"])
async def api_import_portal_file(
    portal_key: str,
    import_type: str = Form("leads"),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _auth_user=Depends(get_optional_auth_user),
):
    content = await file.read()
    return portal_service.import_portal_file(
        db,
        portal_key,
        file.filename or f"{portal_key}_data.csv",
        content,
        import_type=import_type,
    )
