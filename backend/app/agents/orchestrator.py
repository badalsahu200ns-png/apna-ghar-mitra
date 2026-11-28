from datetime import timedelta
import uuid
from typing import Any, Dict, Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from app.agents.domain_agents import (
    AppointmentAgent,
    CallingAgent,
    FollowupAgent,
    LeadManagementAgent,
    PropertyMatchingAgent,
    RealEstateMentorAgent,
    SalesIntelligenceAgent,
    format_property_price_explanation,
)
from app.agents.intent_parser import parse_command
from app.models.entities import Appointment, AssistantLog, Lead, Property, Reminder
from app.schemas.schemas import (
    AppointmentCreate,
    AssistantConfirmRequest,
    AssistantMessageRequest,
    AssistantResponse,
    LeadCreate,
    LeadUpdate,
    PropertyCompareRequest,
    PropertyCreate,
    ReminderCreate,
    ReminderUpdate,
)
from app.services import analytics_service, appointment_service, lead_service, property_service, reminder_service
from app.utils.formatters import format_inr, today_ist

lead_agent = LeadManagementAgent()
property_agent = PropertyMatchingAgent()
calling_agent = CallingAgent()
appointment_agent = AppointmentAgent()
followup_agent = FollowupAgent()
sales_agent = SalesIntelligenceAgent()
mentor_agent = RealEstateMentorAgent()


def _recent_customer_from_session(db: Session, session_id: str) -> Optional[str]:
    logs = (
        db.query(AssistantLog)
        .filter(AssistantLog.session_id == session_id)
        .order_by(AssistantLog.id.desc())
        .limit(8)
        .all()
    )
    for log in logs:
        c_name = (log.entities_json or {}).get("customer_name")
        if c_name:
            return c_name
    return None


