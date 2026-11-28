import csv
import io
from typing import Any, Dict, List, Optional, Tuple
from fastapi import HTTPException, UploadFile, status
from openpyxl import load_workbook
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.core.security import mask_phone
from app.database.seed_full_dataset import svg_thumb
from app.models.entities import (
    Appointment,
    BuilderProject,
    Consultant,
    Conversion,
    Interaction,
    Lead,
    LearningModule,
    Property,
    Reminder,
    VALID_DATA_SOURCES,
    VALID_VERIFICATION_STATUSES,
    now_ist,
)
from app.schemas.schemas import (
    ImportCommitResponse,
    ImportPreviewResponse,
    ImportPreviewRow,
    ImportRowError,
    ProvenanceUpdateRequest,
)
from app.services import lead_service, property_service
from app.utils.formatters import today_ist


def _sanitize_import_provenance(raw_source: Optional[str]) -> Tuple[str, str]:
    """
    Never automatically assign Verified status on import.
    Even if a CSV tries to claim 'Verified by Authorized Source', clamp to Pending Verification.
    """
    src = (raw_source or "Broker Supplied").strip()
    if src not in VALID_DATA_SOURCES or src == "Verified by Authorized Source":
        src = "Broker Supplied"
    ver = "Synthetic Demo" if src == "Synthetic Demo Data" else "Pending Verification"
    return src, ver


MAX_UPLOAD_BYTES = 5 * 1024 * 1024
MAX_IMPORT_ROWS = 5000


def _csv_safe(val: Any) -> Any:
    """Prevent CSV formula injection when exports are opened in spreadsheet software."""
    if isinstance(val, str) and val and val[0] in ("=", "+", "-", "@", "\t", "\r"):
        return f"'{val}"
    return val


def parse_tabular_upload(filename: str, content: bytes) -> List[Dict[str, Any]]:
    if not content or not content.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty or contains no data rows.",
        )
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Uploaded file exceeds the 5 MB security limit.",
        )

    lower = (filename or "").lower()
    if lower.endswith(".csv"):
        text = content.decode("utf-8-sig", errors="replace")
        reader = csv.DictReader(io.StringIO(text))
        rows = [{(k or "").strip(): (v.strip() if isinstance(v, str) else v) for k, v in row.items()} for row in reader]
        if not rows:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded CSV file contains headers only and no data rows.",
            )
        if len(rows) > MAX_IMPORT_ROWS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"CSV exceeds maximum allowed {MAX_IMPORT_ROWS} rows per upload.",
            )
        return rows

    if lower.endswith(".xlsx"):
        if not content.startswith(b"PK"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid .xlsx file signature.",
            )
        wb = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
        try:
            ws = wb.active
            rows_iter = ws.iter_rows(values_only=True)
            try:
                headers = [str(h or "").strip() for h in next(rows_iter)]
            except StopIteration:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Uploaded Excel file is empty.",
                )
            records: List[Dict[str, Any]] = []
            for raw_row in rows_iter:
                if not any(cell is not None and str(cell).strip() != "" for cell in raw_row):
                    continue
                item: Dict[str, Any] = {}
                for idx, h in enumerate(headers):
                    if not h:
                        continue
                    val = raw_row[idx] if idx < len(raw_row) else None
                    item[h] = str(val).strip() if val is not None else ""
                records.append(item)
                if len(records) > MAX_IMPORT_ROWS:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Excel file exceeds maximum allowed {MAX_IMPORT_ROWS} rows per upload.",
                    )
            if not records:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Uploaded Excel file contains no data rows.",
                )
            return records
        finally:
            wb.close()

    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Unsupported file format. Please upload a .csv or .xlsx file.",
    )


def _to_int_strict(val: Any) -> tuple[Optional[int], bool]:
    """Returns (parsed_int_or_None, is_valid_format)."""
    if val is None or str(val).strip() == "":
        return None, True
    try:
        return int(float(str(val).replace(",", "").strip())), True
    except ValueError:
        return None, False


def _to_int(val: Any) -> Optional[int]:
    parsed, ok = _to_int_strict(val)
    return parsed if ok else None


