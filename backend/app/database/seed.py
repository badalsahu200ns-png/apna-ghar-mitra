from datetime import timedelta
import secrets
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.security import hash_password
from app.models.entities import (
    Appointment,
    BuilderProject,
    Consultant,
    Conversion,
    Interaction,
    Lead,
    LearningModule,
    LearningProgress,
    Notification,
    Property,
    Reminder,
    SalesTarget,
    User,
)
from app.utils.formatters import today_ist

CORE_LEARNING_MODULES = [
    (
        "real-estate-basics-rera",
        "What is RERA & Why Buyers Trust Registered Projects?",
        "Real Estate Basics",
        "Understand RERA registration, buyer protections, escrow rules, and how to explain RERA compliance confidently.",
        "The Real Estate (Regulation and Development) Act, 2016 (RERA) brings transparency and accountability to Indian real estate. Projects exceeding 500 sq meters or 8 apartments must register with the state RERA authority (such as ORERA in Odisha) before marketing.\n\nKey benefits for buyers:\n- Mandatory disclosure of carpet area, sanctioned plans, and completion timeline.\n- 70% of buyer funds must be kept in a separate escrow account for project construction.\n- Standardized builder-buyer agreements and structural defect liability for 5 years.",
        "When a buyer asks if GreenView Residency is safe to book, verify its state RERA registration number on the official RERA portal and show the sanctioned plan & quarterly construction updates.",
        "Broker: 'Sir, yeh project RERA registered hai, iska matlab aapka paisa dedicated escrow account mein rehta hai aur delivery timeline legally committed hoti hai. Main aapko registration number aur sanctioned layout dono share karta hoon.'",
        "Under RERA, what percentage of buyer collections must a developer deposit in a separate project escrow account?",
        ["25%", "50%", "70%", "100%"],
        2,
        "RERA mandates 70% of project receivables be placed in a separate escrow account exclusively for land and construction costs.",
        1,
    ),
    (
        "carpet-builtup-super-builtup-area",
        "Carpet Area vs Built-up Area vs Super Built-up Area",
        "Property Terminology",
        "Master the exact difference between carpet, built-up, and super built-up area so you never confuse a buyer on pricing.",
        "One of the most common buyer questions in India is why a 1,150 sq ft apartment feels smaller inside.\n\n1. **Carpet Area**: The net usable floor area inside the apartment walls (excluding external walls, balconies, and common areas). Under RERA, apartments must be sold based on Carpet Area.\n2. **Built-up Area**: Carpet area + thickness of internal/external walls + exclusive balcony/utility area (typically 10–15% more than carpet area).\n3. **Super Built-up Area (Saleable Area)**: Built-up area + proportionate share of common areas like lobby, staircase, lift shaft, and clubhouse (loading factor typically 20–30%).",
        "If a 2BHK in Patia has a Carpet Area of 850 sq ft and a 26% loading factor, its Super Built-up Area is roughly 1,140 sq ft. Always quote both clearly!",
        "Broker: 'Ma'am, RERA ke hisaab se aapka usable Carpet Area 850 sq ft hai — yeh woh jagah hai jahan aap actually furniture aur carpet bichha sakte hain. Lobby, lift aur corridor milakar Super Built-up Area 1,140 sq ft banta hai.'",
        "According to RERA guidelines, which area metric is mandatory for builders to quote in sale agreements?",
        ["Super Built-up Area", "Carpet Area", "Plot Area only", "Loading Area"],
        1,
        "RERA requires pricing and disclosures to be anchored on Carpet Area for transparency.",
        2,
    ),
    (
        "buyer-qualification-framework",
        "How to Qualify a Buyer in 4 Minutes (BANT-L)",
        "Customer Qualification",
        "Ask the right discovery questions around Budget, Authority, Need, Timeline, and Locality without sounding pushy.",
        "Before scheduling multiple site visits, a smart broker qualifies the buyer using the **BANT-L** framework:\n- **B (Budget)**: Total all-inclusive budget (including GST, registration, parking) and home-loan readiness.\n- **A (Authority)**: Who are the family decision makers (spouse, parents)?\n- **N (Need)**: Configuration (2BHK/3BHK), purpose (self-use vs investment), floor/facing preference.\n- **T (Timeline)**: Immediate move-in vs under-construction (6–18 months).\n- **L (Locality)**: Preferred micro-markets and commute anchors (office, school, hospital).",
        "For Rahul looking in Patia with a ₹65 Lakh budget, confirm whether ₹65L is base flat cost or all-inclusive with stamp duty, and whether he needs a home loan.",
        "Broker: 'Rahul ji, aapko best 2BHK shortlist karne ke liye bas 3 chhote sawaal: ₹65 lakh aapka base budget hai ya registration milakar? Shift kab tak karna hai? Aur family mein decision aap aur aapke parents milkar lenge?'",
        "What does the 'T' stand for in the BANT-L buyer qualification framework?",
        ["Taxation", "Timeline", "Title Deed", "Tenancy"],
        1,
        "Timeline tells you whether the buyer needs ready-to-move inventory or can consider under-construction projects.",
        3,
    ),
    (
        "effective-sales-communication",
        "Consultative Sales Communication in Hindi, Hinglish & English",
        "Sales Communication",
        "Build instant trust over the first phone call by mirroring the customer's language and focusing on their goals.",
        "Indian homebuyers buy from advisors they trust, not pushy salespeople. Great communication follows 3 principles:\n1. **Mirror Language & Pace**: If the client speaks Hinglish or Odia, respond comfortably in the same tone.\n2. **Listen 60%, Speak 40%**: Let the buyer share their family needs before pitching features.\n3. **Summarize & Confirm**: Repeat locality, configuration, and budget before promising options.",
        "Instead of reading 10 random listings on a call, shortlist 2–3 exact matches and explain why each fits their daily commute and budget.",
        "Broker: 'Namaste Rahul ji! Aapne Patia mein 2BHK under ₹65 lakh dekha hai. Maine 2 ready options shortlist kiye hain jo KIIT Road aur Infocity se 5 minute door hain. Kya main aapko dono ka quick comparison bhejoon?'",
        "What is the recommended listening-to-speaking ratio during an initial buyer discovery call?",
        ["20% listen / 80% speak", "60% listen / 40% speak", "0% listen / 100% pitch", "10% listen / 90% speak"],
        1,
        "Listening 60% of the time helps uncover real decision criteria like school proximity, Vastu, or loan constraints.",
        4,
    ),
    (
        "handling-discount-requests",
        "How to Handle a Customer Asking for a Heavy Discount",
        "Negotiation Skills",
        "Protect deal margins and build win-win compromises using value framing instead of immediate price cuts.",
        "Almost every Indian property buyer asks for a discount. Never say 'No' bluntly or cut the price immediately.\n\nSteps to handle price negotiation:\n1. **Acknowledge**: Validate that seeking good value is natural.\n2. **Anchor on Value**: Compare price per sq ft with nearby comparable transactions.\n3. **Explore Non-Price Concessions**: Modular kitchen upgrade, waived club charges, flexible payment milestones, or free covered parking.\n4. **Condition Any Discount**: Ask for faster token booking or higher down payment in return.",
        "When a buyer asks for ₹4 Lakh off on a ₹64.5 Lakh flat, demonstrate recent ₹5,400/sq ft comparables and propose requesting a ₹1.5 Lakh builder waiver if token is placed within 7 days.",
        "Broker: 'Sir, aapka budget concern bilkul valid hai. Is lane mein similar 2BHK ₹5,500 per sq ft chal rahe hain aur yeh ₹5,390 par already competitive hai. Agar aap is week booking confirm karte hain, toh main builder se floor-rise ya club charge waiver ke liye baat kar sakta hoon.'",
        "When a buyer demands a price discount, what should a consultant ask for in exchange before approaching the seller/builder?",
        ["Nothing, immediately drop the price", "Commitment such as faster booking token or shorter timeline", "Cancel the deal", "Double the brokerage"],
        1,
        "Conditional concessions keep negotiations serious and protect seller/builder trust.",
        5,
    ),
    (
        "site-visit-preparation-checklist",
        "Site Visit Preparation & Converting Tours into Decisions",
        "Site Visit Preparation",
        "Run smooth, memorable property tours with a 3-step pre-visit, on-site, and post-visit checklist.",
        "A well-prepared site visit doubles your conversion rate:\n- **Pre-Visit (24 hrs before)**: Confirm slot, verify keys/sales office availability, carry floor plan, cost sheet, and nearby landmark notes.\n- **During Visit**: Start with natural light, ventilation, and view; highlight practical storage, parking width, and water/power backup.\n- **Post-Visit (within 2 hrs)**: Ask 'Out of 10, how close is this to what you imagined?' and identify the exact gap before leaving.",
        "Before Saturday's 11:00 AM site visit in Patia, re-confirm with the site executive and check traffic routes so the buyer waits zero minutes.",
        "Broker: 'Rahul ji, Saturday 11:00 AM GreenView Residency visit confirmed hai. Main 10:50 AM par main gate par milunga aur dono 2BHK layouts + exact cost sheet ready rakhunga.'",
        "What is the best time to ask for structured buyer feedback after a site visit?",
        ["3 weeks later", "Right at the end of the visit or within 2 hours", "Never ask for feedback", "Only via legal notice"],
        1,
        "Immediate feedback captures emotional impressions and surfaces objections while details are fresh.",
        6,
    ),
    (
        "objection-handling-playbook",
        "Handling Top 4 Buyer Objections Calmly",
        "Objection Handling",
        "Turn 'Price is too high', 'Location is far', and 'I need time to think' into productive next steps.",
        "Objections usually mean the buyer needs reassurance, not rejection:\n1. **'Price zyada lag raha hai'**: Break cost into monthly EMI difference (e.g., ₹2 Lakh difference ≈ ₹1,700/month EMI).\n2. **'Main road se thoda andar hai'**: Reframe as quieter residential living with lower dust/noise.\n3. **'Family se poochh ke batata hoon'**: Offer a quick 10-minute video tour or second visit with spouse/parents.\n4. **'Possession late hai'**: Share RERA penalty clauses and rental savings vs ready options.",
        "If ₹64.5L feels slightly above ₹62L for a buyer, explain that ₹2.5L over a 20-year home loan adds roughly ₹2,100/month while saving ₹1.5L on semi-furnished interiors.",
        "Broker: 'Samajh sakta hoon sir — ₹2.5 lakh ka farq upfront bada lagta hai, par 20-year loan par yeh mahine ka lagbhag ₹2,100 hota hai, aur ismein modular kitchen + wardrobes already included hain.'",
        "What is the most effective way to respond when a buyer says 'I need to ask my family'?",
        ["Pressure them to pay token immediately", "Offer to share a concise summary or schedule a family visit", "Stop following up", "Argue that they should decide alone"],
        1,
        "Empowering the buyer with clear facts to share with family builds trust and speeds up joint decisions.",
        7,
    ),
    (
        "ethical-closing-techniques",
        "Ethical Closing Techniques Without High-Pressure Tactics",
        "Closing Techniques",
        "Guide ready buyers smoothly from liking a property to reserving it with clarity and zero regret.",
        "Ethical closing is simply helping a convinced buyer take the next logical step:\n- **Summary Close**: Recap every matched requirement (locality, budget, facing, possession).\n- **Choice Close**: 'Would you prefer booking the 3rd-floor east-facing unit or the 5th-floor park-facing unit?'\n- **Timeline Alignment**: Explain valid hold periods, refundable token terms, and exact next paperwork steps.",
        "Never create fake urgency ('someone else is paying cash in 10 minutes' unless genuinely true). Instead, verify real unit availability in your inventory before recommending booking.",
        "Broker: 'Rahul ji, aapne dekha ki GreenView 2BHK mein aapki saari 3 priorities — Patia location, ₹62 lakh budget aur covered parking — fit hoti hain. Agar aapko 3rd floor unit pasand aaya hai, toh kya main builder se 48-hour token hold process samjha doon?'",
        "Which closing approach helps a buyer decide between two verified suitable options?",
        ["Fake urgency bluff", "Alternative / Choice Close", "Refusing to show cost sheet", "Ignoring buyer questions"],
        1,
        "Offering a clear choice between two well-matched units reduces decision paralysis respectfully.",
        8,
    ),
    (
        "agreement-to-sell-sale-deed-stamp-duty",
        "Agreement to Sell vs Sale Deed & Stamp Duty Basics",
        "Documentation Basics",
        "Learn the difference between Agreement to Sell, Sale Deed, Encumbrance Certificate, and Stamp Duty in India.",
        "New real estate consultants frequently confuse these two core documents:\n\n1. **Agreement to Sell (ATS)**: A legally binding promise outlining the terms, price, payment schedule, and possession date under which the property *will* be transferred in the future. No ownership transfers yet.\n2. **Sale Deed (Conveyance Deed)**: The final registered instrument executed upon full payment that actually transfers legal title/ownership from seller to buyer at the Sub-Registrar office.\n3. **Stamp Duty & Registration Fee**: State government taxes paid at registration (varies by state and buyer gender — e.g., Odisha offers stamp duty concessions for female buyers).",
        "When a buyer books a flat with a 10% token, an Agreement to Sell is signed first. Later, once bank loan disbursement completes, the final Sale Deed is registered.",
        "Broker: 'Ma'am, Agreement to Sell ek legal commitment hai jisme price aur payment schedule lock hota hai. Final ownership aapke naam tab transfer hoti hai jab Sub-Registrar office mein Sale Deed register hota hai aur Stamp Duty pay hoti hai.'",
        "Which document actually transfers legal property ownership to the buyer upon registration?",
        ["Agreement to Sell", "Sale Deed", "Brochure", "Booking Receipt"],
        1,
        "The registered Sale Deed transfers legal title, whereas the Agreement to Sell records the terms prior to transfer.",
        9,
    ),
    (
        "crm-followup-discipline",
        "CRM Follow-Up Discipline: Turning Cold Leads into Closures",
        "Customer Relationship Management",
        "Use structured follow-up cadences, call notes, and reminders so no warm lead ever slips through the cracks.",
        "Over 60% of real estate deals happen after the 4th follow-up, yet most individual agents stop after 1 or 2 calls.\n\nBest practices:\n- Log every call outcome and budget update immediately.\n- Never end a call without setting the next follow-up date and value-add reason (e.g., 'I will send floor plan tomorrow at 11 AM').\n- Review overdue reminders every morning at 9:30 AM.",
        "After simulating or completing a call with Rahul, log the outcome ('Site visit requested'), book the Saturday slot, and set a reminder for Friday evening to send Google Maps pin.",
        "Broker: 'Mitra, kal shaam 6 baje Rahul ko Saturday site visit ka location pin bhejne ka reminder set karo.'",
        "Why should every customer interaction end with a scheduled next follow-up?",
        ["To spam the customer daily", "To maintain momentum with a clear purpose and prevent leads from going cold", "To avoid using a calendar", "Because RERA mandates hourly calls"],
        1,
        "Purposeful, scheduled follow-ups keep you organized and respectful of the customer's timeline.",
        10,
    ),
]