def _log_turn(
    db: Session,
    session_id: str,
    user_message: str,
    recognized_language: str,
    intent: str,
    entities: Dict[str, Any],
    status_val: str,
    reply: str,
    confirmation_token: Optional[str] = None,
    action_summary: Optional[str] = None,
) -> AssistantLog:
    entry = AssistantLog(
        session_id=session_id,
        user_message=user_message,
        recognized_language=recognized_language,
        intent=intent,
        entities_json=entities,
        status=status_val,
        confirmation_token=confirmation_token,
        assistant_reply=reply,
        action_summary=action_summary,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


def handle_message(db: Session, payload: AssistantMessageRequest) -> AssistantResponse:
    known_names = [row[0] for row in db.query(Lead.customer_name).all()]
    parsed = parse_command(payload.message, payload.language, known_names)
    intent = parsed["intent"]
    lang = parsed["recognized_language"]
    entities = parsed["entities"]

    # Fill customer from session context for follow-up/visit/call/match/status if omitted
    lower_msg = payload.message.lower()
    if not entities.get("customer_name") and (
        intent in {
            "GET_LEAD_STATUS",
            "MATCH_PROPERTIES",
            "SIMULATE_CALL",
            "SCHEDULE_APPOINTMENT",
            "CANCEL_APPOINTMENT",
            "CREATE_REMINDER",
            "COMPLETE_REMINDER",
        }
        or any(w in lower_msg for w in ["him", "her", "uska", "uske", "uski", "unka", "unke", "usko", "isko", "these", "this"])
    ):
        recent = _recent_customer_from_session(db, payload.session_id)
        if recent:
            entities["customer_name"] = recent

    # --- 0a. GET_LEADS_BY_DATE ---
    if intent == "GET_LEADS_BY_DATE":
        raw_msg = payload.message.strip()
        lower_msg = raw_msg.lower()
        is_english = "en" in lang.lower() or not any(w in lower_msg for w in ["kya", "hai", "karo", "dikhao", "madad", "chahiye", "kaise", "bol", "mujhe", "mera", "batao", "kal", "aaj", "kin"])

        # Determine target date in Asia/Kolkata
        target_date = entities.get("date")
        if not target_date:
            if any(w in lower_msg for w in ["tomorrow", "kal", "टुमारो"]):
                target_date = (today_ist() + timedelta(days=1)).strftime("%Y-%m-%d")
                date_label = "Tomorrow"
            elif any(w in lower_msg for w in ["today", "aaj", "टुडे"]):
                target_date = today_ist().strftime("%Y-%m-%d")
                date_label = "Today"
            else:
                target_date = (today_ist() + timedelta(days=1)).strftime("%Y-%m-%d")
                date_label = "Tomorrow"
        else:
            today_str = today_ist().strftime("%Y-%m-%d")
            tomorrow_str = (today_ist() + timedelta(days=1)).strftime("%Y-%m-%d")
            if target_date == tomorrow_str:
                date_label = "Tomorrow"
            elif target_date == today_str:
                date_label = "Today"
            else:
                date_label = entities.get("date_label") or target_date

        leads_by_followup = (
            db.query(Lead)
            .filter(Lead.next_follow_up_date == target_date)
            .all()
        )
        reminders_on_date = (
            db.query(Reminder)
            .filter(Reminder.due_date == target_date, Reminder.status != "Cancelled")
            .all()
        )
        appointments_on_date = (
            db.query(Appointment)
            .filter(Appointment.appointment_date == target_date, Appointment.status != "Cancelled")
            .all()
        )

        lead_map: Dict[int, Dict[str, Any]] = {}
        for l in leads_by_followup:
            lead_map[l.id] = {
                "id": l.id,
                "lead_code": l.lead_code,
                "customer_name": l.customer_name,
                "phone": l.phone or "+91 98765 43210 (Demo)",
                "preferred_locality": l.preferred_locality or "Bhubaneswar",
                "configuration": l.configuration or "2BHK",
                "max_budget": l.max_budget,
                "status": l.status,
                "priority": l.priority or "Medium",
                "assigned_agent": l.assigned_agent,
                "follow_up_time": "10:30 AM",
                "action_type": "Follow-up Call",
                "action_detail": f"Follow up with {l.customer_name}",
            }

        for r in reminders_on_date:
            if r.lead_id and r.lead_id in lead_map:
                lead_map[r.lead_id]["follow_up_time"] = r.due_time
                lead_map[r.lead_id]["action_type"] = "Follow-up Reminder"
                lead_map[r.lead_id]["action_detail"] = r.title
            elif r.lead_id:
                l_obj = db.query(Lead).filter(Lead.id == r.lead_id).first()
                if l_obj:
                    lead_map[l_obj.id] = {
                        "id": l_obj.id,
                        "lead_code": l_obj.lead_code,
                        "customer_name": l_obj.customer_name,
                        "phone": l_obj.phone or "+91 98765 43210 (Demo)",
                        "preferred_locality": l_obj.preferred_locality or "Bhubaneswar",
                        "configuration": l_obj.configuration or "2BHK",
                        "max_budget": l_obj.max_budget,
                        "status": l_obj.status,
                        "priority": l_obj.priority or "Medium",
                        "assigned_agent": l_obj.assigned_agent,
                        "follow_up_time": r.due_time,
                        "action_type": "Follow-up Reminder",
                        "action_detail": r.title,
                    }

        for a in appointments_on_date:
            if a.lead_id and a.lead_id in lead_map:
                lead_map[a.lead_id]["follow_up_time"] = a.start_time
                lead_map[a.lead_id]["action_type"] = "Site Visit"
                lead_map[a.lead_id]["action_detail"] = a.property_title or a.meeting_location
            elif a.lead_id:
                l_obj = db.query(Lead).filter(Lead.id == a.lead_id).first()
                if l_obj:
                    lead_map[l_obj.id] = {
                        "id": l_obj.id,
                        "lead_code": l_obj.lead_code,
                        "customer_name": l_obj.customer_name,
                        "phone": l_obj.phone or "+91 98765 43210 (Demo)",
                        "preferred_locality": l_obj.preferred_locality or "Bhubaneswar",
                        "configuration": l_obj.configuration or "2BHK",
                        "max_budget": l_obj.max_budget,
                        "status": l_obj.status,
                        "priority": l_obj.priority or "High",
                        "assigned_agent": a.assigned_agent,
                        "follow_up_time": a.start_time,
                        "action_type": "Site Visit",
                        "action_detail": a.property_title or a.meeting_location,
                    }

        lead_items = list(lead_map.values())
        count = len(lead_items)

        if count > 0:
            top_preview = "\n".join(
                f"• **{item['customer_name']}** ({item['lead_code']}): {item['configuration']} in {item['preferred_locality']}, Budget: {format_inr(item['max_budget']) if item['max_budget'] else 'N/A'}\n"
                f"  - Action: **{item['action_type']}** at {item['follow_up_time']} ({item['action_detail']})\n"
                f"  - Consultant: {item['assigned_agent']}"
                for item in lead_items[:6]
            )
            if is_english:
                reply = (
                    f"Here are your **{count} leads** scheduled for **{date_label.lower()}** ({target_date}):\n\n"
                    f"{top_preview}"
                )
                spoken_reply = f"Here are your {count} leads scheduled for {date_label.lower()}. Details are shown on your screen."
            else:
                reply = (
                    f"CRM ke anusaar **{date_label.lower()}** ({target_date}) ke liye kul **{count} leads** scheduled hain:\n\n"
                    f"{top_preview}"
                )
                spoken_reply = f"{date_label} ke liye aapke paas {count} leads scheduled hain. Screen par unki details display kar di gayi hain."
        else:
            if is_english:
                reply = f"You don't have any leads scheduled for {date_label.lower()} ({target_date})."
                spoken_reply = f"You don't have any leads scheduled for {date_label.lower()}."
            else:
                reply = f"CRM mein {date_label.lower()} ({target_date}) ke liye koi scheduled lead ya follow-up nahi mila."
                spoken_reply = f"{date_label} ke liye koi scheduled lead nahi hai."

        _log_turn(db, payload.session_id, payload.message, lang, intent, entities, "completed", reply)
        return AssistantResponse(
            status="completed",
            intent=intent,
            recognized_language=lang,
            reply=reply,
            spoken_reply=spoken_reply,
            extracted_entities=entities,
            data={
                "leads": lead_items,
                "count": count,
                "date": target_date,
                "date_label": date_label,
            },
        )

    # --- 0b. GET_SITE_VISITS ---
    if intent == "GET_SITE_VISITS":
        raw_msg = payload.message.strip()
        lower_msg = raw_msg.lower()
        is_english = "en" in lang.lower() or not any(w in lower_msg for w in ["kya", "hai", "karo", "dikhao", "madad", "chahiye", "kaise", "bol", "mujhe", "mera", "batao", "kal", "aaj"])

        target_date = entities.get("date")
        if not target_date:
            if any(w in lower_msg for w in ["tomorrow", "kal", "टुमारो"]):
                target_date = (today_ist() + timedelta(days=1)).strftime("%Y-%m-%d")
                date_label = "Tomorrow"
            elif any(w in lower_msg for w in ["today", "aaj", "टुडे"]):
                target_date = today_ist().strftime("%Y-%m-%d")
                date_label = "Today"
            else:
                target_date = None
                date_label = "Upcoming"
        else:
            today_str = today_ist().strftime("%Y-%m-%d")
            tomorrow_str = (today_ist() + timedelta(days=1)).strftime("%Y-%m-%d")
            if target_date == tomorrow_str:
                date_label = "Tomorrow"
            elif target_date == today_str:
                date_label = "Today"
            else:
                date_label = entities.get("date_label") or target_date

        if target_date:
            appts = (
                db.query(Appointment)
                .filter(Appointment.appointment_date == target_date, Appointment.status != "Cancelled")
                .order_by(Appointment.start_time.asc())
                .all()
            )
        else:
            appts = (
                db.query(Appointment)
                .filter(Appointment.appointment_date >= today_ist().strftime("%Y-%m-%d"), Appointment.status != "Cancelled")
                .order_by(Appointment.appointment_date.asc(), Appointment.start_time.asc())
                .limit(10)
                .all()
            )

        appt_items = [
            {
                "id": a.id,
                "appointment_code": a.appointment_code,
                "customer_name": a.customer_name,
                "property_title": a.property_title or "Property Visit",
                "appointment_date": a.appointment_date,
                "start_time": a.start_time,
                "end_time": a.end_time,
                "meeting_location": a.meeting_location,
                "status": a.status,
                "assigned_agent": a.assigned_agent,
            }
            for a in appts
        ]

        if appt_items:
            lines = "\n".join(
                f"• **{a['appointment_code']}**: {a['customer_name']} — {a['property_title']} ({a['appointment_date']} at {a['start_time']} IST, {a['meeting_location']})"
                for a in appt_items
            )
            if is_english:
                reply = f"Here are your **{len(appt_items)} scheduled site visits** for {date_label.lower()}:\n\n{lines}"
                spoken_reply = f"You have {len(appt_items)} scheduled site visits for {date_label.lower()}."
            else:
                reply = f"**{date_label}** ke liye kul **{len(appt_items)} site visits** scheduled hain:\n\n{lines}"
                spoken_reply = f"{date_label} ke liye {len(appt_items)} site visits scheduled hain."
        else:
            if is_english:
                reply = f"No site visits are scheduled for {date_label.lower()}."
                spoken_reply = f"No site visits scheduled for {date_label.lower()}."
            else:
                reply = f"CRM mein {date_label.lower()} ke liye koi scheduled site visit nahi mila."
                spoken_reply = f"{date_label} ke liye koi site visit scheduled nahi hai."

        _log_turn(db, payload.session_id, payload.message, lang, intent, entities, "completed", reply)
        return AssistantResponse(
            status="completed",
            intent=intent,
            recognized_language=lang,
            reply=reply,
            spoken_reply=spoken_reply,
            extracted_entities=entities,
            data={"appointments": appt_items, "count": len(appt_items), "date_label": date_label},
        )

    # --- 0c. GET_OVERDUE_FOLLOWUPS ---
    if intent == "GET_OVERDUE_FOLLOWUPS":
        today_str = today_ist().strftime("%Y-%m-%d")
        overdue_rems = (
            db.query(Reminder)
            .filter(Reminder.due_date < today_str, Reminder.status == "Pending")
            .order_by(Reminder.due_date.asc())
            .all()
        )
        rem_items = [
            {
                "id": r.id,
                "reminder_code": r.reminder_code,
                "customer_name": r.customer_name,
                "title": r.title,
                "due_date": r.due_date,
                "due_time": r.due_time,
                "priority": r.priority,
            }
            for r in overdue_rems
        ]
        if rem_items:
            lines = "\n".join(
                f"• **{r['customer_name']}**: {r['title']} (Due: {r['due_date']} {r['due_time']}, Priority: {r['priority']})"
                for r in rem_items[:8]
            )
            reply = f"CRM mein kul **{len(rem_items)} overdue follow-ups** hain jinpar immediate action zaroori hai:\n\n{lines}"
            spoken_reply = f"Aapke {len(rem_items)} overdue follow-up reminders pending hain."
        else:
            reply = "Great news! Aapke paas abhi koi overdue follow-up reminder pending nahi hai."
            spoken_reply = "Koi overdue follow-up reminder pending nahi hai."

        _log_turn(db, payload.session_id, payload.message, lang, intent, entities, "completed", reply)
        return AssistantResponse(
            status="completed",
            intent=intent,
            recognized_language=lang,
            reply=reply,
            spoken_reply=spoken_reply,
            extracted_entities=entities,
            data={"reminders": rem_items, "count": len(rem_items), "overdue": True},
        )

    # --- 0d. GET_LEAD_DETAILS ---
    if intent == "GET_LEAD_DETAILS":
        cname = entities.get("customer_name")
        lead = lead_agent.find_lead(db, cname) if cname else None
        if not lead and not cname:
            cname = _recent_customer_from_session(db, payload.session_id)
            lead = lead_agent.find_lead(db, cname) if cname else None

        if not lead:
            all_leads = db.query(Lead).limit(5).all()
            lead_names = ", ".join(l.customer_name for l in all_leads)
            reply = (
                f"CRM mein '{cname}' naam ka koi active lead nahi mila." if cname
                else "Kis customer ki lead details dekhna chahte hain? Kripya naam batayein."
            )
            if all_leads:
                reply += f" Available leads: {lead_names}."
            _log_turn(db, payload.session_id, payload.message, lang, intent, entities, "completed", reply)
            return AssistantResponse(status="completed", intent=intent, recognized_language=lang, reply=reply, spoken_reply=reply, extracted_entities=entities)

        entities["customer_name"] = lead.customer_name
        entities["lead_id"] = lead.id
        budget_str = format_inr(lead.max_budget) if lead.max_budget else "Not specified"
        reminders = db.query(Reminder).filter(Reminder.lead_id == lead.id).all()
        appointments = db.query(Appointment).filter(Appointment.lead_id == lead.id).all()

        rem_str = f"{len(reminders)} reminder(s) configured" if reminders else "No reminders set"
        appt_str = f"{len(appointments)} site visit(s) scheduled" if appointments else "No site visits booked"

        reply = (
            f"**Complete Lead Profile: {lead.customer_name}** ({lead.lead_code})\n\n"
            f"• **Status**: {lead.status} (Priority: {lead.priority})\n"
            f"• **Requirement**: {lead.configuration or 'Property'} in {lead.preferred_locality or 'Bhubaneswar'}\n"
            f"• **Budget**: {budget_str} ({lead.transaction_type})\n"
            f"• **Buying Timeline**: {lead.buying_timeline or 'Immediate'}\n"
            f"• **Phone**: {lead.phone or '+91 98765 43210 (Demo)'}\n"
            f"• **Assigned Consultant**: {lead.assigned_agent}\n"
            f"• **Next Follow-up Date**: {lead.next_follow_up_date or 'Not scheduled'}\n"
            f"• **Active Operations**: {rem_str} • {appt_str}"
        )
        spoken_reply = f"{lead.customer_name} ki lead details: Status {lead.status}, Requirement {lead.configuration or 'property'} in {lead.preferred_locality or 'Bhubaneswar'}, Budget {budget_str}."

        _log_turn(db, payload.session_id, payload.message, lang, intent, entities, "completed", reply)
        return AssistantResponse(
            status="completed",
            intent=intent,
            recognized_language=lang,
            reply=reply,
            spoken_reply=spoken_reply,
            extracted_entities=entities,
            data={
                "lead": {
                    "id": lead.id,
                    "lead_code": lead.lead_code,
                    "customer_name": lead.customer_name,
                    "phone": lead.phone,
                    "email": lead.email,
                    "status": lead.status,
                    "priority": lead.priority,
                    "preferred_locality": lead.preferred_locality,
                    "configuration": lead.configuration,
                    "max_budget": lead.max_budget,
                    "assigned_agent": lead.assigned_agent,
                    "next_follow_up_date": lead.next_follow_up_date,
                    "buying_timeline": lead.buying_timeline,
                },
                "reminders": [r.title for r in reminders],
                "appointments": [a.appointment_code for a in appointments],
            },
            suggested_actions=[
                {"label": f"Match properties for {lead.customer_name}", "action": "send_message", "message": f"{lead.customer_name} ke liye matching properties dikhao."},
                {"label": f"Call {lead.customer_name}", "action": "send_message", "message": f"{lead.customer_name} ko call karo."},
                {"label": "Schedule Site Visit", "action": "send_message", "message": f"Saturday ko {lead.customer_name} ke liye site visit schedule karo."},
            ],
        )

    # --- 1b. GET_LEAD_STATUS ---
    if intent == "GET_LEAD_STATUS":
        cname = entities.get("customer_name")
        lead = lead_agent.find_lead(db, cname) if cname else None
        if not lead and not cname:
            cname = _recent_customer_from_session(db, payload.session_id)
            lead = lead_agent.find_lead(db, cname) if cname else None

        if not lead:
            all_leads = db.query(Lead).limit(5).all()
            lead_names = ", ".join(l.customer_name for l in all_leads)
            reply = (
                f"CRM mein '{cname}' naam ka koi active lead nahi mila." if cname
                else "Kis lead ka status janna chahte hain? Kripya customer ka naam batayein."
            )
            if all_leads:
                reply += f" Available leads: {lead_names}."
            _log_turn(db, payload.session_id, payload.message, lang, intent, entities, "completed", reply)
            return AssistantResponse(
                status="completed",
                intent=intent,
                recognized_language=lang,
                reply=reply,
                spoken_reply=reply,
                extracted_entities=entities,
            )

        entities["customer_name"] = lead.customer_name
        entities["lead_id"] = lead.id
        budget_str = format_inr(lead.max_budget) if lead.max_budget else "Not specified"
        latest_interaction = (
            lead.interactions[0].notes
            if (lead.interactions and len(lead.interactions) > 0)
            else f"Lead captured on {lead.created_at.strftime('%d %b %Y')}."
        )

        reply = (
            f"**{lead.customer_name}** ({lead.lead_code}) ka current pipeline status **{lead.status}** hai.\n\n"
            f"• **Requirement**: {lead.configuration or 'Property'} in {lead.preferred_locality or 'Bhubaneswar'}\n"
            f"• **Budget**: {budget_str}\n"
            f"• **Assigned Consultant**: {lead.assigned_agent}\n"
            f"• **Last Interaction**: {latest_interaction}"
        )
        spoken_reply = (
            f"{lead.customer_name} ka status {lead.status} hai. "
            f"Unka requirement {lead.configuration or 'property'} in {lead.preferred_locality or 'Bhubaneswar'}, "
            f"budget {budget_str} hai."
        )
        _log_turn(db, payload.session_id, payload.message, lang, intent, entities, "completed", reply)
        return AssistantResponse(
            status="completed",
            intent=intent,
            recognized_language=lang,
            reply=reply,
            spoken_reply=spoken_reply,
            extracted_entities=entities,
            data={
                "lead": {
                    "id": lead.id,
                    "lead_code": lead.lead_code,
                    "customer_name": lead.customer_name,
                    "status": lead.status,
                    "preferred_locality": lead.preferred_locality,
                    "configuration": lead.configuration,
                    "max_budget": lead.max_budget,
                    "assigned_agent": lead.assigned_agent,
                }
            },
            suggested_actions=[
                {"label": f"Match properties for {lead.customer_name}", "action": "send_message", "message": f"{lead.customer_name} ke liye matching properties dikhao."},
                {"label": f"Call {lead.customer_name}", "action": "send_message", "message": f"{lead.customer_name} ko call karo."},
                {"label": "Schedule Site Visit", "action": "send_message", "message": f"Saturday ko {lead.customer_name} ke liye site visit schedule karo."},
            ],
        )

    # --- 1. CREATE_LEAD ---
    if intent == "CREATE_LEAD":
        missing = []
        if not entities.get("customer_name"):
            missing.append("customer_name")
        if entities.get("budget_ambiguous"):
            missing.append("max_budget (clear amount)")
        if not entities.get("preferred_locality"):
            missing.append("preferred_locality")
        if not entities.get("configuration"):
            missing.append("configuration")
        if not entities.get("max_budget"):
            missing.append("max_budget")

        if missing:
            name_part = f" for {entities['customer_name']}" if entities.get("customer_name") else ""
            reply = (
                f"Lead add karne ke liye mujhe yeh details chahiye{name_part}: "
                + ", ".join(missing)
                + ". Example: 'Rahul ko Patia mein 2BHK chahiye, budget 65 lakh hai.'"
            )
            _log_turn(db, payload.session_id, payload.message, lang, intent, entities, "clarification_needed", reply)
            return AssistantResponse(
                status="clarification_needed",
                intent=intent,
                recognized_language=lang,
                reply=reply,
                spoken_reply=reply,
                extracted_entities=entities,
                missing_fields=missing,
            )

        existing = lead_agent.find_lead(db, entities["customer_name"])
        if existing and (existing.preferred_locality or "").lower() == (entities["preferred_locality"] or "").lower():
            reply = (
                f"{existing.customer_name} ({existing.lead_code}) already CRM mein hai "
                f"({existing.preferred_locality}, {existing.configuration}, {format_inr(existing.max_budget)}). "
                f"Duplicate avoid karne ke liye naya lead nahi banaya — kya aap existing lead update karna chahenge?"
            )
            token = f"cnf_{uuid.uuid4().hex[:12]}"
            entities["existing_lead_id"] = existing.id
            entities["update_existing"] = True
            _log_turn(db, payload.session_id, payload.message, lang, "UPDATE_LEAD", entities, "awaiting_confirmation", reply, token)
            return AssistantResponse(
                status="awaiting_confirmation",
                intent="UPDATE_LEAD",
                recognized_language=lang,
                reply=reply,
                spoken_reply=reply,
                requires_confirmation=True,
                confirmation_token=token,
                extracted_entities=entities,
                data={"existing_lead_id": existing.id, "lead_code": existing.lead_code},
            )

        token = f"cnf_{uuid.uuid4().hex[:12]}"
        budget_fmt = format_inr(entities["max_budget"])
        reply = (
            f"{entities['customer_name']} ka lead create kar doon? "
            f"{entities['preferred_locality']} mein {entities['configuration']}, budget {budget_fmt}."
        )
        _log_turn(db, payload.session_id, payload.message, lang, intent, entities, "awaiting_confirmation", reply, token)
        return AssistantResponse(
            status="awaiting_confirmation",
            intent=intent,
            recognized_language=lang,
            reply=reply,
            spoken_reply=reply,
            requires_confirmation=True,
            confirmation_token=token,
            extracted_entities=entities,
        )

    # --- 2. SEARCH_LEADS ---
    if intent == "SEARCH_LEADS":
        leads = lead_agent.search_leads(db, entities.get("customer_name"), entities.get("preferred_locality"))
        reply = f"CRM mein {len(leads)} matching lead(s) mile hain."
        _log_turn(db, payload.session_id, payload.message, lang, intent, entities, "completed", reply)
        return AssistantResponse(
            status="completed",
            intent=intent,
            recognized_language=lang,
            reply=reply,
            spoken_reply=reply,
            extracted_entities=entities,
            data={
                "leads": [
                    {
                        "id": l.id,
                        "lead_code": l.lead_code,
                        "customer_name": l.customer_name,
                        "preferred_locality": l.preferred_locality,
                        "configuration": l.configuration,
                        "max_budget": l.max_budget,
                        "status": l.status,
                    }
                    for l in leads[:8]
                ]
            },
        )

    # --- 2b. STALE_LEADS ---
    if intent == "STALE_LEADS":
        days = int(entities.get("uncontacted_days") or 7)
        stale = lead_service.find_uncontacted_leads(db, days=days)
        reply = (
            f"{len(stale)} active customer(s) hain jinse pichhle {days} dinon mein contact nahi hua hai."
            if stale
            else f"Pichhle {days} dinon mein sabhi active customers se contact ho chuka hai."
        )
        _log_turn(db, payload.session_id, payload.message, lang, intent, entities, "completed", reply)
        return AssistantResponse(
            status="completed",
            intent=intent,
            recognized_language=lang,
            reply=reply,
            spoken_reply=reply,
            extracted_entities=entities,
            data={
                "days": days,
                "total_count": len(stale),
                "leads": [
                    {
                        "id": l.id,
                        "lead_code": l.lead_code,
                        "customer_name": l.customer_name,
                        "preferred_locality": l.preferred_locality,
                        "configuration": l.configuration,
                        "status": l.status,
                        "assigned_agent": l.assigned_agent,
                        "last_interaction_at": (l.last_interaction_at or l.created_at).isoformat(),
                    }
                    for l in stale[:20]
                ],
            },
        )

    # --- 2c. COMPARE_PROPERTIES ---
    if intent == "COMPARE_PROPERTIES":
        codes = entities.get("property_codes") or []
        prop_ids: list[int] = []
        if codes:
            matched_by_code = db.query(Property).filter(Property.property_code.in_(codes)).all()
            prop_ids = [p.id for p in matched_by_code]
        else:
            # Check if property titles were mentioned
            avail_props = db.query(Property).filter(Property.availability_status == "Available").all()
            lower_msg = payload.message.lower()
            for p in avail_props:
                if p.title.lower() in lower_msg:
                    prop_ids.append(p.id)

        has_criteria = any([entities.get("preferred_locality"), entities.get("configuration"), entities.get("max_budget")])
        if len(prop_ids) < 2 and not has_criteria:
            sample_props = db.query(Property).filter(Property.availability_status == "Available").limit(4).all()
            sample_list = ", ".join(f"{p.property_code} ({p.title})" for p in sample_props[:3])
            reply = (
                "Kaun si 2 properties compare karni hain? Kripya property codes, names, ya locality/budget batayein "
                f"(e.g., 'Compare {sample_props[0].property_code} and {sample_props[1].property_code}' ya 'Compare 2BHK properties in Patia'). "
                f"Available options: {sample_list}."
                if len(sample_props) >= 2
                else "Compare karne ke liye kam se kam 2 available properties ke naam ya codes batayein."
            )
            _log_turn(db, payload.session_id, payload.message, lang, intent, entities, "clarification_needed", reply)
            return AssistantResponse(
                status="clarification_needed",
                intent=intent,
                recognized_language=lang,
                reply=reply,
                spoken_reply=reply,
                extracted_entities=entities,
                missing_fields=["property_codes or comparison criteria"],
                data={
                    "suggested_properties": [
                        {"id": p.id, "property_code": p.property_code, "title": p.title, "location": p.location, "price": p.price}
                        for p in sample_props
                    ]
                },
            )

        comp = property_service.compare_properties(
            db,
            PropertyCompareRequest(
                property_ids=prop_ids,
                preferred_locality=entities.get("preferred_locality"),
                configuration=entities.get("configuration"),
                max_budget=entities.get("max_budget"),
            ),
        )
        _log_turn(db, payload.session_id, payload.message, lang, intent, entities, "completed", comp.summary)
        return AssistantResponse(
            status="completed",
            intent=intent,
            recognized_language=lang,
            reply=comp.summary,
            spoken_reply=comp.summary,
            extracted_entities=entities,
            data={"comparison": comp.model_dump()},
        )

    # --- 3. MATCH_PROPERTIES ---
    if intent == "MATCH_PROPERTIES":
        lead = lead_agent.find_lead(db, entities.get("customer_name"))
        if not lead and not any([entities.get("preferred_locality"), entities.get("configuration"), entities.get("max_budget")]):
            reply = "Kis customer ya criteria ke liye matching properties dikhaun? Example: 'Rahul ke liye matching properties dikhao.'"
            _log_turn(db, payload.session_id, payload.message, lang, intent, entities, "clarification_needed", reply)
            return AssistantResponse(
                status="clarification_needed",
                intent=intent,
                recognized_language=lang,
                reply=reply,
                spoken_reply=reply,
                extracted_entities=entities,
                missing_fields=["customer_name or property criteria"],
            )

        if lead:
            entities["customer_name"] = lead.customer_name
            entities["lead_id"] = lead.id
        match_res = property_agent.match_for_lead_or_criteria(db, lead, entities)
        exact_cnt = len(match_res.exact_matches)
        alt_cnt = len(match_res.nearby_alternatives)
        if exact_cnt > 0:
            top_props = match_res.exact_matches[:4]
            prop_lines = "\n".join(
                f"• **{m.property.title}** ({m.property.property_code}): {m.property.configuration} in {m.property.location} — {format_inr(m.property.price)}"
                for m in top_props
            )
            criteria_str = lead.customer_name if lead else match_res.criteria_summary
            reply = (
                f"{criteria_str} ke liye **{exact_cnt} available properties** mili hain:\n\n"
                f"{prop_lines}"
            )
            top_names = ", ".join(m.property.title for m in top_props[:2])
            spoken_reply = f"{criteria_str} ke liye {exact_cnt} available properties mili hain: {top_names}."
        elif alt_cnt > 0:
            top_alts = match_res.nearby_alternatives[:3]
            alt_lines = "\n".join(
                f"• **{m.property.title}** ({m.property.property_code}): {m.property.configuration} in {m.property.location} — {format_inr(m.property.price)}"
                for m in top_alts
            )
            reply = (
                f"Exact match nahi mila ({match_res.criteria_summary}), "
                f"par {alt_cnt} nearby/close-budget available alternatives mile hain:\n\n"
                f"{alt_lines}"
            )
            spoken_reply = f"Exact match nahi mila, par {alt_cnt} alternatives available hain."
        else:
            reply = f"Abhi inventory mein {match_res.criteria_summary} ke liye koi available property nahi hai."
            spoken_reply = reply

        _log_turn(db, payload.session_id, payload.message, lang, intent, entities, "completed", reply)
        return AssistantResponse(
            status="completed",
            intent=intent,
            recognized_language=lang,
            reply=reply,
            spoken_reply=spoken_reply,
            extracted_entities=entities,
            data={"match_result": match_res.model_dump()},
            suggested_actions=[
                {"label": "Simulate Call", "action": "navigate", "path": "/leads"}
            ],
        )

    # --- 4. SIMULATE_CALL ---
    if intent == "SIMULATE_CALL":
        lead = lead_agent.find_lead(db, entities.get("customer_name"))
        if not lead:
            reply = "Kis customer ko simulated call karna hai? Pehle customer ka naam batayein (e.g., 'Rahul ko call karne ka workflow start karo')."
            _log_turn(db, payload.session_id, payload.message, lang, intent, entities, "clarification_needed", reply)
            return AssistantResponse(
                status="clarification_needed",
                intent=intent,
                recognized_language=lang,
                reply=reply,
                spoken_reply=reply,
                extracted_entities=entities,
                missing_fields=["customer_name"],
            )

        entities["customer_name"] = lead.customer_name
        entities["lead_id"] = lead.id
        entities["call_topic"] = "Saturday site visit" if "visit" in payload.message.lower() or "saturday" in payload.message.lower() else "Property follow-up"
        token = f"cnf_{uuid.uuid4().hex[:12]}"
        call_ctx = calling_agent.prepare_call_context(lead, entities["call_topic"])
        reply = (
            f"**{lead.customer_name}** ({lead.lead_code}) ke liye customer call workflow available hai. "
            f"(DEMO SIMULATION — NO REAL CALL PLACED)\n\n"
            f"> **Demo Notice**: Apna Ghar Mitra operates in demonstration mode behind `TelephonyAdapter`. "
            f"**No real cellular phone call or SMS is placed.**\n\n"
            f"Kya aap Call Simulator launch karna chahte hain jismein interactive script, objection handling, aur site visit fix karne ka workflow hai?"
        )
        _log_turn(db, payload.session_id, payload.message, lang, intent, entities, "awaiting_confirmation", reply, token)
        return AssistantResponse(
            status="awaiting_confirmation",
            intent=intent,
            recognized_language=lang,
            reply=reply,
            spoken_reply=f"{lead.customer_name} ke liye simulated call workflow available hai. Demo simulation hai, real call place nahi hogi. Kya aap call simulator open karna chahte hain?",
            requires_confirmation=True,
            confirmation_token=token,
            extracted_entities=entities,
            data={"call_preview": call_ctx},
        )

    # --- 5. SCHEDULE_APPOINTMENT ---
    if intent == "SCHEDULE_APPOINTMENT":
        lead = lead_agent.find_lead(db, entities.get("customer_name"))
        missing = []
        if not lead:
            missing.append("customer_name (existing CRM lead)")
        if not entities.get("date"):
            missing.append("date (e.g., Saturday, Kal, or YYYY-MM-DD)")

        if missing:
            reply = (
                "Site visit schedule karne ke liye kripya clear "
                + " aur ".join(missing)
                + " batayein. Example: 'Saturday ko Rahul ke liye site visit schedule karo.'"
            )
            _log_turn(db, payload.session_id, payload.message, lang, intent, entities, "clarification_needed", reply)
            return AssistantResponse(
                status="clarification_needed",
                intent=intent,
                recognized_language=lang,
                reply=reply,
                spoken_reply=reply,
                extracted_entities=entities,
                missing_fields=missing,
            )

        entities["customer_name"] = lead.customer_name
        entities["lead_id"] = lead.id
        slots_resp = appointment_agent.check_slots(db, entities["date"])
        free_slots = [s for s in slots_resp.slots if s.is_available]
        if not free_slots:
            reply = f"{entities['date_label']} ({entities['date']}) ke saare slots booked hain. Kripya koi aur din chunein."
            _log_turn(db, payload.session_id, payload.message, lang, intent, entities, "clarification_needed", reply)
            return AssistantResponse(
                status="clarification_needed",
                intent=intent,
                recognized_language=lang,
                reply=reply,
                spoken_reply=reply,
                extracted_entities=entities,
                data={"slots": [s.model_dump() for s in slots_resp.slots]},
            )

        # Pick matching property if available
        match_res = property_agent.match_for_lead_or_criteria(db, lead, entities)
        top_prop = (match_res.exact_matches[0].property if match_res.exact_matches else (match_res.nearby_alternatives[0].property if match_res.nearby_alternatives else None))
        if top_prop:
            entities["property_id"] = top_prop.id
            entities["property_title"] = top_prop.title
            entities["meeting_location"] = top_prop.full_address
        else:
            entities["meeting_location"] = f"{lead.preferred_locality or 'Patia'}, Bhubaneswar"

        requested_slot = entities.get("time_slot")
        chosen_slot = next((s for s in free_slots if s.start_time == requested_slot), None) if requested_slot else None
        entities["selected_slot"] = chosen_slot.start_time if chosen_slot else free_slots[0].start_time

        token = f"cnf_{uuid.uuid4().hex[:12]}"
        slot_labels = ", ".join(s.label.split("–")[0].strip() for s in free_slots[:4])
        reply = (
            f"{entities['date_label']} ({entities['date']}) ko {lead.customer_name} ke liye free slots available hain: "
            f"{slot_labels}. Ek slot select karke booking confirm karein."
        )
        _log_turn(db, payload.session_id, payload.message, lang, intent, entities, "awaiting_confirmation", reply, token)
        return AssistantResponse(
            status="awaiting_confirmation",
            intent=intent,
            recognized_language=lang,
            reply=reply,
            spoken_reply=reply,
            requires_confirmation=True,
            confirmation_token=token,
            extracted_entities=entities,
            data={
                "date": entities["date"],
                "date_label": entities["date_label"],
                "lead": {"id": lead.id, "customer_name": lead.customer_name},
                "property": {"id": top_prop.id, "title": top_prop.title} if top_prop else None,
                "slots": [s.model_dump() for s in slots_resp.slots],
            },
        )

    # --- 6. CANCEL_APPOINTMENT ---
    if intent == "CANCEL_APPOINTMENT":
        # If user asks to cancel a proposed (pending confirmation) appointment in this session, cancel that token directly
        pending_log = (
            db.query(AssistantLog)
            .filter(
                AssistantLog.session_id == payload.session_id,
                AssistantLog.status == "awaiting_confirmation",
                AssistantLog.intent == "SCHEDULE_APPOINTMENT",
            )
            .order_by(AssistantLog.id.desc())
            .first()
        )
        if pending_log or "proposed" in payload.message.lower():
            if pending_log:
                pending_log.status = "cancelled"
                db.commit()
                reply = "Theek hai, proposed site visit appointment cancel kar diya gaya hai. Koi database record create nahi hua."
                _log_turn(db, payload.session_id, payload.message, lang, intent, entities, "cancelled", reply)
                return AssistantResponse(
                    status="cancelled",
                    intent=intent,
                    recognized_language=lang,
                    reply=reply,
                    spoken_reply=reply,
                    extracted_entities=entities,
                )
            reply = "Is session mein koi proposed appointment pending nahi hai. Agar aap kisi existing customer ka scheduled visit cancel karna chahte hain, toh customer ka naam batayein."
            _log_turn(db, payload.session_id, payload.message, lang, intent, entities, "clarification_needed", reply)
            return AssistantResponse(
                status="clarification_needed",
                intent=intent,
                recognized_language=lang,
                reply=reply,
                spoken_reply=reply,
                extracted_entities=entities,
                missing_fields=["customer_name"],
            )

        lead = lead_agent.find_lead(db, entities.get("customer_name"))
        if not lead:
            reply = "Kis customer ka appointment cancel karna hai?"
            _log_turn(db, payload.session_id, payload.message, lang, intent, entities, "clarification_needed", reply)
            return AssistantResponse(
                status="clarification_needed",
                intent=intent,
                recognized_language=lang,
                reply=reply,
                spoken_reply=reply,
                extracted_entities=entities,
                missing_fields=["customer_name"],
            )
        appt = appointment_agent.find_latest_scheduled_for_lead(db, lead.id)
        if not appt:
            reply = f"{lead.customer_name} ka koi scheduled appointment nahi mila."
            _log_turn(db, payload.session_id, payload.message, lang, intent, entities, "completed", reply)
            return AssistantResponse(status="completed", intent=intent, recognized_language=lang, reply=reply, spoken_reply=reply, extracted_entities=entities)

        token = f"cnf_{uuid.uuid4().hex[:12]}"
        entities["appointment_id"] = appt.id
        entities["customer_name"] = lead.customer_name
        reply = f"{lead.customer_name} ka {appt.appointment_date} ({appt.start_time}) wala appointment cancel kar doon?"
        _log_turn(db, payload.session_id, payload.message, lang, intent, entities, "awaiting_confirmation", reply, token)
        return AssistantResponse(
            status="awaiting_confirmation",
            intent=intent,
            recognized_language=lang,
            reply=reply,
            spoken_reply=reply,
            requires_confirmation=True,
            confirmation_token=token,
            extracted_entities=entities,
        )

    # --- 7. CREATE_REMINDER ---
    if intent == "CREATE_REMINDER":
        lead = lead_agent.find_lead(db, entities.get("customer_name"))
        if not entities.get("date"):
            reply = "Reminder kis date ke liye set karun? (e.g., Kal, Parso, ya Saturday)"
            _log_turn(db, payload.session_id, payload.message, lang, intent, entities, "clarification_needed", reply)
            return AssistantResponse(
                status="clarification_needed",
                intent=intent,
                recognized_language=lang,
                reply=reply,
                spoken_reply=reply,
                extracted_entities=entities,
                missing_fields=["date"],
            )

        cname = lead.customer_name if lead else (entities.get("customer_name") or "Customer")
        entities["customer_name"] = cname
        entities["lead_id"] = lead.id if lead else None
        entities["due_time"] = entities.get("time_slot") or "10:30"
        entities["title"] = f"Follow up with {cname}"
        token = f"cnf_{uuid.uuid4().hex[:12]}"
        reply = (
            f"{entities['date_label']} ({entities['date']}) at {entities['due_time']} IST ke liye "
            f"{cname} ka follow-up reminder save kar doon?"
        )
        _log_turn(db, payload.session_id, payload.message, lang, intent, entities, "awaiting_confirmation", reply, token)
        return AssistantResponse(
            status="awaiting_confirmation",
            intent=intent,
            recognized_language=lang,
            reply=reply,
            spoken_reply=reply,
            requires_confirmation=True,
            confirmation_token=token,
            extracted_entities=entities,
        )

    # --- 8. VIEW_FOLLOWUPS ---
    if intent == "VIEW_FOLLOWUPS":
        pending = followup_agent.get_pending(db)
        today_str = today_ist().strftime("%Y-%m-%d")
        overdue = [r for r in pending if r.due_date < today_str]
        today_list = [r for r in pending if r.due_date == today_str]
        upcoming = [r for r in pending if r.due_date > today_str]

        items_summary = ""
        if pending:
            preview_items = "\n".join(
                f"• **{r.customer_name}**: {r.title} (Due: {r.due_date} {r.due_time}, Priority: {r.priority})"
                for r in pending[:5]
            )
            items_summary = f"\n\n**Top Priority Reminders**:\n{preview_items}"

        reply = (
            f"CRM mein kul **{len(pending)}** follow-ups pending hain:\n"
            f"• **{len(overdue)} Overdue** (Immediate action recommended)\n"
            f"• **{len(today_list)} Due Today**\n"
            f"• **{len(upcoming)} Upcoming**"
            f"{items_summary}"
        )
        spoken_reply = (
            f"Aapke kul {len(pending)} follow-ups pending hain: "
            f"{len(overdue)} overdue aur {len(today_list)} aaj ke liye due hain."
        )
        _log_turn(db, payload.session_id, payload.message, lang, intent, entities, "completed", reply)
        return AssistantResponse(
            status="completed",
            intent=intent,
            recognized_language=lang,
            reply=reply,
            spoken_reply=spoken_reply,
            extracted_entities=entities,
            data={
                "total_pending": len(pending),
                "overdue_count": len(overdue),
                "today_count": len(today_list),
                "reminders": [
                    {
                        "id": r.id,
                        "reminder_code": r.reminder_code,
                        "customer_name": r.customer_name,
                        "title": r.title,
                        "due_date": r.due_date,
                        "due_time": r.due_time,
                        "priority": r.priority,
                    }
                    for r in pending[:12]
                ]
            },
        )

    # --- 9. COMPLETE_REMINDER ---
    if intent == "COMPLETE_REMINDER":
        cname = entities.get("customer_name")
        if not cname:
            reply = "Kis customer ka follow-up complete mark karna hai?"
            _log_turn(db, payload.session_id, payload.message, lang, intent, entities, "clarification_needed", reply)
            return AssistantResponse(
                status="clarification_needed",
                intent=intent,
                recognized_language=lang,
                reply=reply,
                spoken_reply=reply,
                extracted_entities=entities,
                missing_fields=["customer_name"],
            )
        rem = followup_agent.find_pending_for_customer(db, cname)
        if not rem:
            reply = f"{cname} ke liye koi pending follow-up reminder nahi mila."
            _log_turn(db, payload.session_id, payload.message, lang, intent, entities, "completed", reply)
            return AssistantResponse(status="completed", intent=intent, recognized_language=lang, reply=reply, spoken_reply=reply, extracted_entities=entities)

        token = f"cnf_{uuid.uuid4().hex[:12]}"
        entities["reminder_id"] = rem.id
        reply = f"Reminder '{rem.title}' (due {rem.due_date}) ko Completed mark kar doon?"
        _log_turn(db, payload.session_id, payload.message, lang, intent, entities, "awaiting_confirmation", reply, token)
        return AssistantResponse(
            status="awaiting_confirmation",
            intent=intent,
            recognized_language=lang,
            reply=reply,
            spoken_reply=reply,
            requires_confirmation=True,
            confirmation_token=token,
            extracted_entities=entities,
        )

    # --- 10. TARGET_STATUS ---
    if intent == "TARGET_STATUS":
        targets_data = sales_agent.get_target_snapshot(db)
        monthly = next((t for t in targets_data["targets"] if t["period_type"] == "Monthly"), None)
        if monthly:
            s = monthly["sales"]
            r = monthly["revenue"]
            reply = (
                f"Monthly target ({monthly['period_label']}): **{s['achieved']} / {s['target']} deals closed** "
                f"({s['completion_pct']}% complete, {s['remaining']} remaining).\n"
                f"• Revenue Achieved: **{format_inr(r['achieved'])} / {format_inr(r['target'])}** ({r['completion_pct']}%)."
            )
            spoken_reply = f"Monthly target: {s['achieved']} out of {s['target']} deals closed. Revenue achieved: {format_inr(r['achieved'])}."
        else:
            reply = "Abhi koi monthly target configured nahi hai."
            spoken_reply = reply
        _log_turn(db, payload.session_id, payload.message, lang, intent, entities, "completed", reply)
        return AssistantResponse(
            status="completed",
            intent=intent,
            recognized_language=lang,
            reply=reply,
            spoken_reply=spoken_reply,
            extracted_entities=entities,
            data=targets_data,
        )

    # --- 10b. CONVERSION_RATE ---
    if intent == "CONVERSION_RATE":
        analytics = analytics_service.get_sales_analytics(db, period="monthly")
        k = analytics["kpis"]
        conv_pct = k["conversion_rate_pct"]
        conversions = k["conversions"]
        total = k["total_leads"]
        site_visits = k["site_visits"]
        rev = format_inr(k["revenue"])

        reply = (
            f"Aapka monthly conversion rate **{conv_pct}%** hai:\n\n"
            f"• **Conversions**: {conversions} closed deal(s) out of {total} total leads\n"
            f"• **Site Visits**: {site_visits} site visits conducted\n"
            f"• **Total Revenue**: {rev}\n"
            f"• **Active Pipeline**: {k['qualified_leads']} qualified leads currently active"
        )
        spoken_reply = (
            f"Aapka monthly conversion rate {conv_pct} percent hai. "
            f"Kul {total} leads mein se {conversions} deals close hui hain, aur revenue {rev} generate hua hai."
        )
        _log_turn(db, payload.session_id, payload.message, lang, intent, entities, "completed", reply)
        return AssistantResponse(
            status="completed",
            intent=intent,
            recognized_language=lang,
            reply=reply,
            spoken_reply=spoken_reply,
            extracted_entities=entities,
            data=analytics,
        )

    # --- 11. SALES_REPORT ---
    if intent == "SALES_REPORT":
        period = entities.get("report_period") or "all"
        if period in ("monthly", "quarterly"):
            analytics = analytics_service.get_sales_analytics(db, period=period)
            k = analytics["kpis"]
            targets_data = sales_agent.get_target_snapshot(db)
            target_row = next((t for t in targets_data["targets"] if t["period_type"].lower() == period), None)
            target_note = (
                f"\n• Monthly Target: {target_row['sales']['achieved']}/{target_row['sales']['target']} deals ({target_row['sales']['completion_pct']}%)."
                if target_row
                else ""
            )
            reply = (
                f"**{period.capitalize()} Conversion Performance**:\n\n"
                f"• Total Leads: {k['total_leads']}\n"
                f"• Site Visits: {k['site_visits']}\n"
                f"• Closed Conversions: {k['conversions']} ({k['conversion_rate_pct']}% conversion rate)\n"
                f"• Revenue: {format_inr(k['revenue'])}{target_note}"
            )
            spoken_reply = f"{period.capitalize()} performance: {k['total_leads']} leads, {k['conversions']} conversions, {k['conversion_rate_pct']}% conversion rate."
            data_out = {**analytics, "period": period, "target": target_row}
        else:
            summary = sales_agent.get_sales_summary(db)
            k = summary["kpis"]
            reply = (
                f"**Business Operations Summary**:\n\n"
                f"• Total Leads: **{k['total_leads']}** ({k['qualified_leads']} qualified)\n"
                f"• Active Properties: **{k['active_properties']}** in inventory\n"
                f"• Site Visits: **{k['site_visits']}** scheduled/completed\n"
                f"• Conversions: **{k['conversions']}** closed ({k['conversion_rate_pct']}% conversion rate)\n"
                f"• Revenue: **{format_inr(k['revenue'])}**\n"
                f"• Pending Follow-ups: **{k['pending_followups']}**"
            )
            spoken_reply = f"Business summary: Total {k['total_leads']} leads, {k['conversions']} closed deals, revenue {format_inr(k['revenue'])}."
            data_out = summary
        _log_turn(db, payload.session_id, payload.message, lang, intent, entities, "completed", reply)
        return AssistantResponse(
            status="completed",
            intent=intent,
            recognized_language=lang,
            reply=reply,
            spoken_reply=spoken_reply,
            extracted_entities=entities,
            data=data_out,
        )

    # --- 12. EXPLAIN_PROPERTY_PRICE ---
    if intent == "EXPLAIN_PROPERTY_PRICE":
        prop = property_agent.explain_property_price(db, payload.message, entities.get("preferred_locality"))
        if not prop:
            reply = "Abhi koi available property explain karne ke liye nahi mili."
            spoken_reply = reply
        else:
            reply = format_property_price_explanation(prop)
            spoken_reply = f"{prop.title} ki price {format_inr(prop.price)} hai for {prop.area_sqft} sq ft."
        _log_turn(db, payload.session_id, payload.message, lang, intent, entities, "completed", reply)
        return AssistantResponse(
            status="completed",
            intent=intent,
            recognized_language=lang,
            reply=reply,
            spoken_reply=spoken_reply,
            extracted_entities=entities,
            data={"property_id": prop.id, "property_title": prop.title} if prop else {},
        )

    # --- 13. REAL_ESTATE_LEARNING ---
    if intent == "REAL_ESTATE_LEARNING":
        ans = mentor_agent.answer_question(db, payload.message, lang)
        reply = ans["reply"]
        spoken_reply = ans.get("spoken") or reply
        module_dict = {
            "id": ans.get("module_id", 1),
            "title": ans.get("title", "Real Estate Concept"),
            "category": ans.get("category", "General"),
            "summary": reply,
            "disclaimer": "Educational demonstration only.",
        }
        data = {
            "title": ans.get("title"),
            "category": ans.get("category"),
            "module": module_dict,
        }
        if ans.get("module_id"):
            data["module_id"] = ans["module_id"]

        _log_turn(db, payload.session_id, payload.message, lang, intent, entities, "completed", reply)
        return AssistantResponse(
            status="completed",
            intent=intent,
            recognized_language=lang,
            reply=reply,
            spoken_reply=spoken_reply,
            extracted_entities=entities,
            data=data,
        )

    # --- 14. CREATE_PROPERTY / UPDATE_PROPERTY / UPDATE_LEAD ---
    if intent == "CREATE_PROPERTY":
        missing = []
        if not entities.get("preferred_locality"):
            missing.append("location")
        if not entities.get("configuration"):
            missing.append("configuration")
        if not entities.get("max_budget"):
            missing.append("price")
        if missing:
            reply = "Property add karne ke liye location, configuration aur price batayein (ya Properties page par form use karein)."
            _log_turn(db, payload.session_id, payload.message, lang, intent, entities, "clarification_needed", reply)
            return AssistantResponse(status="clarification_needed", intent=intent, recognized_language=lang, reply=reply, spoken_reply=reply, extracted_entities=entities, missing_fields=missing)

        token = f"cnf_{uuid.uuid4().hex[:12]}"
        reply = f"{entities['preferred_locality']} mein {entities['configuration']} property ({format_inr(entities['max_budget'])}) inventory mein add kar doon?"
        _log_turn(db, payload.session_id, payload.message, lang, intent, entities, "awaiting_confirmation", reply, token)
        return AssistantResponse(
            status="awaiting_confirmation",
            intent=intent,
            recognized_language=lang,
            reply=reply,
            spoken_reply=reply,
            requires_confirmation=True,
            confirmation_token=token,
            extracted_entities=entities,
        )

    # --- 15. GENERAL_CONVERSATION & DYNAMIC FALLBACK ---
    raw_msg = payload.message.strip()
    lower_msg = raw_msg.lower()
    is_english = "en" in lang.lower() or not any(w in lower_msg for w in ["kya", "hai", "karo", "dikhao", "madad", "chahiye", "kaise", "bol", "mujhe", "mera", "batao"])

    if any(w in lower_msg for w in ["hello", "hi", "hey", "namaste", "good morning", "good afternoon", "good evening", "kaise ho", "how are you"]):
        if is_english:
            reply = (
                "Hello! I am **Apna Ghar Mitra**, your AI voice-first real estate business partner. "
                "I am ready to help you manage leads, search and compare properties, schedule conflict-free site visits, or review your sales targets. How can I assist you right now?"
            )
            spoken_reply = "Hello! I am Apna Ghar Mitra. How can I assist you with your real estate business today?"
        else:
            reply = (
                "Namaste! Main **Apna Ghar Mitra** hoon — aapka voice-first real estate business partner. "
                "Main aapke leads, property matching, site visit schedule, aur sales conversion tracking mein help kar sakta hoon. Aaj aap kya karna chahenge?"
            )
            spoken_reply = "Namaste! Main Apna Ghar Mitra hoon. Aaj aapke real estate business mein kya madad karun?"
    elif any(w in lower_msg for w in ["thank you", "thanks", "dhanyawad", "shukriya"]):
        reply = "You're very welcome! Let me know if you need any other help with your real estate operations." if is_english else "Aapka swagat hai! Real estate business mein koi aur task ya sawaal ho toh zaroor batayein."
        spoken_reply = reply
    elif any(w in lower_msg for w in ["who are you", "what can you do", "aap kaun", "kya kar sakte"]):
        if is_english:
            reply = (
                "I am **Apna Ghar Mitra**, built specifically for solo real estate brokers and channel partners in India.\n\n"
                "Here is what I can do for you:\n"
                "• **Capture and track customer leads** with budget, configuration, and locality tracking.\n"
                "• **Match & compare verified inventory** across Bhubaneswar.\n"
                "• **Schedule conflict-free site visits** and appointments in Asia/Kolkata timezone.\n"
                "• **Track follow-up reminders** so you never miss a client.\n"
                "• **Calculate live conversion analytics** and sales targets.\n"
                "• **Answer real estate questions** (RERA, ATS vs Sale Deed, Carpet Area)."
            )
            spoken_reply = "I am Apna Ghar Mitra, your voice-first real estate business partner. I manage your leads, property matches, site visits, and sales targets."
        else:
            reply = (
                "Main **Apna Ghar Mitra** hoon — real estate consultants ke liye voice-first CRM aur operations partner.\n\n"
                "Main aapke liye yeh sab kar sakta hoon:\n"
                "• Naye customer leads add aur track karna.\n"
                "• Budget aur locality ke anusaar verified properties match aur compare karna.\n"
                "• Conflict-free site visits aur appointments book karna.\n"
                "• Overdue aur today ke follow-up reminders manage karna.\n"
                "• Monthly sales target aur conversion rate report karna.\n"
                "• Real estate legal concepts (RERA, ATS, Sale Deed) explain karna."
            )
            spoken_reply = "Main Apna Ghar Mitra hoon. Main aapke leads, properties, site visits, aur sales reports manage karta hoon."
    else:
        # Contextual natural conversational fallback - never repeat generic static command lists
        if is_english:
            reply = (
                f"I processed your query: *\"{raw_msg}\"*.\n\n"
                "I couldn't locate a matching active lead, appointment, or property record for this specific criteria. "
                "You can specify a customer name (e.g. *Rahul*), a locality (e.g. *Patia*), or a scheduled date (e.g. *tomorrow* or *Saturday*) so I can pull the exact data for you."
            )
            spoken_reply = f"I processed your query: {raw_msg}. Please specify a customer name, locality, or date so I can pull the exact data."
        else:
            reply = (
                f"Aapne poocha: *\"{raw_msg}\"*.\n\n"
                "Is criteria ke anusaar CRM mein koi active lead, appointment ya property match nahi mili. "
                "Aap kisi customer ka naam (jaise *Rahul*), locality (jaise *Patia*), ya date (jaise *kal* ya *Saturday*) bata sakte hain taaki main exact details nikaal sakun."
            )
            spoken_reply = f"Aapka request process kiya: {raw_msg}. Kripya customer ka naam, locality ya date batayein."

    _log_turn(db, payload.session_id, payload.message, lang, intent, entities, "completed", reply)
    return AssistantResponse(
        status="completed",
        intent=intent,
        recognized_language=lang,
        reply=reply,
        spoken_reply=spoken_reply,
        extracted_entities=entities,
    )


def handle_confirmation(db: Session, payload: AssistantConfirmRequest) -> AssistantResponse:
    log = (
        db.query(AssistantLog)
        .filter(AssistantLog.confirmation_token == payload.confirmation_token)
        .first()
    )
    if not log:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Confirmation token not found")

    if log.status != "awaiting_confirmation":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"This action has already been processed (status: {log.status}).",
        )

    entities = dict(log.entities_json or {})
    if payload.override_entities:
        entities.update(payload.override_entities)

    if not payload.approved:
        log.status = "cancelled"
        db.commit()
        return AssistantResponse(
            status="cancelled",
            intent=log.intent,
            recognized_language=log.recognized_language,
            reply="Theek hai, yeh action cancel kar diya gaya hai. Koi database change nahi kiya gaya.",
            spoken_reply="Theek hai, action cancel kar diya gaya hai.",
            extracted_entities=entities,
        )

    # --- Execute approved action through validated domain services ---
    if log.intent == "CREATE_LEAD":
        lead = lead_service.create_lead(
            db,
            LeadCreate(
                customer_name=entities["customer_name"],
                preferred_locality=entities.get("preferred_locality"),
                property_type=entities.get("property_type") or "Apartment",
                configuration=entities.get("configuration"),
                max_budget=entities.get("max_budget"),
                min_budget=int(entities["max_budget"] * 0.8) if entities.get("max_budget") else None,
                transaction_type=entities.get("transaction_type") or "Buy",
                lead_source="Voice Assistant",
                status="Qualified",
                priority="High",
                notes="Created via Apna Ghar Mitra Voice Assistant",
            ),
        )
        log.status = "executed"
        log.action_summary = f"Created lead {lead.lead_code}"
        db.commit()
        reply = (
            f"Done! {lead.customer_name} ({lead.lead_code}) ka lead database mein save ho gaya hai — "
            f"{lead.preferred_locality}, {lead.configuration}, max budget {format_inr(lead.max_budget)}."
        )
        return AssistantResponse(
            status="completed",
            intent=log.intent,
            recognized_language=log.recognized_language,
            reply=reply,
            spoken_reply=reply,
            extracted_entities=entities,
            data={"lead": {"id": lead.id, "lead_code": lead.lead_code, "customer_name": lead.customer_name}},
        )

    if log.intent == "UPDATE_LEAD" and entities.get("existing_lead_id"):
        lead = lead_service.update_lead(
            db,
            entities["existing_lead_id"],
            LeadUpdate(
                preferred_locality=entities.get("preferred_locality"),
                configuration=entities.get("configuration"),
                max_budget=entities.get("max_budget"),
            ),
        )
        log.status = "executed"
        log.action_summary = f"Updated lead {lead.lead_code}"
        db.commit()
        reply = f"Existing lead {lead.customer_name} ({lead.lead_code}) update ho gaya hai."
        return AssistantResponse(
            status="completed",
            intent=log.intent,
            recognized_language=log.recognized_language,
            reply=reply,
            spoken_reply=reply,
            extracted_entities=entities,
            data={"lead": {"id": lead.id, "lead_code": lead.lead_code}},
        )

    if log.intent == "SIMULATE_CALL":
        lead = lead_service.get_lead(db, entities["lead_id"])
        call_ctx = calling_agent.prepare_call_context(lead, entities.get("call_topic"))
        log.status = "executed"
        log.action_summary = f"Authorized call simulation for {lead.lead_code}"
        db.commit()
        reply = f"Simulated call workflow authorized for {lead.customer_name}. Calling interface open kar diya gaya hai."
        return AssistantResponse(
            status="completed",
            intent=log.intent,
            recognized_language=log.recognized_language,
            reply=reply,
            spoken_reply=reply,
            extracted_entities=entities,
            data={"open_call_simulator": True, "call_context": call_ctx},
        )

    if log.intent == "SCHEDULE_APPOINTMENT":
        chosen_slot = payload.selected_slot or entities.get("selected_slot") or "11:00"
        lead_obj = lead_service.get_lead(db, entities["lead_id"])
        appt = appointment_service.create_appointment(
            db,
            AppointmentCreate(
                lead_id=entities["lead_id"],
                property_id=entities.get("property_id"),
                appointment_date=entities["date"],
                start_time=chosen_slot,
                meeting_location=entities.get("meeting_location") or "Patia, Bhubaneswar",
                appointment_type="Property Site Visit",
                assigned_agent=lead_obj.assigned_agent,
                notes="Booked via Apna Ghar Mitra Voice Assistant",
            ),
        )
        log.status = "executed"
        log.action_summary = f"Booked appointment {appt.appointment_code}"
        db.commit()
        reply = (
            f"Appointment confirmed! {appt.customer_name} ke liye {appt.appointment_date} at {appt.start_time} IST "
            f"({appt.appointment_code}) site visit book ho gayi hai."
        )
        return AssistantResponse(
            status="completed",
            intent=log.intent,
            recognized_language=log.recognized_language,
            reply=reply,
            spoken_reply=reply,
            extracted_entities=entities,
            data={
                "appointment": {
                    "id": appt.id,
                    "appointment_code": appt.appointment_code,
                    "appointment_date": appt.appointment_date,
                    "start_time": appt.start_time,
                    "customer_name": appt.customer_name,
                    "property_title": appt.property_title,
                }
            },
        )

    if log.intent == "CANCEL_APPOINTMENT":
        appt = appointment_service.update_appointment(
            db,
            entities["appointment_id"],
            AppointmentUpdate(status="Cancelled"),
        )
        log.status = "executed"
        log.action_summary = f"Cancelled {appt.appointment_code}"
        db.commit()
        reply = f"Appointment {appt.appointment_code} ({appt.customer_name}) cancel kar diya gaya hai."
        return AssistantResponse(status="completed", intent=log.intent, recognized_language=log.recognized_language, reply=reply, spoken_reply=reply, extracted_entities=entities)

    if log.intent == "CREATE_REMINDER":
        rem = reminder_service.create_reminder(
            db,
            ReminderCreate(
                lead_id=entities.get("lead_id"),
                customer_name=entities.get("customer_name"),
                title=entities.get("title") or f"Follow up with {entities.get('customer_name')}",
                description="Scheduled via Apna Ghar Mitra Voice Assistant",
                due_date=entities["date"],
                due_time=entities.get("due_time") or "10:30",
                priority="High",
            ),
        )
        log.status = "executed"
        log.action_summary = f"Created reminder {rem.reminder_code}"
        db.commit()
        reply = (
            f"Reminder saved! {rem.due_date} at {rem.due_time} IST ke liye "
            f"'{rem.title}' ({rem.reminder_code}) set kar diya gaya hai."
        )
        return AssistantResponse(
            status="completed",
            intent=log.intent,
            recognized_language=log.recognized_language,
            reply=reply,
            spoken_reply=reply,
            extracted_entities=entities,
            data={"reminder": {"id": rem.id, "reminder_code": rem.reminder_code, "due_date": rem.due_date}},
        )

    if log.intent == "COMPLETE_REMINDER":
        rem = reminder_service.update_reminder(
            db,
            entities["reminder_id"],
            ReminderUpdate(status="Completed"),
        )
        log.status = "executed"
        log.action_summary = f"Completed reminder {rem.reminder_code}"
        db.commit()
        reply = f"Reminder '{rem.title}' ({rem.reminder_code}) Completed mark ho gaya hai."
        return AssistantResponse(status="completed", intent=log.intent, recognized_language=log.recognized_language, reply=reply, spoken_reply=reply, extracted_entities=entities)

    if log.intent == "CREATE_PROPERTY":
        loc = entities["preferred_locality"]
        cfg = entities["configuration"]
        price = entities["max_budget"]
        prop = property_service.create_property(
            db,
            PropertyCreate(
                title=f"{loc} {cfg} Voice Listing",
                property_type=entities.get("property_type") or "Apartment",
                transaction_type=entities.get("transaction_type") or "Buy",
                configuration=cfg,
                location=loc,
                full_address=f"{loc}, Bhubaneswar (Demo Entry)",
                price=price,
                area_sqft=1150 if cfg == "2BHK" else 1500,
                bedrooms=int(cfg[0]) if cfg[0].isdigit() else 2,
                bathrooms=2,
                description=f"Demo property listing added via voice assistant in {loc}.",
                builder_or_owner="Partner Listing (Demo)",
                contact_details="Demo Desk: +91-90000-00000",
            ),
        )
        log.status = "executed"
        log.action_summary = f"Created property {prop.property_code}"
        db.commit()
        reply = f"Property {prop.title} ({prop.property_code}) inventory mein add ho gayi hai."
        return AssistantResponse(
            status="completed",
            intent=log.intent,
            recognized_language=log.recognized_language,
            reply=reply,
            spoken_reply=reply,
            extracted_entities=entities,
            data={"property": {"id": prop.id, "property_code": prop.property_code}},
        )

    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported confirmation action")
