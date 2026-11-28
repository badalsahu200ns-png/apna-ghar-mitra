from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session
from app.models.entities import Appointment, LearningModule, Lead, Property, Reminder
from app.services import (
    analytics_service,
    appointment_service,
    lead_service,
    property_service,
    reminder_service,
)
from app.utils.formatters import format_inr


class LeadManagementAgent:
    def find_lead(self, db: Session, name: Optional[str]) -> Optional[Lead]:
        if not name:
            return None
        return lead_service.find_lead_by_name(db, name)

    def search_leads(self, db: Session, query: Optional[str], locality: Optional[str]) -> List[Lead]:
        return lead_service.list_leads(db, search=query, locality=locality)


class PropertyMatchingAgent:
    def match_for_lead_or_criteria(
        self,
        db: Session,
        lead: Optional[Lead],
        entities: Dict[str, Any],
    ):
        from app.schemas.schemas import PropertyMatchRequest

        req = PropertyMatchRequest(
            lead_id=lead.id if lead else None,
            preferred_locality=entities.get("preferred_locality"),
            configuration=entities.get("configuration"),
            property_type=entities.get("property_type"),
            max_budget=entities.get("max_budget"),
            transaction_type=entities.get("transaction_type") or "Buy",
        )
        return property_service.match_properties(db, req)

    def explain_property_price(self, db: Session, text: str, locality: Optional[str]) -> Optional[Property]:
        lower = text.lower()
        props = db.query(Property).filter(Property.availability_status == "Available").all()
        for p in props:
            if p.title.lower() in lower or p.property_code.lower() in lower:
                return p
        if locality:
            for p in props:
                if p.location.lower() == locality.lower():
                    return p
        return props[0] if props else None


class CallingAgent:
    def prepare_call_context(self, lead: Lead, topic: Optional[str]) -> Dict[str, Any]:
        script = (
            f"Namaste {lead.customer_name} ji, main Aarav bol raha hoon Odisha Homes se. "
            f"Aapke {lead.configuration or 'property'} requirement ({lead.preferred_locality or 'Bhubaneswar'}) "
            f"ke baare mein baat karni thi"
            + (f" — {topic}." if topic else ". Kya aap site visit ke liye Saturday ko free hain?")
        )
        return {
            "lead_id": lead.id,
            "customer_name": lead.customer_name,
            "phone": lead.phone or "+91-98610-DEMO",
            "script": script,
            "demo_notice": "DEMO SIMULATION — NO REAL CALL PLACED",
        }


class AppointmentAgent:
    def check_slots(self, db: Session, date_str: str, agent: str = "Aarav Mohanty"):
        return appointment_service.get_available_slots(db, date_str, agent)

    def find_latest_scheduled_for_lead(self, db: Session, lead_id: int) -> Optional[Appointment]:
        return (
            db.query(Appointment)
            .filter(Appointment.lead_id == lead_id, Appointment.status == "Scheduled")
            .order_by(Appointment.appointment_date.asc())
            .first()
        )


class FollowupAgent:
    def get_pending(self, db: Session) -> List[Reminder]:
        return reminder_service.list_reminders(db, status_filter="Pending")

    def find_pending_for_customer(self, db: Session, customer_name: str) -> Optional[Reminder]:
        return (
            db.query(Reminder)
            .filter(
                Reminder.status == "Pending",
                Reminder.customer_name.ilike(f"%{customer_name}%"),
            )
            .order_by(Reminder.due_date.asc())
            .first()
        )


class SalesIntelligenceAgent:
    def get_target_snapshot(self, db: Session) -> Dict[str, Any]:
        return analytics_service.get_targets(db)

    def get_sales_summary(self, db: Session) -> Dict[str, Any]:
        return analytics_service.get_dashboard_summary(db)