def _svg_property_thumb(title: str, locality: str, accent: str = "#13856A") -> str:
    from app.database.seed_full_dataset import svg_thumb
    return svg_thumb(title, locality, accent)


def _wipe_all(db: Session) -> None:
    for model in [
        LearningProgress,
        LearningModule,
        Notification,
        SalesTarget,
        Conversion,
        Interaction,
        Reminder,
        Appointment,
        Property,
        Lead,
        BuilderProject,
        Consultant,
        User,
    ]:
        db.query(model).delete()
    db.commit()


def seed_database(db: Session, force_reset: bool = False, profile: str = "full") -> dict:
    """
    Initialize and seed realistic fictional Bhubaneswar real estate demonstration data.
    Never overwrites existing user records unless force_reset=True is explicitly requested.
    """
    if force_reset:
        _wipe_all(db)

    existing_user = db.query(User).first()
    existing_leads = db.query(Lead).count()
    if (existing_user or existing_leads > 0) and not force_reset:
        return {"seeded": False, "reason": "Database already initialized; preserving existing records"}

    if settings.is_production:
        if settings.INITIAL_ADMIN_USERNAME and settings.INITIAL_ADMIN_PASSWORD:
            admin = User(
                username=settings.INITIAL_ADMIN_USERNAME,
                full_name="Workspace Administrator",
                business_name="Apna Ghar Mitra",
                hashed_password=hash_password(settings.INITIAL_ADMIN_PASSWORD),
                role="admin",
                is_demo=False,
            )
            db.add(admin)
            db.commit()
            return {"seeded": True, "profile": "production_admin_only"}
        return {"seeded": False, "reason": "Synthetic demo seeding is disabled in production."}

    if profile == "full":
        from app.database.seed_full_dataset import seed_full_dataset
        return seed_full_dataset(db)

    # Compact profile preserved for legacy regression tests
    now = today_ist().replace(tzinfo=None)
    today_str = now.strftime("%Y-%m-%d")
    yesterday_str = (now - timedelta(days=1)).strftime("%Y-%m-%d")
    tomorrow_str = (now + timedelta(days=1)).strftime("%Y-%m-%d")
    day_plus_2 = (now + timedelta(days=2)).strftime("%Y-%m-%d")
    day_plus_3 = (now + timedelta(days=3)).strftime("%Y-%m-%d")

    dev_pw = settings.DEMO_USER_PASSWORD or "BAd@2026"
    demo_user = User(
        username="Badalsahu",
        full_name="Badal Sahu",
        business_name="Apna Ghar Mitra",
        phone="+91-98610-00101",
        email="badalsahu@apnagharmitra.com",
        hashed_password=hash_password(dev_pw),
        role="admin",
        preferred_language="hi-IN",
        speech_speed=1.0,
        theme_preference="light",
        notification_preferences={"in_app_reminders": True, "appointment_alerts": True, "voice_feedback": True},
        is_demo=True,
    )
    db.add(demo_user)
    db.flush()

    from app.database.seed_full_dataset import seed_consultants_and_projects
    consultants, _ = seed_consultants_and_projects(db, today_str)

    properties_data = [
        ("PR-2001", "GreenView Residency 2BHK", "Apartment", "Buy", "2BHK", "Patia", "Plot 42, KIIT Road, Patia, Bhubaneswar (Demo Address)", 6200000, 1140, 2, 2, "Semi-Furnished", "1 Covered Car Parking", ["Lift", "24x7 Security", "Power Backup"], "Well-ventilated east-facing 2BHK apartment.", "Kalinga Buildcon (Demo)", "Demo Desk: +91-90000-11001", "Available", 14),
        ("PR-2002", "Utkal Enclave Smart 2BHK", "Apartment", "Buy", "2BHK", "Patia", "Sector B, Nandankanan Road, Patia, Bhubaneswar (Demo Address)", 6450000, 1195, 2, 2, "Semi-Furnished", "1 Covered Car Parking", ["Clubhouse", "Gym", "CCTV"], "Ready-to-move 2BHK flat close to Infocity.", "Utkal Urban Homes (Demo)", "Demo Desk: +91-90000-11002", "Available", 11),
        ("PR-2003", "Maitri Palm 2BHK Corner Flat", "Apartment", "Buy", "2BHK", "Patia", "Lane 6, Big Bazaar Backside, Patia, Bhubaneswar (Demo Address)", 5850000, 1080, 2, 2, "Unfurnished", "1 Stilt Parking", ["Lift", "Power Backup"], "Value-for-money 2BHK apartment in Patia.", "Maitri Estates (Demo)", "Demo Desk: +91-90000-11003", "Available", 9),
        ("PR-2004", "Patia Grandeur Luxury 2BHK", "Apartment", "Buy", "2BHK", "Patia", "Infocity Avenue, Patia, Bhubaneswar (Demo Address)", 7400000, 1320, 2, 2, "Fully Furnished", "1 Covered Basement Parking", ["Swimming Pool", "Gym"], "Premium furnished 2BHK.", "Konark Living (Demo)", "Demo Desk: +91-90000-11004", "Available", 18),
        ("PR-2005", "Sapphire Heights 2BHK (Sold Demo)", "Apartment", "Buy", "2BHK", "Patia", "Square 3, Patia, Bhubaneswar (Demo Address)", 6100000, 1120, 2, 2, "Semi-Furnished", "1 Covered Parking", ["Lift"], "Sold demonstration unit.", "Sapphire Realty (Demo)", "Demo Desk: +91-90000-11005", "Sold", 30),
        ("PR-2006", "Chandrasekharpur Lotus 2BHK", "Apartment", "Buy", "2BHK", "Chandrasekharpur", "District Center, Chandrasekharpur", 6050000, 1105, 2, 2, "Semi-Furnished", "1 Covered Parking", ["Lift"], "Central location.", "Lotus Infra (Demo)", "Demo Desk: +91-90000-11006", "Available", 12),
        ("PR-2007", "Raghunathpur Royal 2BHK", "Apartment", "Buy", "2BHK", "Raghunathpur", "Nandankanan Main Road, Raghunathpur", 5600000, 1090, 2, 2, "Unfurnished", "1 Covered Parking", ["Clubhouse"], "High-growth corridor.", "Royal Habitat (Demo)", "Demo Desk: +91-90000-11007", "Available", 7),
        ("PR-2008", "Khandagiri Crest 3BHK", "Apartment", "Buy", "3BHK", "Khandagiri", "NH-16 Service Lane, Khandagiri", 8800000, 1580, 3, 3, "Semi-Furnished", "1 Covered Car Parking", ["Gym"], "Spacious 3BHK.", "Khandagiri Developers (Demo)", "Demo Desk: +91-90000-11008", "Available", 20),
        ("PR-2009", "Nayapalli Heritage 3BHK", "Apartment", "Buy", "3BHK", "Nayapalli", "IRC Village Road, Nayapalli", 11500000, 1760, 3, 3, "Fully Furnished", "2 Covered Parkings", ["Lift"], "Prime Nayapalli.", "Heritage Shelter (Demo)", "Demo Desk: +91-90000-11009", "Available", 15),
        ("PR-2010", "Saheed Nagar Studio & 1BHK", "Apartment", "Buy", "1BHK", "Saheed Nagar", "Janpath Lane 4, Saheed Nagar", 4100000, 690, 1, 1, "Semi-Furnished", "Two-Wheeler Parking", ["Lift"], "Compact 1BHK flat.", "CityCore Realty (Demo)", "Demo Desk: +91-90000-11010", "Available", 10),
        ("PR-2011", "Tamando Garden Villa 4BHK", "Villa", "Buy", "4BHK", "Tamando", "Gohiria Square, Tamando", 16500000, 2650, 4, 4, "Semi-Furnished", "2 Private Car Parkings", ["Private Lawn"], "Duplex 4BHK villa.", "Subarnarekha Villas (Demo)", "Demo Desk: +91-90000-11011", "Available", 25),
        ("PR-2012", "Hanspal Riverfront 3BHK", "Apartment", "Buy", "3BHK", "Hanspal", "Puri Canal Road, Hanspal", 7900000, 1490, 3, 2, "Unfurnished", "1 Covered Car Parking", ["Jogging Track"], "Serene 3BHK flat.", "Mahanadi Homes (Demo)", "Demo Desk: +91-90000-11012", "Available", 8),
        ("PR-2013", "Sundarpada Serenity Independent House", "Independent House", "Buy", "3BHK", "Sundarpada", "Jatni Road, Sundarpada", 9200000, 1850, 3, 3, "Unfurnished", "2 Car Porch Parking", ["Compound Wall"], "Independent house.", "Pratap Constructions (Demo)", "Demo Desk: +91-90000-11013", "Available", 19),
        ("PR-2014", "Tamando Residential Corner Plot", "Plot", "Buy", "Plot", "Tamando", "BDA Approved Layout, Tamando", 4500000, 1500, 0, 0, "Unfurnished", "Open Plot", ["30ft Road"], "Clear-title plot.", "Odisha Land Bank (Demo)", "Demo Desk: +91-90000-11014", "Available", 22),
        ("PR-2015", "Saheed Nagar Commercial Office Suite", "Commercial", "Buy", "Commercial", "Saheed Nagar", "Bapuji Nagar Link Road", 13500000, 1400, 0, 2, "Fully Furnished", "2 Reserved Bays", ["Central AC"], "Grade-A commercial suite.", "Metro Business Park (Demo)", "Demo Desk: +91-90000-11015", "Available", 16),
        ("PR-2016", "Patia Executive 2BHK Rental", "Rental", "Rent", "2BHK", "Patia", "Infocity Tech Park Road, Patia", 22000, 1150, 2, 2, "Fully Furnished", "1 Covered Parking", ["AC"], "Monthly rental ₹22,000.", "Sahoo Properties (Demo)", "Demo Desk: +91-90000-11016", "Available", 5),
        ("PR-2017", "Chandrasekharpur Compact 1BHK", "Apartment", "Buy", "1BHK", "Chandrasekharpur", "Sailashree Vihar Phase II", 3600000, 640, 1, 1, "Unfurnished", "Bike Parking", ["Lift"], "Affordable 1BHK.", "Sailashree Builders (Demo)", "Demo Desk: +91-90000-11017", "Available", 13),
        ("PR-2018", "Raghunathpur Sky Villa 4BHK", "Villa", "Buy", "4BHK", "Raghunathpur", "Green Valley Enclave", 19500000, 2950, 4, 4, "Semi-Furnished", "2 Covered Garages", ["Clubhouse"], "Luxury villa.", "Ekamra Luxury Living (Demo)", "Demo Desk: +91-90000-11018", "Available", 21),
        ("PR-2019", "Khandagiri Affordable 2BHK", "Apartment", "Buy", "2BHK", "Khandagiri", "Jagamara Road, Khandagiri", 5400000, 1040, 2, 2, "Unfurnished", "1 Stilt Parking", ["Lift"], "Budget-friendly 2BHK.", "Udayagiri Infra (Demo)", "Demo Desk: +91-90000-11019", "Available", 6),
        ("PR-2020", "Hanspal Sunrise Plot", "Plot", "Buy", "Plot", "Hanspal", "Naharkanta Zone, Hanspal", 3800000, 1350, 0, 0, "Unfurnished", "Open Plot", ["Gated Layout"], "East-facing plot.", "Sunrise Realtors (Demo)", "Demo Desk: +91-90000-11020", "Available", 17),
        ("PR-2021", "Nayapalli Cozy 2BHK", "Apartment", "Buy", "2BHK", "Nayapalli", "Behera Sahi, Nayapalli", 6800000, 1180, 2, 2, "Semi-Furnished", "1 Covered Parking", ["Lift"], "Central city connectivity.", "Kalinga City Homes (Demo)", "Demo Desk: +91-90000-11021", "Available", 4),
        ("PR-2022", "Sundarpada Royal 2BHK", "Apartment", "Buy", "2BHK", "Sundarpada", "Ebaranga Road, Sundarpada", 4900000, 1020, 2, 2, "Unfurnished", "1 Covered Parking", ["Clubhouse"], "Clean residential apartment.", "Airport View Realty (Demo)", "Demo Desk: +91-90000-11022", "Reserved", 3),
    ]

    property_objs: list[Property] = []
    for code, title, ptype, tx, cfg, loc, addr, price, area, beds, baths, furn, park, amens, desc, builder, contact, avail, days_ago in properties_data:
        prop = Property(
            property_code=code, title=title, property_type=ptype, transaction_type=tx, configuration=cfg,
            location=loc, full_address=addr, price=price, area_sqft=area,
            carpet_area_sqft=round(area * 0.74), built_up_area_sqft=round(area * 0.88),
            bedrooms=beds, bathrooms=baths, furnishing=furn, parking=park, amenities=amens,
            description=desc, builder_or_owner=builder, contact_details=contact,
            availability_status=avail, listing_date=(now - timedelta(days=days_ago)).strftime("%Y-%m-%d"),
            images=[_svg_property_thumb(title, loc)], is_demo=True,
            data_source="Synthetic Demo Data", verification_status="Synthetic Demo",
            created_at=now - timedelta(days=days_ago), updated_at=now - timedelta(days=max(0, days_ago - 2)),
        )
        db.add(prop)
        property_objs.append(prop)
    db.flush()

    leads_data = [
        ("LD-1001", "Subham Patnaik", "+91-98611-22001", "subham.p@example.com", "English", "Patia", "Apartment", "2BHK", 5500000, 6500000, "Buy", "Self-Use", "Website", "Qualified", "High", tomorrow_str, None, "Looking near KIIT Square.", 12),
        ("LD-1002", "Ananya Das", "+91-98611-22002", "ananya.das@example.com", "Hinglish", "Khandagiri", "Apartment", "3BHK", 7500000, 9200000, "Buy", "Self-Use", "Referral", "Site Visit Scheduled", "High", today_str, None, "Prefers ready-to-move 3BHK.", 10),
        ("LD-1003", "Bikram Rout", "+91-98611-22003", "bikram.r@example.com", "Odia", "Chandrasekharpur", "Apartment", "2BHK", 5000000, 6200000, "Buy", "Self-Use", "Walk-in", "Property Matched", "Medium", tomorrow_str, None, "District Center vicinity.", 9),
        ("LD-1004", "Priya Mohanty", "+91-98611-22004", "priya.m@example.com", "English", "Nayapalli", "Apartment", "3BHK", 9500000, 12000000, "Buy", "Self-Use", "Builder Partner", "Negotiation", "High", today_str, None, "Evaluating Nayapalli Heritage 3BHK.", 15),
        ("LD-1005", "Rajesh Swain", "+91-98611-22005", "rajesh.s@example.com", "Hindi", "Saheed Nagar", "Apartment", "1BHK", 3500000, 4500000, "Buy", "Investment", "Portal", "Converted", "Medium", None, 4100000, "Closed 1BHK deal.", 22),
        ("LD-1006", "Sneha Behera", "+91-98611-22006", "sneha.b@example.com", "Hinglish", "Tamando", "Villa", "4BHK", 14000000, 17500000, "Buy", "Self-Use", "Referral", "Qualified", "High", day_plus_2, None, "Wants gated villa.", 8),
        ("LD-1007", "Debasis Mishra", "+91-98611-22007", "debasis.m@example.com", "Odia", "Hanspal", "Apartment", "3BHK", 7000000, 8200000, "Buy", "Self-Use", "Facebook Ad", "Contacted", "Medium", tomorrow_str, None, "Works in Cuttack.", 6),
        ("LD-1008", "Kavita Tripathy", "+91-98611-22008", "kavita.t@example.com", "Hindi", "Sundarpada", "Independent House", "3BHK", 8500000, 9600000, "Buy", "Self-Use", "Direct", "New", "Medium", today_str, None, "Near airport.", 3),
        ("LD-1009", "Saurav Nayak", "+91-98611-22009", "saurav.n@example.com", "English", "Raghunathpur", "Apartment", "2BHK", 5200000, 6000000, "Buy", "Investment", "Portal", "Converted", "Medium", None, 5600000, "Booked Raghunathpur Royal.", 24),
        ("LD-1010", "Meera Panda", "+91-98611-22010", "meera.p@example.com", "Odia", "Patia", "Rental", "2BHK", 18000, 25000, "Rent", "Self-Use", "Walk-in", "Site Visit Scheduled", "High", today_str, None, "IT consultant relocating.", 5),
        ("LD-1011", "Amitabh Sahoo", "+91-98611-22011", "amitabh.s@example.com", "Hinglish", "Tamando", "Plot", "Plot", 4000000, 5000000, "Buy", "Investment", "Referral", "Property Matched", "Medium", day_plus_2, None, "Checking BDA plots.", 11),
        ("LD-1012", "Neha Agarwal", "+91-98611-22012", "neha.a@example.com", "Hindi", "Saheed Nagar", "Commercial", "Commercial", 11000000, 14500000, "Buy", "Commercial", "Builder Partner", "Qualified", "High", tomorrow_str, None, "Furnished consulting office.", 7),
        ("LD-1013", "Prakash Jena", "+91-98611-22013", "prakash.j@example.com", "Odia", "Khandagiri", "Apartment", "2BHK", 4800000, 5600000, "Buy", "Self-Use", "Portal", "Contacted", "Low", day_plus_3, None, "Asked for loan details.", 14),
        ("LD-1014", "Ritu Sen", "+91-98611-22014", "ritu.s@example.com", "Bengali", "Patia", "Apartment", "2BHK", 6000000, 7500000, "Buy", "Self-Use", "Website", "Negotiation", "High", today_str, None, "Liked Patia Grandeur.", 13),
        ("LD-1015", "Vikram Malhotra", "+91-98611-22015", "vikram.m@example.com", "Hindi", "Raghunathpur", "Villa", "4BHK", 17000000, 20000000, "Buy", "Self-Use", "Referral", "Site Visit Scheduled", "High", tomorrow_str, None, "NRI buyer.", 4),
        ("LD-1016", "Swati Kar", "+91-98611-22016", "swati.k@example.com", "English", "Chandrasekharpur", "Apartment", "1BHK", 3200000, 3900000, "Buy", "Investment", "Direct", "New", "Low", day_plus_2, None, "Compact flat.", 2),
        ("LD-1017", "Manoj Barik", "+91-98611-22017", "manoj.b@example.com", "Odia", "Hanspal", "Plot", "Plot", 3400000, 4200000, "Buy", "Investment", "Facebook Ad", "Lost", "Low", None, None, "Postponed purchase.", 28),
        ("LD-1018", "Pooja Verma", "+91-98611-22018", "pooja.v@example.com", "Hindi", "Nayapalli", "Apartment", "2BHK", 6200000, 7000000, "Buy", "Self-Use", "Portal", "Converted", "High", None, 6800000, "Signed agreement.", 18),
        ("LD-1019", "Arjun Parida", "+91-98611-22019", "arjun.p@example.com", "Hinglish", "Patia", "Apartment", "2BHK", 5500000, 6500000, "Buy", "Self-Use", "Website", "Qualified", "Medium", tomorrow_str, None, "Comparing GreenView.", 5),
        ("LD-1020", "Deepika Samal", "+91-98611-22020", "deepika.s@example.com", "Odia", "Sundarpada", "Apartment", "2BHK", 4500000, 5200000, "Buy", "Self-Use", "Walk-in", "Contacted", "Medium", day_plus_3, None, "First-time homebuyer.", 9),
        ("LD-1021", "Karan Bhoi", "+91-98611-22021", "karan.b@example.com", "English", "Khandagiri", "Apartment", "3BHK", 8000000, 9000000, "Buy", "Self-Use", "Referral", "Converted", "High", None, 8800000, "Converted Khandagiri Crest.", 20),
    ]

    lead_objs: list[Lead] = []
    for code, name, phone, email, lang, loc, ptype, cfg, min_b, max_b, tx, purpose, source, status, prio, next_fu, deal_val, notes, days_ago in leads_data:
        lead = Lead(
            lead_code=code, customer_name=name, phone=phone, email=email, preferred_language=lang,
            preferred_locality=loc, property_type=ptype, configuration=cfg, min_budget=min_b, max_budget=max_b,
            transaction_type=tx, purpose=purpose, lead_source=source, status=status, priority=prio,
            assigned_agent="Badal Sahu", consultant_id=consultants[0].id,
            next_follow_up_date=next_fu, deal_value=deal_val, notes=notes,
            data_source="Synthetic Demo Data", verification_status="Synthetic Demo",
            created_at=now - timedelta(days=days_ago), updated_at=now - timedelta(days=max(0, days_ago - 1)),
        )
        db.add(lead)
        lead_objs.append(lead)
    db.flush()

    for idx, lead in enumerate([l for l in lead_objs if l.status == "Converted"], start=1):
        db.add(
            Conversion(
                conversion_code=f"CV-{idx:03d}",
                lead_id=lead.id,
                consultant_id=consultants[0].id,
                deal_value=lead.deal_value or 5000000,
                booking_date=lead.updated_at.strftime("%Y-%m-%d"),
            )
        )

    def _non_saturday_offset(offset: int) -> str:
        dt = now + timedelta(days=offset)
        if dt.weekday() == 5 and offset > 0:
            dt = dt + timedelta(days=2)
        return dt.strftime("%Y-%m-%d")

    appointments_data = [
        ("AP-3001", lead_objs[1], property_objs[7], _non_saturday_offset(1), "10:00", "11:00", "Khandagiri Crest Site Office", "Property Site Visit", "Scheduled", "Inspect 4th floor."),
        ("AP-3002", lead_objs[9], property_objs[15], today_str, "16:30", "17:30", "Infocity Tech Park Road", "Property Site Visit", "Scheduled", "Rental key check."),
        ("AP-3003", lead_objs[14], property_objs[17], _non_saturday_offset(2), "11:00", "12:00", "Green Valley Enclave", "Property Site Visit", "Scheduled", "Villa tour."),
        ("AP-3004", lead_objs[3], property_objs[8], today_str, "18:00", "19:00", "IRC Village, Nayapalli", "Customer Meeting", "Scheduled", "Negotiation."),
        ("AP-3005", lead_objs[0], property_objs[0], _non_saturday_offset(3), "11:00", "12:00", "GreenView Residency, Patia", "Property Site Visit", "Scheduled", "Compare units."),
        ("AP-3006", lead_objs[11], property_objs[14], _non_saturday_offset(2), "15:00", "16:00", "Saheed Nagar", "Property Consultation", "Scheduled", "ROI check."),
        ("AP-3007", lead_objs[4], property_objs[9], (now - timedelta(days=10)).strftime("%Y-%m-%d"), "11:00", "12:00", "Saheed Nagar", "Property Site Visit", "Completed", "Booked."),
        ("AP-3008", lead_objs[8], property_objs[6], (now - timedelta(days=8)).strftime("%Y-%m-%d"), "15:00", "16:00", "Raghunathpur", "Property Site Visit", "Completed", "Confirmed."),
        ("AP-3009", lead_objs[17], property_objs[20], (now - timedelta(days=5)).strftime("%Y-%m-%d"), "11:00", "12:00", "Nayapalli", "Customer Meeting", "Completed", "Verified."),
        ("AP-3010", lead_objs[20], property_objs[7], (now - timedelta(days=7)).strftime("%Y-%m-%d"), "15:00", "16:00", "Khandagiri", "Builder Meeting", "Completed", "Allotted."),
        ("AP-3011", lead_objs[16], property_objs[19], (now - timedelta(days=12)).strftime("%Y-%m-%d"), "11:00", "12:00", "Hanspal", "Property Site Visit", "Cancelled", "Postponed."),
    ]
    for code, lead, prop, d_str, s_t, e_t, loc, atype, status, notes in appointments_data:
        db.add(Appointment(appointment_code=code, lead_id=lead.id, property_id=prop.id, customer_name=lead.customer_name, property_title=prop.title, appointment_date=d_str, start_time=s_t, end_time=e_t, meeting_location=loc, appointment_type=atype, assigned_agent="Badal Sahu", status=status, notes=notes, data_source="Synthetic Demo Data", verification_status="Synthetic Demo"))

    reminders_data = [
        ("RM-4001", lead_objs[1], "Confirm Ananya Das site visit timing", "Share brochure.", today_str, "11:00", "High", "Pending"),
        ("RM-4002", lead_objs[3], "Prepare negotiation sheet for Priya Mohanty", "Cost sheet.", today_str, "15:30", "High", "Pending"),
        ("RM-4003", lead_objs[7], "Initial discovery call with Kavita Tripathy", "Loan needs.", today_str, "17:00", "Medium", "Pending"),
        ("RM-4004", lead_objs[13], "Follow up with Ritu Sen on token amount", "Token check.", yesterday_str, "16:00", "High", "Pending"),
        ("RM-4005", lead_objs[0], "Share GreenView floor plan with Subham Patnaik", "Layout details.", tomorrow_str, "10:30", "High", "Pending"),
        ("RM-4006", lead_objs[2], "Check Bikram Rout bank pre-approval", "SBI vs HDFC.", tomorrow_str, "12:00", "Medium", "Pending"),
        ("RM-4007", lead_objs[6], "Call Debasis Mishra about Hanspal 3BHK", "Weekend tour.", tomorrow_str, "16:00", "Medium", "Pending"),
        ("RM-4008", lead_objs[5], "Send Tamando Villa RERA registration number", "Amenity check.", day_plus_2, "11:00", "High", "Pending"),
        ("RM-4009", lead_objs[10], "Share BDA plot demarcation map with Amitabh", "Surveyor meet.", day_plus_2, "14:30", "Medium", "Pending"),
        ("RM-4010", lead_objs[12], "Follow up with Prakash Jena on PMAY subsidy", "Carpet area.", day_plus_3, "11:30", "Low", "Pending"),
        ("RM-4011", lead_objs[4], "Collect registration feedback from Rajesh Swain", "Post-sale.", (now - timedelta(days=3)).strftime("%Y-%m-%d"), "11:00", "Low", "Completed"),
        ("RM-4012", lead_objs[8], "Send allotment receipt copy to Saurav Nayak", "Completed.", (now - timedelta(days=2)).strftime("%Y-%m-%d"), "12:00", "Medium", "Completed"),
    ]
    for code, lead, title, desc, d_str, t_str, prio, status in reminders_data:
        db.add(Reminder(reminder_code=code, lead_id=lead.id, customer_name=lead.customer_name, title=title, description=desc, due_date=d_str, due_time=t_str, priority=prio, status=status, data_source="Synthetic Demo Data"))

    interactions_data = [
        (lead_objs[0], "Simulated Call", "Outbound", "Discussed 2BHK options in Patia under ₹65 Lakh", "Interested", 140, "Prefers east-facing.", 6),
        (lead_objs[1], "Simulated Call", "Outbound", "Confirmed site visit for Khandagiri Crest 3BHK", "Site visit requested", 185, "With spouse.", 4),
        (lead_objs[3], "Note", "Internal", "Shared price breakdown for Nayapalli Heritage 3BHK", "Follow-up Scheduled", None, "Asked for discount.", 3),
        (lead_objs[4], "Status Change", "Internal", "Lead converted — Saheed Nagar 1BHK booked", "Converted", None, "ATS drafted.", 10),
        (lead_objs[8], "Status Change", "Internal", "Lead converted — Raghunathpur Royal 2BHK", "Converted", None, "Cheque cleared.", 9),
        (lead_objs[17], "Status Change", "Internal", "Lead converted — Nayapalli Cozy 2BHK", "Converted", None, "Loan sanctioned.", 6),
        (lead_objs[20], "Status Change", "Internal", "Lead converted — Khandagiri Crest 3BHK", "Converted", None, "Allotted.", 7),
    ]
    for lead, itype, direction, summary, outcome, dur, notes, days_ago in interactions_data:
        db.add(Interaction(lead_id=lead.id, interaction_type=itype, direction=direction, summary=summary, outcome=outcome, duration_seconds=dur, notes=notes, created_at=now - timedelta(days=days_ago)))

    month_label = now.strftime("%Y-%m")
    quarter_label = f"{now.year}-Q{(now.month - 1) // 3 + 1}"
    db.add_all([
        SalesTarget(period_type="Monthly", period_label=month_label, sales_target_count=6, revenue_target=40000000, site_visit_target=16, conversion_target_pct=25.0),
        SalesTarget(period_type="Quarterly", period_label=quarter_label, sales_target_count=15, revenue_target=110000000, site_visit_target=45, conversion_target_pct=25.0),
    ])

    db.add_all([
        Notification(title="Today's High-Priority Follow-up", message="Ananya Das site visit confirmation due at 11:00 AM IST.", notification_type="Reminder", is_read=False),
        Notification(title="Demo Environment Ready", message="All listings, customer leads, calls and schedules are fictional demonstration data.", notification_type="System", is_read=False),
    ])

    for slug, title, cat, summary, content, example, script, q, opts, ans_idx, exp, order in CORE_LEARNING_MODULES:
        mod = LearningModule(slug=slug, title=title, category=cat, summary=summary, content_markdown=content, practical_example=example, conversation_script=script, quiz_question=q, quiz_options=opts, quiz_correct_index=ans_idx, quiz_explanation=exp, sort_order=order)
        db.add(mod)
        db.flush()
        if order <= 2:
            db.add(LearningProgress(user_id=demo_user.id, module_id=mod.id, completed=True, quiz_score=100, completed_at=now - timedelta(days=5 - order)))

    db.commit()
    return {"seeded": True, "profile": "compact", "leads": len(lead_objs), "properties": len(property_objs), "appointments": len(appointments_data), "reminders": len(reminders_data), "learning_modules": len(CORE_LEARNING_MODULES)}
