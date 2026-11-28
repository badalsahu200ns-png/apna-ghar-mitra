from collections import defaultdict
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session
from app.models.entities import Appointment, Consultant, Conversion, Lead, Notification, Property, Reminder, SalesTarget, now_ist
from app.schemas.schemas import SalesTargetUpdate
from app.utils.formatters import today_ist

LEAD_FUNNEL_STAGES = [
    "New",
    "Contacted",
    "Qualified",
    "Property Matched",
    "Site Visit Scheduled",
    "Negotiation",
    "Converted",
]


def _filter_by_period(items: list, date_attr: str, period: str, start_date: Optional[str], end_date: Optional[str]) -> list:
    now = today_ist().replace(tzinfo=None)
    if start_date or end_date:
        s_dt = datetime.strptime(start_date, "%Y-%m-%d") if start_date else datetime(2000, 1, 1)
        e_dt = datetime.strptime(end_date, "%Y-%m-%d") + timedelta(days=1) if end_date else datetime(2100, 1, 1)
    elif period == "monthly":
        s_dt = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        e_dt = now + timedelta(days=1)
    elif period == "quarterly":
        q_month = ((now.month - 1) // 3) * 3 + 1
        s_dt = now.replace(month=q_month, day=1, hour=0, minute=0, second=0, microsecond=0)
        e_dt = now + timedelta(days=1)
    else:
        return items

    result = []
    for item in items:
        val = getattr(item, date_attr)
        if isinstance(val, str):
            try:
                dt = datetime.strptime(val[:10], "%Y-%m-%d")
            except ValueError:
                continue
        else:
            dt = val
        if s_dt <= dt < e_dt:
            result.append(item)
    return result


def get_dashboard_summary(
    db: Session,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    consultant: Optional[str] = None,
    locality: Optional[str] = None,
    stage: Optional[str] = None,
) -> Dict[str, Any]:
    now = today_ist().replace(tzinfo=None)
    today_str = now.strftime("%Y-%m-%d")

    all_leads = db.query(Lead).all()
    all_props = db.query(Property).all()
    all_appts = db.query(Appointment).all()
    all_reminders = db.query(Reminder).all()
    all_conversions = db.query(Conversion).all()
    notifications = db.query(Notification).order_by(Notification.created_at.desc()).limit(10).all()

    # Apply optional dashboard filters dynamically
    leads = _filter_by_period(all_leads, "created_at", "all", start_date, end_date)
    if consultant and consultant != "All":
        leads = [l for l in leads if l.assigned_agent == consultant]
    if locality and locality != "All":
        leads = [l for l in leads if (l.preferred_locality or "").lower() == locality.lower()]
    if stage and stage != "All":
        leads = [l for l in leads if l.status == stage]

    lead_ids = {l.id for l in leads}
    has_lead_filter = any([start_date, end_date, consultant and consultant != "All", locality and locality != "All", stage and stage != "All"])

    props = all_props
    if locality and locality != "All":
        props = [p for p in props if p.location.lower() == locality.lower()]

    appts = _filter_by_period(all_appts, "appointment_date", "all", start_date, end_date)
    if has_lead_filter:
        appts = [a for a in appts if a.lead_id in lead_ids]

    reminders = all_reminders
    if has_lead_filter:
        reminders = [r for r in reminders if r.lead_id in lead_ids]

    total_leads = len(leads)
    new_leads = sum(1 for l in leads if l.status == "New")
    active_leads = sum(1 for l in leads if l.status not in ("Converted", "Lost"))
    qualified_leads = sum(
        1 for l in leads if l.status in ("Qualified", "Property Matched", "Site Visit Scheduled", "Negotiation", "Converted")
    )
    converted_leads = [l for l in leads if l.status == "Converted"]

    # Revenue is calculated strictly from valid Conversion records
    conv_map = {c.lead_id: c.deal_value for c in all_conversions}
    total_revenue = sum(conv_map[l.id] for l in converted_leads if l.id in conv_map)
    conversion_rate_pct = round((len(converted_leads) / total_leads * 100.0), 1) if total_leads else 0.0

    active_properties = sum(1 for p in props if p.availability_status == "Available")

    site_visits = sum(1 for a in appts if a.appointment_type == "Property Site Visit" and a.status != "Cancelled")
    completed_appts = sum(1 for a in appts if a.status == "Completed")
    upcoming_appts = [
        a for a in appts if a.status == "Scheduled" and a.appointment_date >= today_str
    ]
    upcoming_appts.sort(key=lambda x: (x.appointment_date, x.start_time))

    pending_reminders = [r for r in reminders if r.status == "Pending"]
    overdue_reminders = [r for r in pending_reminders if r.due_date < today_str]
    today_reminders = [r for r in pending_reminders if r.due_date == today_str]

    month_label = now.strftime("%Y-%m")
    monthly_target = db.query(SalesTarget).filter(SalesTarget.period_label == month_label).first()
    if not monthly_target:
        monthly_target = db.query(SalesTarget).filter(SalesTarget.period_type == "Monthly").first()

    property_matches = sum(
        1 for l in leads if l.status in ("Property Matched", "Site Visit Scheduled", "Negotiation", "Converted")
    )

    consultants_list = sorted({l.assigned_agent for l in all_leads if l.assigned_agent})
    localities_list = sorted({l.preferred_locality for l in all_leads if l.preferred_locality})

    return {
        "kpis": {
            "total_leads": total_leads,
            "new_leads": new_leads,
            "active_leads": active_leads,
            "qualified_leads": qualified_leads,
            "active_properties": active_properties,
            "total_properties": len(props),
            "property_matches": property_matches,
            "site_visits": site_visits,
            "completed_appointments": completed_appts,
            "conversions": len(converted_leads),
            "closed_deals": len(converted_leads),
            "conversion_rate_pct": conversion_rate_pct,
            "revenue": total_revenue,
            "pending_followups": len(pending_reminders),
            "overdue_followups": len(overdue_reminders),
            "today_followups": len(today_reminders),
        },
        "target_summary": _build_target_progress(monthly_target, leads, appts, conv_map) if monthly_target else None,
        "filter_options": {
            "consultants": consultants_list,
            "localities": localities_list,
            "stages": LEAD_FUNNEL_STAGES + ["Lost"],
        },
        "upcoming_appointments": [
            {
                "id": a.id,
                "appointment_code": a.appointment_code,
                "customer_name": a.customer_name,
                "property_title": a.property_title,
                "appointment_date": a.appointment_date,
                "start_time": a.start_time,
                "appointment_type": a.appointment_type,
                "meeting_location": a.meeting_location,
            }
            for a in upcoming_appts[:25]
        ],
        "priority_reminders": [
            {
                "id": r.id,
                "reminder_code": r.reminder_code,
                "customer_name": r.customer_name,
                "title": r.title,
                "due_date": r.due_date,
                "due_time": r.due_time,
                "priority": r.priority,
                "is_overdue": r.due_date < today_str,
            }
            for r in sorted(pending_reminders, key=lambda x: (x.due_date, x.due_time))[:6]
        ],
        "recent_leads": [
            {
                "id": l.id,
                "lead_code": l.lead_code,
                "customer_name": l.customer_name,
                "preferred_locality": l.preferred_locality,
                "configuration": l.configuration,
                "max_budget": l.max_budget,
                "status": l.status,
                "priority": l.priority,
            }
            for l in sorted(leads, key=lambda x: x.created_at, reverse=True)[:5]
        ],
        "unread_notifications_count": sum(1 for n in notifications if not n.is_read),
    }


def _build_target_progress(
    target: SalesTarget,
    leads: List[Lead],
    appts: List[Appointment],
    conv_map: Dict[int, int] | None = None,
) -> Dict[str, Any]:
    converted = [l for l in leads if l.status == "Converted"]
    achieved_sales = len(converted)
    achieved_revenue = sum((conv_map or {}).get(l.id, 0) for l in converted)
    achieved_visits = sum(1 for a in appts if a.appointment_type == "Property Site Visit" and a.status != "Cancelled")
    conversion_rate = round((achieved_sales / len(leads) * 100.0), 1) if leads else 0.0

    sales_pct = round(min(100.0, (achieved_sales / target.sales_target_count) * 100), 1) if target.sales_target_count else 0.0
    rev_pct = round(min(100.0, (achieved_revenue / target.revenue_target) * 100), 1) if target.revenue_target else 0.0
    visit_pct = round(min(100.0, (achieved_visits / target.site_visit_target) * 100), 1) if target.site_visit_target else 0.0

    return {
        "id": target.id,
        "period_type": target.period_type,
        "period_label": target.period_label,
        "sales": {
            "target": target.sales_target_count,
            "achieved": achieved_sales,
            "remaining": max(0, target.sales_target_count - achieved_sales),
            "completion_pct": sales_pct,
        },
        "revenue": {
            "target": target.revenue_target,
            "achieved": achieved_revenue,
            "remaining": max(0, target.revenue_target - achieved_revenue),
            "completion_pct": rev_pct,
        },
        "site_visits": {
            "target": target.site_visit_target,
            "achieved": achieved_visits,
            "remaining": max(0, target.site_visit_target - achieved_visits),
            "completion_pct": visit_pct,
        },
        "conversion_rate": {
            "target_pct": target.conversion_target_pct,
            "achieved_pct": conversion_rate,
        },
    }


def get_sales_analytics(
    db: Session,
    period: str = "all",
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> Dict[str, Any]:
    all_leads = db.query(Lead).all()
    all_appts = db.query(Appointment).all()
    all_reminders = db.query(Reminder).all()
    all_props = db.query(Property).all()
    all_conversions = db.query(Conversion).all()
    conv_map = {c.lead_id: c.deal_value for c in all_conversions}

    leads = _filter_by_period(all_leads, "created_at", period, start_date, end_date)
    appts = _filter_by_period(all_appts, "appointment_date", period, start_date, end_date)
    reminders = _filter_by_period(all_reminders, "due_date", period, start_date, end_date)

    monthly_leads_map: Dict[str, int] = defaultdict(int)
    monthly_rev_map: Dict[str, int] = defaultdict(int)
    monthly_conv_map: Dict[str, int] = defaultdict(int)
    for l in leads:
        m_key = l.created_at.strftime("%b %Y")
        monthly_leads_map[m_key] += 1
        if l.status == "Converted":
            monthly_conv_map[m_key] += 1
            monthly_rev_map[m_key] += conv_map.get(l.id, 0)

    months_sorted = sorted(
        monthly_leads_map.keys(),
        key=lambda k: datetime.strptime(k, "%b %Y"),
    )
    monthly_lead_generation = [
        {"month": m, "leads": monthly_leads_map[m], "conversions": monthly_conv_map[m]}
        for m in months_sorted
    ]
    monthly_revenue = [
        {"month": m, "revenue": monthly_rev_map[m], "deals": monthly_conv_map[m]}
        for m in months_sorted
    ]

    stage_counts = defaultdict(int)
    for l in leads:
        stage_counts[l.status] += 1
    conversion_funnel = [
        {"stage": stage, "count": stage_counts.get(stage, 0)}
        for stage in LEAD_FUNNEL_STAGES
    ]

    visit_map: Dict[str, Dict[str, int]] = defaultdict(lambda: {"scheduled": 0, "completed": 0, "cancelled": 0})
    for a in appts:
        d_key = a.appointment_date
        if a.status == "Completed":
            visit_map[d_key]["completed"] += 1
        elif a.status == "Cancelled":
            visit_map[d_key]["cancelled"] += 1
        else:
            visit_map[d_key]["scheduled"] += 1
    site_visit_trends = [
        {"date": d, **visit_map[d]} for d in sorted(visit_map.keys())
    ]

    source_map: Dict[str, int] = defaultdict(int)
    for l in leads:
        source_map[l.lead_source or "Other"] += 1
    lead_sources = [{"source": k, "count": v} for k, v in sorted(source_map.items(), key=lambda x: -x[1])]

    today_str = today_ist().strftime("%Y-%m-%d")
    fu_completed = sum(1 for r in reminders if r.status == "Completed")
    fu_pending = sum(1 for r in reminders if r.status == "Pending" and r.due_date >= today_str)
    fu_overdue = sum(1 for r in reminders if r.status == "Pending" and r.due_date < today_str)
    followup_stats = [
        {"name": "Completed", "value": fu_completed},
        {"name": "Upcoming/Today", "value": fu_pending},
        {"name": "Overdue", "value": fu_overdue},
    ]

    converted_leads = [l for l in leads if l.status == "Converted"]
    total_revenue = sum(conv_map.get(l.id, 0) for l in converted_leads)

    return {
        "kpis": {
            "total_leads": len(leads),
            "new_leads": sum(1 for l in leads if l.status == "New"),
            "active_leads": sum(1 for l in leads if l.status not in ("Converted", "Lost")),
            "qualified_leads": sum(1 for l in leads if l.status in ("Qualified", "Property Matched", "Site Visit Scheduled", "Negotiation", "Converted")),
            "active_properties": sum(1 for p in all_props if p.availability_status == "Available"),
            "site_visits": sum(1 for a in appts if a.appointment_type == "Property Site Visit" and a.status != "Cancelled"),
            "completed_appointments": sum(1 for a in appts if a.status == "Completed"),
            "conversions": len(converted_leads),
            "closed_deals": len(converted_leads),
            "revenue": total_revenue,
            "pending_followups": fu_pending + fu_overdue,
            "conversion_rate_pct": round((len(converted_leads) / len(leads) * 100.0), 1) if leads else 0.0,
        },
        "monthly_lead_generation": monthly_lead_generation,
        "conversion_funnel": conversion_funnel,
        "site_visit_trends": site_visit_trends,
        "monthly_revenue": monthly_revenue,
        "lead_sources": lead_sources,
        "followup_stats": followup_stats,
        "consultant_performance": get_consultant_performance(db),
    }


def get_consultant_performance(db: Session) -> List[Dict[str, Any]]:
    """Calculate consultant KPIs strictly from linked Leads, Appointments, Reminders, and Conversions."""
    consultants = db.query(Consultant).order_by(Consultant.consultant_code.asc()).all()
    leads = db.query(Lead).all()
    appts = db.query(Appointment).all()
    reminders = db.query(Reminder).all()
    conversions = db.query(Conversion).all()
    conv_by_lead = {c.lead_id: c.deal_value for c in conversions}

    rows: List[Dict[str, Any]] = []
    for c in consultants:
        c_leads = [l for l in leads if l.consultant_id == c.id or l.assigned_agent == c.full_name]
        c_lead_ids = {l.id for l in c_leads}
        c_appts = [a for a in appts if a.assigned_agent == c.full_name and a.status != "Cancelled"]
        c_pending_rem = [r for r in reminders if r.lead_id in c_lead_ids and r.status == "Pending"]
        c_converted = [l for l in c_leads if l.status == "Converted"]
        # Keep revenue strictly linked to valid converted leads owned by this consultant
        c_revenue = sum(conv_by_lead.get(l.id, 0) for l in c_converted)
        conv_rate = round((len(c_converted) / len(c_leads) * 100.0), 1) if c_leads else 0.0

        rows.append({
            "consultant_code": c.consultant_code,
            "full_name": c.full_name,
            "role": c.role,
            "total_leads": len(c_leads),
            "active_leads": sum(1 for l in c_leads if l.status not in ("Converted", "Lost")),
            "appointments": len(c_appts),
            "site_visits": sum(1 for a in c_appts if a.appointment_type == "Property Site Visit"),
            "pending_followups": len(c_pending_rem),
            "conversions": len(c_converted),
            "conversion_rate_pct": conv_rate,
            "revenue": c_revenue,
        })
    return rows


def get_targets(db: Session) -> Dict[str, Any]:
    targets = db.query(SalesTarget).order_by(SalesTarget.period_type.asc()).all()
    leads = db.query(Lead).all()
    appts = db.query(Appointment).all()
    conv_map = {c.lead_id: c.deal_value for c in db.query(Conversion).all()}
    return {
        "targets": [_build_target_progress(t, leads, appts, conv_map) for t in targets],
    }


def upsert_target(db: Session, payload: SalesTargetUpdate) -> SalesTarget:
    now = today_ist().replace(tzinfo=None)
    if payload.period_label:
        label = payload.period_label
    elif payload.period_type == "Monthly":
        label = now.strftime("%Y-%m")
    else:
        label = f"{now.year}-Q{(now.month - 1) // 3 + 1}"

    target = db.query(SalesTarget).filter(SalesTarget.period_type == payload.period_type).first()
    if target:
        target.period_label = label
        target.sales_target_count = payload.sales_target_count
        target.revenue_target = payload.revenue_target
        target.site_visit_target = payload.site_visit_target
        target.conversion_target_pct = payload.conversion_target_pct
        target.updated_at = now_ist()
    else:
        target = SalesTarget(
            period_type=payload.period_type,
            period_label=label,
            sales_target_count=payload.sales_target_count,
            revenue_target=payload.revenue_target,
            site_visit_target=payload.site_visit_target,
            conversion_target_pct=payload.conversion_target_pct,
        )
        db.add(target)
    db.commit()
    db.refresh(target)
    return target