def _mask_email(email: Optional[str]) -> Optional[str]:
    if not email or "@" not in email:
        return None
    local, domain = email.split("@", 1)
    prefix = local[0] if local else "*"
    return f"{prefix}***@{domain}"


def preview_leads_import(db: Session, filename: str, content: bytes) -> ImportPreviewResponse:
    rows = parse_tabular_upload(filename, content)
    preview_rows: List[ImportPreviewRow] = []
    errors: List[ImportRowError] = []
    seen_keys: set[str] = set()
    seen_phones: set[str] = set()
    seen_codes: set[str] = set()
    valid_cnt = dup_cnt = err_cnt = 0

    for idx, row in enumerate(rows, start=2):
        lead_code = (row.get("lead_code") or "").strip()
        name = (row.get("customer_name") or "").strip()
        loc = (row.get("preferred_locality") or "").strip()
        phone = (row.get("phone") or "").strip()
        cfg = (row.get("configuration") or "").strip()
        max_b, max_ok = _to_int_strict(row.get("max_budget"))
        min_b, min_ok = _to_int_strict(row.get("min_budget"))

        missing = []
        if len(name) < 2:
            missing.append("customer_name")
        if not loc:
            missing.append("preferred_locality")
        if not max_ok or max_b is None or max_b <= 0:
            missing.append("max_budget (> 0)")
        if not min_ok or (min_b is not None and min_b < 0):
            missing.append("min_budget (>= 0)")
        if min_b is not None and max_b is not None and min_b > max_b:
            missing.append("min_budget <= max_budget")

        if missing:
            err_msg = f"Invalid or missing required field(s): {', '.join(missing)}"
            err_cnt += 1
            errors.append(ImportRowError(row_number=idx, identifier=name or lead_code or f"Row {idx}", error=err_msg))
            preview_rows.append(ImportPreviewRow(row_number=idx, status="invalid", reason=err_msg, data=row))
            continue

        dedup_key = f"{name.lower()}|{loc.lower()}|{cfg.lower()}"
        existing = None
        if lead_code:
            existing = db.query(Lead).filter(func.lower(Lead.lead_code) == lead_code.lower()).first()
        if not existing:
            existing = db.query(Lead).filter(
                func.lower(Lead.customer_name) == name.lower(),
                func.lower(Lead.preferred_locality) == loc.lower(),
            ).first()
        if not existing and phone:
            existing = db.query(Lead).filter(Lead.phone == phone).first()

        is_batch_dup = (
            dedup_key in seen_keys
            or (bool(phone) and phone in seen_phones)
            or (bool(lead_code) and lead_code.lower() in seen_codes)
        )
        if existing or is_batch_dup:
            dup_cnt += 1
            reason = f"Duplicate of existing lead ({existing.lead_code})" if existing else "Duplicate customer identifier in uploaded file"
            preview_rows.append(ImportPreviewRow(row_number=idx, status="duplicate", reason=reason, data=row))
            continue

        seen_keys.add(dedup_key)
        if phone:
            seen_phones.add(phone)
        if lead_code:
            seen_codes.add(lead_code.lower())
        valid_cnt += 1
        src, ver = _sanitize_import_provenance(row.get("data_source"))
        clean_data = {**row, "max_budget": max_b, "min_budget": min_b, "data_source": src, "verification_status": ver}
        preview_rows.append(ImportPreviewRow(row_number=idx, status="valid", data=clean_data))

    return ImportPreviewResponse(
        entity_type="leads",
        filename=filename,
        total_rows=len(rows),
        valid_count=valid_cnt,
        duplicate_count=dup_cnt,
        error_count=err_cnt,
        preview_rows=preview_rows,
        errors=errors,
    )


