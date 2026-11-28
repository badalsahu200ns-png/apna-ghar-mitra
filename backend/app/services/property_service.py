from typing import List, Optional
from fastapi import HTTPException, status
from sqlalchemy import or_
from sqlalchemy.orm import Session
from app.database.seed import _svg_property_thumb
from app.models.entities import Interaction, Lead, Property, now_ist
from app.schemas.schemas import (
    ComparedPropertyItem,
    MatchedPropertyItem,
    PropertyCompareRequest,
    PropertyCompareResponse,
    PropertyCreate,
    PropertyMatchRequest,
    PropertyMatchResponse,
    PropertyOut,
    PropertyUpdate,
)
from app.utils.formatters import format_inr, today_ist

NEARBY_LOCALITIES = {
    "patia": ["chandrasekharpur", "raghunathpur", "hanspal"],
    "chandrasekharpur": ["patia", "nayapalli", "saheed nagar"],
    "raghunathpur": ["patia", "hanspal", "chandrasekharpur"],
    "khandagiri": ["tamando", "sundarpada", "nayapalli"],
    "nayapalli": ["saheed nagar", "chandrasekharpur", "khandagiri"],
    "saheed nagar": ["nayapalli", "chandrasekharpur", "hanspal"],
    "tamando": ["khandagiri", "sundarpada"],
    "hanspal": ["patia", "raghunathpur", "saheed nagar"],
    "sundarpada": ["khandagiri", "tamando"],
}


def _next_property_code(db: Session) -> str:
    last = db.query(Property).order_by(Property.id.desc()).first()
    next_num = (last.id + 2001) if last else 2001
    while db.query(Property).filter(Property.property_code == f"PR-{next_num}").first():
        next_num += 1
    return f"PR-{next_num}"


def list_properties(
    db: Session,
    search: Optional[str] = None,
    location: Optional[str] = None,
    configuration: Optional[str] = None,
    property_type: Optional[str] = None,
    availability: Optional[str] = None,
    transaction_type: Optional[str] = None,
    min_price: Optional[int] = None,
    max_price: Optional[int] = None,
) -> List[Property]:
    q = db.query(Property)
    if search:
        term = f"%{search.strip()}%"
        q = q.filter(
            or_(
                Property.title.ilike(term),
                Property.property_code.ilike(term),
                Property.location.ilike(term),
                Property.description.ilike(term),
                Property.builder_or_owner.ilike(term),
            )
        )
    if location and location != "All":
        q = q.filter(Property.location.ilike(f"%{location}%"))
    if configuration and configuration != "All":
        q = q.filter(Property.configuration.ilike(configuration))
    if property_type and property_type != "All":
        q = q.filter(Property.property_type == property_type)
    if availability and availability != "All":
        q = q.filter(Property.availability_status == availability)
    if transaction_type and transaction_type != "All":
        q = q.filter(Property.transaction_type == transaction_type)
    if min_price is not None:
        q = q.filter(Property.price >= min_price)
    if max_price is not None:
        q = q.filter(Property.price <= max_price)
    return q.order_by(Property.created_at.desc(), Property.id.desc()).all()


def get_property(db: Session, property_id: int) -> Property:
    prop = db.query(Property).filter(Property.id == property_id).first()
    if not prop:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Property not found")
    return prop


def create_property(db: Session, payload: PropertyCreate) -> Property:
    data = payload.model_dump()
    if data.get("data_source") == "Verified by Authorized Source":
        data["data_source"] = "Broker Supplied"
    if data.get("verification_status") == "Verified":
        data["verification_status"] = "Pending Verification"
    if not data.get("carpet_area_sqft"):
        data["carpet_area_sqft"] = round(data["area_sqft"] * 0.74)
    if not data.get("built_up_area_sqft"):
        data["built_up_area_sqft"] = round(data["area_sqft"] * 0.88)
    if not data.get("listing_date"):
        data["listing_date"] = today_ist().strftime("%Y-%m-%d")
    if not data.get("images"):
        from app.utils.property_images import get_curated_images_for_property
        data["images"] = get_curated_images_for_property(
            data.get("configuration", "2BHK"),
            data.get("property_type", "Apartment"),
            data.get("title", ""),
            property_id=0,
        )
    prop = Property(property_code=_next_property_code(db), is_demo=(data.get("data_source") == "Synthetic Demo Data"), **data)
    db.add(prop)
    db.commit()
    db.refresh(prop)
    return prop


def update_property(db: Session, property_id: int, payload: PropertyUpdate) -> Property:
    prop = get_property(db, property_id)
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(prop, k, v)
    prop.updated_at = now_ist()
    db.commit()
    db.refresh(prop)
    return prop