class RealEstateMentorAgent:
    DIRECT_ANSWERS: Dict[str, Dict[str, str]] = {
        "2bhk": {
            "title": "What is a 2BHK?",
            "category": "Property Configurations",
            "en": (
                "**2BHK** stands for **2 Bedrooms, 1 Hall (living/dining room), and 1 Kitchen**.\n\n"
                "• **Typical Layout**: 2 separate bedrooms (usually 1 master bedroom with attached bathroom and 1 guest/children's room), a central living/dining hall, a kitchen, 1 common bathroom, and 1-2 balconies.\n"
                "• **Typical Size in Bhubaneswar/Urban India**: 600 to 850 sq ft usable Carpet Area (900 to 1,250 sq ft Super Built-up Area).\n"
                "• **Suitability**: Most sought-after configuration for nuclear families, young couples, and rental investment due to high liquidity and rental yields (~3-4% p.a.)."
            ),
            "hi": (
                "**2BHK** ka matlab hota hai **2 Bedrooms, 1 Hall (living/dining room), aur 1 Kitchen**.\n\n"
                "• **Layout**: Ismein 2 bedrooms hote hain (1 master bedroom attached bathroom ke sath aur 1 common/kids bedroom), 1 bada hall, kitchen, aur 1-2 balconies.\n"
                "• **Size**: Usable Carpet Area aam taur par 600 se 850 sq ft (Super Built-up 900 se 1,250 sq ft) hota hai.\n"
                "• **Suitability**: Chhoti families aur rental investment ke liye yeh sabse popular aur high-demand option hai."
            ),
        },
        "1bhk": {
            "title": "What is a 1BHK?",
            "category": "Property Configurations",
            "en": (
                "**1BHK** stands for **1 Bedroom, 1 Hall, and 1 Kitchen**.\n"
                "• **Typical Size**: 350 to 500 sq ft usable carpet area.\n"
                "• **Ideal For**: Bachelors, students, young working professionals, and compact budget buyers."
            ),
            "hi": (
                "**1BHK** ka matlab hai **1 Bedroom, 1 Hall, aur 1 Kitchen** (350-500 sq ft carpet area), jo bachelors aur compact budget buyers ke liye best hai."
            ),
        },
        "3bhk": {
            "title": "What is a 3BHK?",
            "category": "Property Configurations",
            "en": (
                "**3BHK** stands for **3 Bedrooms, 1 Hall, and 1 Kitchen**.\n"
                "• **Typical Size**: 900 to 1,400 sq ft usable carpet area (1,300 to 1,900 sq ft Super Built-up Area).\n"
                "• **Ideal For**: Growing families, parents living with couples, or luxury-oriented homebuyers."
            ),
            "hi": (
                "**3BHK** ka matlab **3 Bedrooms, 1 Hall, aur 1 Kitchen** hota hai. Yeh badhi families aur spacious living ke liye ideal hai (carpet area 900-1,400 sq ft)."
            ),
        },
        "agreement_to_sale": {
            "title": "Agreement to Sell, Sale Deed & Stamp Duty",
            "category": "Legal & Documentation",
            "en": (
                "**Agreement to Sale (ATS)**, also called **Agreement to Sell**, is a legally binding preliminary contract executed between the buyer and seller/developer.\n\n"
                "• **Purpose**: It outlines all agreed terms: total property price, payment schedule linked to construction milestones, possession date, specifications, penalty clauses, and conditions to be fulfilled before ownership transfer.\n"
                "• **Legal Status**: It establishes an *equitable interest* and contractual right for the buyer after paying token/advance booking money, but it **does NOT convey legal title** until the final Sale Deed is registered.\n"
                "• **RERA Mandate**: Under RERA, a builder cannot accept more than 10% of property cost without executing and registering a standardized Agreement for Sale."
            ),
            "hi": (
                "**Agreement to Sale (ATS)** ya **Agreement to Sell** ek legally binding preliminary contract hota hai jo buyer aur seller ke beech sign hota hai.\n\n"
                "• **Mukhya Baatein**: Ismein property ki total keemat, payment terms, possession date, specification, aur penalty rules likhe hote hain.\n"
                "• **Kanooni Maayna**: Yeh buyer ko contractual rights deta hai token amount dene ke baad, par **final ownership title transfer nahi karta** jab tak Sale Deed execute na ho jaye.\n"
                "• **RERA Niyam**: Builder 10% se zyada payment lene se pehle ATS register karane ke liye kanoonan baadhya hai."
            ),
        },
        "difference_ats_sale_deed": {
            "title": "Difference between Agreement to Sale and Sale Deed",
            "category": "Legal & Documentation",
            "en": (
                "**Difference between Agreement to Sale (ATS) and Sale Deed (Conveyance Deed)**:\n\n"
                "1. **Nature of Contract**:\n"
                "   • *Agreement to Sale*: A promise to transfer property in the future subject to conditions (financing, construction completion, NOCs).\n"
                "   • *Sale Deed*: The final, actual conveyance executing immediate transfer of property ownership.\n\n"
                "2. **Ownership Title**:\n"
                "   • *ATS*: Creates an equitable right and contractual obligation; title remains with seller.\n"
                "   • *Sale Deed*: Complete legal title, ownership, and possession rights permanently pass to buyer.\n\n"
                "3. **Registration & Stamp Duty**:\n"
                "   • *ATS*: Nominal or fixed stamp duty depending on state RERA provisions.\n"
                "   • *Sale Deed*: Mandatory registration under the Registration Act 1908 with full state stamp duty (approx 5-7%) and 1-2% registration charges.\n\n"
                "4. **Execution Timing**:\n"
                "   • *ATS*: Executed at booking/advance payment stage.\n"
                "   • *Sale Deed*: Executed at final possession upon receiving 100% payment and occupancy certificate (OC)."
            ),
            "hi": (
                "**Agreement to Sale (ATS) aur Sale Deed mein mukhya antar**:\n\n"
                "1. **Kanooni Swaroop**:\n"
                "   • *ATS*: Bhavishya mein property transfer karne ka conditional agreement (promise to sell) hai.\n"
                "   • *Sale Deed*: Vartaman mein complete ownership transfer karne ka final conveyance document (Vikray Patra) hai.\n\n"
                "2. **Ownership (Malikana Haq)**:\n"
                "   • *ATS*: Malikana haq transfer nahi hota, sirf khareedne ka contractual haq banta hai.\n"
                "   • *Sale Deed*: Property ka complete legal title aur malikana haq buyer ke naam par officially transfer ho jata hai.\n\n"
                "3. **Registration & Stamp Duty**:\n"
                "   • *ATS*: Booking ke samay execute hota hai nominal stamp duty par.\n"
                "   • *Sale Deed*: Sub-Registrar office mein full state stamp duty (lagbhag 5-7%) aur registration fee bhar kar register karwana mandatory hai.\n\n"
                "4. **Samay (Timing)**:\n"
                "   • *ATS* booking/advance ke samay banta hai; *Sale Deed* full payment aur possession ke samay execute hoti hai."
            ),
        },
        "sale_deed": {
            "title": "What is a Sale Deed?",
            "category": "Legal & Documentation",
            "en": (
                "A **Sale Deed** (also known as Conveyance Deed or Vikray Patra) is the primary legal document that officially transfers ownership rights of a property from the seller to the buyer.\n\n"
                "• It must be executed on non-judicial stamp paper of appropriate value.\n"
                "• It is compulsorily registered under Section 17 of the Registration Act 1908 in the presence of two witnesses at the local Sub-Registrar's Office.\n"
                "• It contains full property chain of title, encumbrance-free warranty, boundary descriptions, and consideration proof."
            ),
            "hi": (
                "**Sale Deed (Vikray Patra)** wah mukhya legal dastavez hai jisse property ka malikana haq official roop se seller se buyer ko transfer hota hai. Ise Sub-Registrar office mein stamp duty dekar register karwana zaroori hai."
            ),
        },
        "carpet_area": {
            "title": "Carpet Area vs Built-Up vs Super Built-Up",
            "category": "Measurement Standards",
            "en": (
                "**Carpet Area vs Built-up Area vs Super Built-up Area**:\n\n"
                "• **Carpet Area**: Actual net usable floor area inside internal walls (where you can lay a carpet), including internal partitions but excluding external walls, balcony, and terrace. Under RERA, all properties must be sold strictly on RERA Carpet Area.\n"
                "• **Built-up Area**: Carpet area + thickness of inner/outer walls + attached balconies (approx 10-15% more than carpet area).\n"
                "• **Super Built-up Area**: Built-up area + proportionate share of common areas like lobby, lifts, stairs, clubhouse, and corridors (approx 20-35% more than carpet area)."
            ),
            "hi": (
                "**Carpet Area, Built-up aur Super Built-up mein antar**:\n\n"
                "• **Carpet Area**: Diwaron ke andar ka net usable space jahan carpet bichhaya ja sake. RERA ke niyam ke anusaar property strictly carpet area par hi quote honi chahiye.\n"
                "• **Built-up Area**: Carpet area + diwaron ki motaai + balconies (lagbhag 10-15% zyada).\n"
                "• **Super Built-up Area**: Built-up area + common areas (lift, lobby, stairs, clubhouse) ka hissa (lagbhag 20-35% zyada)."
            ),
        },
        "rera": {
            "title": "What is RERA?",
            "category": "Regulatory & Compliance",
            "en": (
                "**RERA (Real Estate Regulatory Authority)** was enacted under the Real Estate (Regulation and Development) Act 2016 to protect homebuyer interests, ensure transparency, and establish fast-track dispute adjudication.\n\n"
                "• **Key Protections**: Mandatory project registration, 70% customer funds kept in dedicated escrow account, sale strictly on carpet area, 5-year structural defect warranty by builder, and heavy penalties for possession delays."
            ),
            "hi": (
                "**RERA (Real Estate Regulatory Authority)** homebuyers ke hiton ki raksha aur real estate sector mein transparency lane ke liye banaya gaya kanoon hai. Iske tehat project registration mandatory hai, 70% funds escrow account mein rakhna zaroori hai, aur builder ko 5 saal tak structural defects repair karne padte hain."
            ),
        },
    }

    def answer_question(self, db: Session, query: str, language: str = "hi-IN") -> Dict[str, Any]:
        lower = query.lower()
        is_english = "en" in language.lower() or not any(w in lower for w in ["kya", "hai", "hota", "samjhao", "batao", "antar", "mein"])

        # Check direct knowledge base first
        if "difference" in lower and any(k in lower for k in ["agreement", "ats", "sale deed", "deed"]):
            item = self.DIRECT_ANSWERS["difference_ats_sale_deed"]
            text = item["en"] if is_english else item["hi"]
            return {"title": item["title"], "category": item["category"], "reply": text, "spoken": text.split("\n\n")[0]}

        if any(k in lower for k in ["agreement to sale", "agreement to sell", " ats ", "what is ats", "agreement kya"]):
            item = self.DIRECT_ANSWERS["agreement_to_sale"]
            text = item["en"] if is_english else item["hi"]
            return {"title": item["title"], "category": item["category"], "reply": text, "spoken": text.split("\n\n")[0]}

        if any(k in lower for k in ["sale deed", "conveyance deed", "vikray patra"]):
            item = self.DIRECT_ANSWERS["sale_deed"]
            text = item["en"] if is_english else item["hi"]
            return {"title": item["title"], "category": item["category"], "reply": text, "spoken": text.split("\n\n")[0]}

        if "2bhk" in lower:
            item = self.DIRECT_ANSWERS["2bhk"]
            text = item["en"] if is_english else item["hi"]
            return {"title": item["title"], "category": item["category"], "reply": text, "spoken": text.split("\n\n")[0]}

        if "1bhk" in lower:
            item = self.DIRECT_ANSWERS["1bhk"]
            text = item["en"] if is_english else item["hi"]
            return {"title": item["title"], "category": item["category"], "reply": text, "spoken": text.split("\n\n")[0]}

        if "3bhk" in lower:
            item = self.DIRECT_ANSWERS["3bhk"]
            text = item["en"] if is_english else item["hi"]
            return {"title": item["title"], "category": item["category"], "reply": text, "spoken": text.split("\n\n")[0]}

        if any(k in lower for k in ["carpet area", "super built", "built-up", "built up"]):
            item = self.DIRECT_ANSWERS["carpet_area"]
            text = item["en"] if is_english else item["hi"]
            return {"title": item["title"], "category": item["category"], "reply": text, "spoken": text.split("\n\n")[0]}

        if any(k in lower for k in ["rera", "orera"]):
            item = self.DIRECT_ANSWERS["rera"]
            text = item["en"] if is_english else item["hi"]
            return {"title": item["title"], "category": item["category"], "reply": text, "spoken": text.split("\n\n")[0]}

        # Fall back to database LearningModule
        mod = self.lookup_topic(db, query)
        if mod:
            reply_text = (
                f"**{mod.title}** ({mod.category}): {mod.summary}\n\n"
                f"• **Practical Application**: {mod.practical_example}\n\n"
                f"*Disclaimer*: {mod.disclaimer}"
            )
            return {
                "title": mod.title,
                "category": mod.category,
                "reply": reply_text,
                "spoken": mod.summary,
                "module_id": mod.id,
            }

        fallback_text = (
            "Yeh ek mahatvapurna real estate concept hai. Real estate transactions mein legal documentation (Agreement to Sale, Sale Deed, RERA registration, Encumbrance Certificate) aur property measurement (RERA Carpet Area) ka dhyan rakhna buyer aur consultant dono ke liye anivarya hai."
            if not is_english
            else "This is an important real estate concept. In real estate transactions, legal documentation (Agreement to Sale, Sale Deed, RERA compliance) and accurate measurement standards (RERA Carpet Area) are critical for both buyers and consultants."
        )
        return {"title": "Real Estate Advisory", "category": "Consulting Best Practices", "reply": fallback_text, "spoken": fallback_text}

    def lookup_topic(self, db: Session, query: str) -> Optional[LearningModule]:
        lower = query.lower()
        modules = db.query(LearningModule).order_by(LearningModule.sort_order.asc()).all()
        keyword_map = [
            (["agreement to sell", "agreement to sale", "sale deed", "stamp duty", "ats"], "agreement-to-sell-sale-deed-stamp-duty"),
            (["carpet", "super built", "built-up", "built up"], "carpet-builtup-super-builtup-area"),
            (["rera", "orera"], "real-estate-basics-rera"),
            (["qualify", "bant"], "buyer-qualification-framework"),
            (["discount", "negotiate", "negotiation"], "handling-discount-requests"),
            (["site visit", "tour"], "site-visit-preparation-checklist"),
            (["objection"], "objection-handling-playbook"),
            (["close", "closing", "token"], "ethical-closing-techniques"),
            (["follow-up", "followup", "crm"], "crm-followup-discipline"),
            (["communication", "speak", "call script"], "effective-sales-communication"),
        ]
        for keys, slug in keyword_map:
            if any(k in lower for k in keys):
                for m in modules:
                    if m.slug == slug:
                        return m
        # Fallback substring search
        for m in modules:
            if any(w in m.title.lower() or w in m.summary.lower() for w in lower.split() if len(w) > 3):
                return m
        return modules[0] if modules else None


def format_property_price_explanation(prop: Property) -> str:
    per_sqft = round(prop.price / prop.area_sqft) if prop.area_sqft else 0
    approx_carpet = round(prop.area_sqft * 0.74)
    approx_stamp_duty = round(prop.price * 0.05)
    return (
        f"{prop.title} ({prop.configuration} in {prop.location}) ki listed price {format_inr(prop.price)} hai "
        f"for {prop.area_sqft} sq ft Super Built-up Area (~₹{per_sqft:,}/sq ft). "
        f"Ismein approx usable Carpet Area ~{approx_carpet} sq ft hoga (actual RERA carpet area cost sheet mein verify karein). "
        f"Registration ke samay approx 5% stamp duty (~{format_inr(approx_stamp_duty)}) aur registration charges alag honge "
        f"(Odisha mein women buyers ke liye stamp duty concession rules apply ho sakte hain). "
        f"Note: Yeh general sales explanation hai, final tax/legal calculation ke liye official builder cost sheet aur legal advisor dekhein."
    )