def commit_leads_import(db: Session, filename: str, content: bytes, default_source_name: str = "CSV/Excel Import") -> ImportCommitResponse:
    preview = preview_leads_import(db, filename, content)
    today_str = today_ist().strftime("%Y-%m-%d")
    created_codes: List[str] = []

    for item in preview.preview_rows:
        if item.status != "valid":
            continue
        r = item.data
        src, ver = _sanitize_import_provenance(r.get("data_source"))
        agent_name, consultant_id = lead_service._resolve_consultant(db, r.get("assigned_agent") or "Aarav Mohanty", None)
        lead = Lead(
            lead_code=lead_service._next_lead_code(db),
            customer_name=r["customer_name"],
            phone=r.get("phone") or None,
            email=r.get("email") or None,
            preferred_language=r.get("preferred_language") or "Hinglish",
            preferred_locality=r["preferred_locality"],
            property_type=r.get("property_type") or "Apartment",
            configuration=r.get("configuration") or "2BHK",
            min_budget=r.get("min_budget"),
            max_budget=r["max_budget"],
            transaction_type=r.get("transaction_type") or "Buy",
            purpose=r.get("purpose") or "Self-Use",
            scenario=r.get("scenario") or "First-time homebuyer",
            buying_timeline=r.get("buying_timeline") or "3-6 months",
            lead_source=r.get("lead_source") or "CSV Import",
            status=r.get("status") or "New",
            priority=r.get("priority") or "Medium",
            assigned_agent=agent_name,
            consultant_id=consultant_id,
            consent_status=r.get("consent_status") or "Pending Consent",
            notes=r.get("notes") or None,
            data_source=src,
            verification_status=ver,
            source_name=r.get("source_name") or default_source_name,
            source_date=r.get("source_date") or today_str,
        )
        db.add(lead)
        db.flush()
        db.add(
            Interaction(
                lead_id=lead.id,
                interaction_type="Note",
                direction="Internal",
                summary=f"Imported via {filename} ({src} — {ver})",
                outcome=lead.status,
            )
        )
        created_codes.append(lead.lead_code)

    db.commit()
    return ImportCommitResponse(
        entity_type="leads",
        imported_count=len(created_codes),
        skipped_duplicates=preview.duplicate_count,
        error_count=preview.error_count,
        errors=preview.errors,
        created_codes=created_codes,
    )


def preview_properties_import(db: Session, filename: str, content: bytes) -> ImportPreviewResponse:
    rows = parse_tabular_upload(filename, content)
    preview_rows: List[ImportPreviewRow] = []
    errors: List[ImportRowError] = []
    seen_keys: set[str] = set()
    seen_codes: set[str] = set()
    valid_cnt = dup_cnt = err_cnt = 0

    for idx, row in enumerate(rows, start=2):
        prop_code = (row.get("property_code") or "").strip()
        title = (row.get("title") or "").strip()
        loc = (row.get("location") or "").strip()
        cfg = (row.get("configuration") or "").strip()
        ptype = (row.get("property_type") or "").strip()
        price, price_ok = _to_int_strict(row.get("price"))
        area, area_ok = _to_int_strict(row.get("area_sqft"))

        missing = []
        if len(title) < 3:
            missing.append("title")
        if not loc:
            missing.append("location")
        if not cfg:
            missing.append("configuration")
        if not ptype:
            missing.append("property_type")
        if not price_ok or price is None or price <= 0:
            missing.append("price (> 0)")
        if not area_ok or area is None or area <= 0:
            missing.append("area_sqft (> 0)")

        if missing:
            err_msg = f"Invalid or missing required field(s): {', '.join(missing)}"
            err_cnt += 1
            errors.append(ImportRowError(row_number=idx, identifier=title or prop_code or f"Row {idx}", error=err_msg))
            preview_rows.append(ImportPreviewRow(row_number=idx, status="invalid", reason=err_msg, data=row))
            continue

        dedup_key = f"{title.lower()}|{loc.lower()}"
        existing = None
        if prop_code:
            existing = db.query(Property).filter(func.lower(Property.property_code) == prop_code.lower()).first()
        if not existing:
            existing = db.query(Property).filter(
                func.lower(Property.title) == title.lower(),
                func.lower(Property.location) == loc.lower(),
            ).first()

        is_batch_dup = dedup_key in seen_keys or (bool(prop_code) and prop_code.lower() in seen_codes)
        if existing or is_batch_dup:
            dup_cnt += 1
            reason = f"Duplicate of existing property ({existing.property_code})" if existing else "Duplicate property ID or title in uploaded file"
            preview_rows.append(ImportPreviewRow(row_number=idx, status="duplicate", reason=reason, data=row))
            continue

        seen_keys.add(dedup_key)
        if prop_code:
            seen_codes.add(prop_code.lower())
        valid_cnt += 1
        src, ver = _sanitize_import_provenance(row.get("data_source"))
        clean_data = {**row, "price": price, "area_sqft": area, "data_source": src, "verification_status": ver}
        preview_rows.append(ImportPreviewRow(row_number=idx, status="valid", data=clean_data))

    return ImportPreviewResponse(
        entity_type="properties",
        filename=filename,
        total_rows=len(rows),
        valid_count=valid_cnt,
        duplicate_count=dup_cnt,
        error_count=err_cnt,
        preview_rows=preview_rows,
        errors=errors,
    )