def delete_property(db: Session, property_id: int) -> None:
    prop = get_property(db, property_id)
    db.delete(prop)
    db.commit()


def match_properties(db: Session, req: PropertyMatchRequest) -> PropertyMatchResponse:
    """
    Deterministic matching algorithm.
    Strictly filters out unavailable properties (only availability_status == 'Available' are returned).
    """
    customer_name: Optional[str] = None
    loc = req.preferred_locality
    cfg = req.configuration
    ptype = req.property_type
    min_b = req.min_budget
    max_b = req.max_budget
    tx = req.transaction_type

    if req.lead_id:
        lead = db.query(Lead).filter(Lead.id == req.lead_id).first()
        if not lead:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lead not found for matching")
        customer_name = lead.customer_name
        loc = loc or lead.preferred_locality
        cfg = cfg or lead.configuration
        ptype = ptype or lead.property_type
        min_b = min_b if min_b is not None else lead.min_budget
        max_b = max_b if max_b is not None else lead.max_budget
        tx = lead.transaction_type or tx

    available_props = (
        db.query(Property)
        .filter(Property.availability_status == "Available", Property.transaction_type == tx)
        .all()
    )

    loc_lower = (loc or "").strip().lower()
    cfg_lower = (cfg or "").strip().lower()
    ptype_lower = (ptype or "").strip().lower()
    nearby_list = NEARBY_LOCALITIES.get(loc_lower, [])

    exact_matches: List[MatchedPropertyItem] = []
    nearby_alternatives: List[MatchedPropertyItem] = []

    for prop in available_props:
        score = 0
        reasons: List[str] = []
        mismatches: List[str] = []

        prop_loc = prop.location.strip().lower()
        prop_cfg = prop.configuration.strip().lower()
        prop_type = prop.property_type.strip().lower()

        # 1. Locality
        loc_exact = bool(loc_lower and prop_loc == loc_lower)
        loc_nearby = bool(loc_lower and prop_loc in nearby_list)
        if not loc_lower:
            score += 25
            reasons.append(f"Located in {prop.location}")
        elif loc_exact:
            score += 35
            reasons.append(f"Exact locality match: {prop.location}")
        elif loc_nearby:
            score += 18
            mismatches.append(f"Nearby locality ({prop.location} instead of {loc})")
        else:
            mismatches.append(f"Different locality ({prop.location})")

        # 2. Budget
        budget_ok = True
        if max_b is not None:
            if prop.price <= max_b:
                if min_b is not None and prop.price < min_b:
                    score += 22
                    reasons.append(f"Below minimum target at {format_inr(prop.price)} (well within max {format_inr(max_b)})")
                else:
                    score += 30
                    reasons.append(f"Within budget at {format_inr(prop.price)} (≤ {format_inr(max_b)})")
            elif prop.price <= int(max_b * 1.15):
                budget_ok = False
                score += 12
                diff = prop.price - max_b
                mismatches.append(f"Slightly above budget by {format_inr(diff)} ({format_inr(prop.price)})")
            else:
                budget_ok = False
                mismatches.append(f"Exceeds budget ({format_inr(prop.price)} vs max {format_inr(max_b)})")
        else:
            score += 20
            reasons.append(f"Listed at {format_inr(prop.price)}")

        # 3. Configuration
        cfg_ok = True
        if not cfg_lower:
            score += 20
            reasons.append(f"Configuration: {prop.configuration}")
        elif prop_cfg == cfg_lower:
            score += 25
            reasons.append(f"Exact configuration match: {prop.configuration}")
        else:
            cfg_ok = False
            mismatches.append(f"Different configuration ({prop.configuration} instead of {cfg})")

        # 4. Property type
        if not ptype_lower or prop_type == ptype_lower or (ptype_lower == "apartment" and prop_type == "apartment"):
            score += 10
            reasons.append(f"Property type: {prop.property_type}")
        else:
            mismatches.append(f"Type is {prop.property_type}")

        reasons.append(f"Verified Available ({prop.area_sqft} sq ft, {prop.furnishing})")

        item = MatchedPropertyItem(
            property=PropertyOut.model_validate(prop),
            match_score=min(100, score),
            is_exact_match=bool((not loc_lower or loc_exact) and budget_ok and cfg_ok),
            match_reasons=reasons,
            mismatch_notes=mismatches,
        )

        if item.is_exact_match:
            exact_matches.append(item)
        elif score >= 45 and (loc_exact or loc_nearby or cfg_ok):
            nearby_alternatives.append(item)

    exact_matches.sort(key=lambda x: (-x.match_score, x.property.price))
    nearby_alternatives.sort(key=lambda x: (-x.match_score, x.property.price))
    nearby_alternatives = nearby_alternatives[:5]

    criteria_parts = [tx]
    if cfg:
        criteria_parts.append(cfg)
    if loc:
        criteria_parts.append(f"in {loc}")
    if max_b:
        criteria_parts.append(f"within {format_inr(max_b)}")
    criteria_summary = " ".join(criteria_parts)

    if exact_matches:
        explanation = (
            f"Found {len(exact_matches)} exact available match(es) for {criteria_summary}. "
            f"All non-available/sold units were excluded."
        )
    elif nearby_alternatives:
        explanation = (
            f"No exact available match found for {criteria_summary}, "
            f"but {len(nearby_alternatives)} nearby or close-budget alternative(s) are available."
        )
    else:
        explanation = f"No available inventory currently matches {criteria_summary}."

    if req.lead_id and (exact_matches or nearby_alternatives):
        lead_obj = db.query(Lead).filter(Lead.id == req.lead_id).first()
        if lead_obj:
            if lead_obj.status in ("New", "Contacted", "Qualified"):
                lead_obj.status = "Property Matched"
            lead_obj.last_interaction_at = now_ist()
            lead_obj.updated_at = now_ist()
            recent_match = (
                db.query(Interaction)
                .filter(Interaction.lead_id == lead_obj.id, Interaction.interaction_type == "Property Match")
                .order_by(Interaction.id.desc())
                .first()
            )
            if not recent_match or (now_ist() - recent_match.created_at).total_seconds() > 60:
                db.add(
                    Interaction(
                        lead_id=lead_obj.id,
                        interaction_type="Property Match",
                        direction="Internal",
                        summary=f"Matched {len(exact_matches)} exact and {len(nearby_alternatives)} alternative properties ({criteria_summary})",
                        outcome="Shared Options",
                    )
                )
            db.commit()

    return PropertyMatchResponse(
        lead_id=req.lead_id,
        customer_name=customer_name,
        criteria_summary=criteria_summary,
        exact_matches=exact_matches,
        nearby_alternatives=nearby_alternatives,
        explanation=explanation,
    )