def commit_properties_import(db: Session, filename: str, content: bytes, default_source_name: str = "CSV/Excel Import") -> ImportCommitResponse:
    preview = preview_properties_import(db, filename, content)
    today_str = today_ist().strftime("%Y-%m-%d")
    created_codes: List[str] = []

    for item in preview.preview_rows:
        if item.status != "valid":
            continue
        r = item.data
        src, ver = _sanitize_import_provenance(r.get("data_source"))
        area = r["area_sqft"]
        carpet = _to_int(r.get("carpet_area_sqft")) or round(area * 0.74)
        built = _to_int(r.get("built_up_area_sqft")) or round(area * 0.88)
        amenities = [a.strip() for a in str(r.get("amenities") or "Lift,Security").split(",") if a.strip()]

        prop = Property(
            property_code=property_service._next_property_code(db),
            title=r["title"],
            project_name=r.get("project_name") or None,
            property_type=r["property_type"],
            transaction_type=r.get("transaction_type") or "Buy",
            configuration=r["configuration"],
            location=r["location"],
            full_address=r.get("full_address") or f"{r['location']}, Bhubaneswar",
            price=r["price"],
            price_note=r.get("price_note") or "Illustrative Asking Price",
            area_sqft=area,
            carpet_area_sqft=carpet,
            built_up_area_sqft=built,
            bedrooms=_to_int(r.get("bedrooms")) or 2,
            bathrooms=_to_int(r.get("bathrooms")) or 2,
            furnishing=r.get("furnishing") or "Semi-Furnished",
            facing=r.get("facing") or "East",
            parking=r.get("parking") or "1 Covered Car Parking",
            amenities=amenities,
            description=r.get("description") or f"Imported listing in {r['location']}.",
            builder_or_owner=r.get("builder_or_owner") or "Broker Listing",
            contact_details=r.get("contact_details") or "Broker Desk",
            availability_status=r.get("availability_status") or "Available",
            listing_date=r.get("listing_date") or today_str,
            images=[svg_thumb(r["title"], r["location"])],
            is_demo=(src == "Synthetic Demo Data"),
            data_source=src,
            verification_status=ver,
            source_name=r.get("source_name") or default_source_name,
            source_date=r.get("source_date") or today_str,
        )
        db.add(prop)
        db.flush()
        created_codes.append(prop.property_code)

    db.commit()
    return ImportCommitResponse(
        entity_type="properties",
        imported_count=len(created_codes),
        skipped_duplicates=preview.duplicate_count,
        error_count=preview.error_count,
        errors=preview.errors,
        created_codes=created_codes,
    )


def export_leads_csv(db: Session) -> str:
    leads = db.query(Lead).order_by(Lead.id.asc()).all()
    buf = io.StringIO()
    fields = [
        "lead_code", "customer_name", "phone", "email", "preferred_language",
        "preferred_locality", "property_type", "configuration", "min_budget",
        "max_budget", "transaction_type", "purpose", "scenario", "buying_timeline",
        "lead_source", "status", "priority", "assigned_agent", "consent_status",
        "next_follow_up_date", "deal_value", "data_source", "verification_status",
        "source_name", "source_date", "verification_date", "updated_at",
    ]
    writer = csv.DictWriter(buf, fieldnames=fields)
    writer.writeheader()
    for l in leads:
        row = {f: _csv_safe(getattr(l, f)) for f in fields}
        # Mask raw customer contact info in public/demo CSV exports
        row["phone"] = mask_phone(l.phone)
        row["email"] = _mask_email(l.email)
        writer.writerow(row)
    return buf.getvalue()