def compare_properties(db: Session, req: PropertyCompareRequest) -> PropertyCompareResponse:
    """Compare 2 to 4 properties side by side on price, price/sq ft, area, and amenities."""
    props: List[Property] = []
    if req.property_ids:
        props = db.query(Property).filter(Property.id.in_(req.property_ids)).all()
    else:
        q = db.query(Property).filter(Property.availability_status == "Available", Property.transaction_type == "Buy")
        if req.preferred_locality:
            q = q.filter(Property.location.ilike(f"%{req.preferred_locality}%"))
        if req.configuration:
            q = q.filter(Property.configuration.ilike(req.configuration))
        if req.max_budget:
            q = q.filter(Property.price <= req.max_budget)
        props = q.order_by(Property.price.asc()).limit(3).all()

    if len(props) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least 2 matching properties are required for side-by-side comparison.",
        )

    items: List[ComparedPropertyItem] = []
    for p in props[:4]:
        ppsf = round(p.price / p.area_sqft) if p.area_sqft else 0
        items.append(
            ComparedPropertyItem(
                property=PropertyOut.model_validate(p),
                price_per_sqft=ppsf,
                amenity_count=len(p.amenities or []),
            )
        )

    lowest_price = min(items, key=lambda x: x.property.price)
    largest_area = max(items, key=lambda x: x.property.area_sqft)
    best_ppsf = min(items, key=lambda x: x.price_per_sqft or 10**9)

    highlights = {
        "lowest_price_title": lowest_price.property.title,
        "lowest_price": lowest_price.property.price,
        "largest_area_title": largest_area.property.title,
        "largest_area_sqft": largest_area.property.area_sqft,
        "best_value_ppsf_title": best_ppsf.property.title,
        "best_value_ppsf": best_ppsf.price_per_sqft,
    }
    summary = (
        f"Compared {len(items)} properties: {lowest_price.property.title} is most affordable at "
        f"{format_inr(lowest_price.property.price)}, {largest_area.property.title} offers the largest space "
        f"({largest_area.property.area_sqft} sq ft), and {best_ppsf.property.title} has the lowest rate "
        f"(₹{best_ppsf.price_per_sqft:,}/sq ft)."
    )
    return PropertyCompareResponse(
        compared_properties=items,
        highlights=highlights,
        summary=summary,
    )