def export_properties_csv(db: Session) -> str:
    props = db.query(Property).order_by(Property.id.asc()).all()
    buf = io.StringIO()
    fields = [
        "property_code", "title", "project_name", "property_type", "transaction_type",
        "configuration", "location", "full_address", "price", "price_note",
        "area_sqft", "carpet_area_sqft", "built_up_area_sqft", "bedrooms", "bathrooms",
        "furnishing", "facing", "parking", "availability_status", "builder_or_owner",
        "listing_date", "data_source", "verification_status", "source_name",
        "source_date", "verification_date", "updated_at",
    ]
    writer = csv.DictWriter(buf, fieldnames=fields)
    writer.writeheader()
    for p in props:
        writer.writerow({f: _csv_safe(getattr(p, f)) for f in fields})
    return buf.getvalue()


def get_data_overview(db: Session) -> Dict[str, Any]:
    leads = db.query(Lead).all()
    props = db.query(Property).all()

    def _breakdown(items: list, attr: str) -> Dict[str, int]:
        counts: Dict[str, int] = {}
        for it in items:
            val = getattr(it, attr) or "Unknown"
            counts[val] = counts.get(val, 0) + 1
        return counts

    return {
        "counts": {
            "leads": len(leads),
            "properties": len(props),
            "appointments": db.query(Appointment).count(),
            "reminders": db.query(Reminder).count(),
            "interactions": db.query(Interaction).count(),
            "consultants": db.query(Consultant).count(),
            "builder_projects": db.query(BuilderProject).count(),
            "conversions": db.query(Conversion).count(),
            "learning_modules": db.query(LearningModule).count(),
        },
        "lead_provenance": _breakdown(leads, "data_source"),
        "lead_verification": _breakdown(leads, "verification_status"),
        "property_provenance": _breakdown(props, "data_source"),
        "property_verification": _breakdown(props, "verification_status"),
    }


def update_provenance(db: Session, entity_type: str, entity_id: int, payload: ProvenanceUpdateRequest) -> Dict[str, Any]:
    if payload.data_source not in VALID_DATA_SOURCES:
        raise HTTPException(status_code=400, detail=f"Invalid data_source. Allowed: {VALID_DATA_SOURCES}")
    if payload.verification_status not in VALID_VERIFICATION_STATUSES:
        raise HTTPException(status_code=400, detail=f"Invalid verification_status. Allowed: {VALID_VERIFICATION_STATUSES}")

    model_map = {"lead": Lead, "property": Property, "project": BuilderProject}
    model = model_map.get(entity_type)
    if not model:
        raise HTTPException(status_code=400, detail="entity_type must be lead, property, or project")

    obj = db.query(model).filter(model.id == entity_id).first()
    if not obj:
        raise HTTPException(status_code=404, detail=f"{entity_type} not found")

    obj.data_source = payload.data_source
    obj.verification_status = payload.verification_status
    if payload.source_name is not None:
        obj.source_name = payload.source_name
    if payload.source_date is not None:
        obj.source_date = payload.source_date
    if payload.verification_date is not None:
        obj.verification_date = payload.verification_date
    elif payload.verification_status == "Verified":
        obj.verification_date = today_ist().strftime("%Y-%m-%d")
    obj.updated_at = now_ist()

    db.commit()
    db.refresh(obj)
    return {
        "entity_type": entity_type,
        "id": obj.id,
        "data_source": obj.data_source,
        "verification_status": obj.verification_status,
        "source_name": obj.source_name,
        "source_date": obj.source_date,
        "verification_date": obj.verification_date,
        "updated_at": obj.updated_at,
    }
