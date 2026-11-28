from datetime import timedelta
from urllib.parse import quote
from sqlalchemy.orm import Session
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

LOCALITIES = [
    "Patia",
    "Khandagiri",
    "Chandrasekharpur",
    "Nayapalli",
    "Saheed Nagar",
    "Tamando",
    "Hanspal",
    "Sundarpada",
    "Raghunathpur",
]

CONSULTANTS_SEED = [
    ("CN-01", "Aarav Mohanty", "Principal Property Advisor", ["Patia", "Chandrasekharpur", "Raghunathpur"]),
    ("CN-02", "Ipsita Pattnaik", "Senior Residential Consultant", ["Nayapalli", "Saheed Nagar", "Patia"]),
    ("CN-03", "Soumya Ranjan Das", "Builder Channel Specialist", ["Khandagiri", "Tamando", "Sundarpada"]),
    ("CN-04", "Rituparna Sahoo", "NRI & Villa Advisor", ["Raghunathpur", "Tamando", "Patia"]),
    ("CN-05", "Debendra Panda", "Affordable Housing Consultant", ["Sundarpada", "Hanspal", "Khandagiri"]),
    ("CN-06", "Swagatika Mishra", "Commercial & Office Specialist", ["Saheed Nagar", "Nayapalli", "Chandrasekharpur"]),
    ("CN-07", "Chandan Behera", "Plot & Land Advisory", ["Tamando", "Hanspal", "Sundarpada"]),
    ("CN-08", "Monali Tripathy", "First-Time Buyer Coach", ["Patia", "Khandagiri", "Hanspal"]),
    ("CN-09", "Ashutosh Swain", "Rental & Corporate Relocation", ["Patia", "Chandrasekharpur", "Saheed Nagar"]),
    ("CN-10", "Pragyan Rout", "Mid-Segment Apartment Lead", ["Nayapalli", "Chandrasekharpur", "Khandagiri"]),
    ("CN-11", "Biswajit Kar", "Key Accounts Partner", ["Raghunathpur", "Patia", "Nayapalli"]),
    ("CN-12", "Smita Parida", "Customer Experience & Closings", ["Saheed Nagar", "Patia", "Hanspal"]),
]

PROJECTS_SEED = [
    ("BP-01", "Kalinga GreenView Residency", "Kalinga Buildcon (Demo)", "Patia", ["2BHK", "3BHK"], 5800000, "Ready to Move", 14),
    ("BP-02", "Utkal Smart Enclave", "Utkal Urban Homes (Demo)", "Patia", ["2BHK", "3BHK"], 6100000, "Ready to Move", 12),
    ("BP-03", "Maitri Palm Greens", "Maitri Estates (Demo)", "Patia", ["1BHK", "2BHK"], 4400000, "Under Construction (Demo)", 16),
    ("BP-04", "Khandagiri Crest Heights", "Khandagiri Developers (Demo)", "Khandagiri", ["2BHK", "3BHK"], 5300000, "Ready to Move", 18),
    ("BP-05", "Chandrasekharpur Lotus Square", "Lotus Infra (Demo)", "Chandrasekharpur", ["1BHK", "2BHK", "3BHK"], 3600000, "Ready to Move", 15),
    ("BP-06", "Nayapalli Heritage Courtyard", "Heritage Shelter (Demo)", "Nayapalli", ["2BHK", "3BHK"], 6800000, "Ready to Move", 10),
    ("BP-07", "Saheed Nagar Janpath Hub", "CityCore Realty (Demo)", "Saheed Nagar", ["1BHK", "Commercial"], 4100000, "Ready to Move", 12),
    ("BP-08", "Tamando Subarnarekha Enclave", "Subarnarekha Villas (Demo)", "Tamando", ["4BHK", "Plot"], 4500000, "Nearing Possession (Demo)", 20),
    ("BP-09", "Hanspal Mahanadi Riverfront", "Mahanadi Homes (Demo)", "Hanspal", ["2BHK", "3BHK", "Plot"], 3800000, "Under Construction (Demo)", 18),
    ("BP-10", "Raghunathpur Emerald Valley", "Ekamra Luxury Living (Demo)", "Raghunathpur", ["2BHK", "4BHK"], 5600000, "Ready to Move", 14),
]

SCENARIOS = [
    "First-time homebuyer",
    "Family upgrading",
    "IT professional relocating",
    "Plot buyer",
    "Residential property investor",
    "Comparing multiple projects",
    "Postponing purchase",
    "Financing constrained",
]

TIMELINES = [
    "Immediate (0-3 months)",
    "3-6 months",
    "6-12 months",
    "Postponed / Exploring",
]

FIRST_NAMES = [
    "Subham", "Ananya", "Bikram", "Priya", "Rajesh", "Sneha", "Debasis", "Kavita", "Saurav", "Meera",
    "Amitabh", "Neha", "Prakash", "Ritu", "Vikram", "Swati", "Manoj", "Pooja", "Arjun", "Deepika",
    "Karan", "Sonal", "Tushar", "Niharika", "Gaurav", "Pallavi", "Abhishek", "Shreya", "Nitin", "Rashmi",
    "Rohan", "Divya", "Siddharth", "Aditi", "Manish", "Preeti", "Sandeep", "Nandini", "Vivek", "Ipsita",
    "Harish", "Tanvi", "Kunal", "Anjali", "Prateek", "Madhusmita", "Satyajit", "Lopamudra", "Chinmay", "Subhashree",
]

LAST_NAMES = [
    "Patnaik", "Das", "Rout", "Mohanty", "Swain", "Behera", "Mishra", "Tripathy", "Nayak", "Panda",
    "Sahoo", "Agarwal", "Jena", "Sen", "Malhotra", "Kar", "Barik", "Verma", "Parida", "Samal",
    "Bhoi", "Mohapatra", "Panigrahi", "Pattnaik", "Sahu", "Kulkarni", "Chatterjee", "Rao", "Nair", "Bhatia",
]


def svg_thumb(title: str, locality: str, accent: str = "#13856A") -> str:
    safe_title = title.replace("&", "&amp;").replace("<", "&lt;")[:34]
    safe_loc = locality.replace("&", "&amp;").replace("<", "&lt;")
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="640" height="360" viewBox="0 0 640 360">'
        f'<rect width="640" height="360" fill="#F2F6F4"/>'
        f'<rect x="0" y="0" width="640" height="10" fill="{accent}"/>'
        f'<g fill="none" stroke="{accent}" stroke-width="3" opacity="0.85">'
        f'<rect x="240" y="95" width="160" height="125" rx="6" fill="#FFFFFF"/>'
        f'<path d="M225 110 L320 55 L415 110" fill="#E6F3EF"/>'
        f'<rect x="298" y="160" width="44" height="60" rx="3" fill="#D5ECE5"/>'
        f'<rect x="260" y="122" width="28" height="24" rx="2" fill="#E6F3EF"/>'
        f'<rect x="352" y="122" width="28" height="24" rx="2" fill="#E6F3EF"/>'
        f'</g>'
        f'<text x="320" y="266" font-family="Inter, sans-serif" font-size="18" font-weight="600" '
        f'fill="#192B25" text-anchor="middle">{safe_title}</text>'
        f'<text x="320" y="294" font-family="Inter, sans-serif" font-size="14" fill="#68766F" '
        f'text-anchor="middle">{safe_loc}, Bhubaneswar (Synthetic Demo)</text>'
        f'</svg>'
    )
    return f"data:image/svg+xml;utf8,{quote(svg)}"


def seed_consultants_and_projects(db: Session, today_str: str) -> tuple[list[Consultant], list[BuilderProject]]:
    consultants: list[Consultant] = []
    for idx, (code, name, role, locs) in enumerate(CONSULTANTS_SEED, start=1):
        c = Consultant(
            consultant_code=code,
            full_name=name,
            role=role,
            specialization_localities=locs,
            phone_demo=f"+91-98610-{100 + idx:05d}",
            email_demo=f"{name.lower().replace(' ', '.')}@apnagharmitra.example",
            active=True,
            data_source="Synthetic Demo Data",
            verification_status="Synthetic Demo",
            source_name="Apna Ghar Mitra Demo Team",
            source_date=today_str,
        )
        db.add(c)
        consultants.append(c)

    projects: list[BuilderProject] = []
    for code, pname, bname, loc, cfgs, start_p, stage, units in PROJECTS_SEED:
        bp = BuilderProject(
            project_code=code,
            project_name=pname,
            builder_name=bname,
            locality=loc,
            rera_status_note="Synthetic Demo Project — Verify official registration on State RERA portal",
            unit_configurations=cfgs,
            starting_price=start_p,
            completion_stage=stage,
            total_demo_units=units,
            data_source="Synthetic Demo Data",
            verification_status="Synthetic Demo",
            source_name="Apna Ghar Mitra Demo Catalog",
            source_date=today_str,
        )
        db.add(bp)
        projects.append(bp)

    db.flush()
    return consultants, projects


def build_extra_learning_modules() -> list[tuple]:
    return [
        (
            "odisha-stamp-duty-women-rebate",
            "Stamp Duty & Registration Charges Explained (With State Rebates)",
            "Documentation Basics",
            "Estimate registration costs accurately and explain state-level stamp duty concessions for female co-owners.",
            "Stamp duty and registration fees typically add 5% to 7% over the property agreement value in Indian states. Many states, including Odisha, offer reduced stamp duty rates when the Sale Deed is registered in a woman's name or joint names with a female co-buyer.\n\nAlways calculate stamp duty on the higher of the Agreement Value or Government Benchmark Valuation (Circle/Guidance Rate).",
            "For a ₹65 Lakh apartment, factoring ~5%–7% registration cost upfront prevents last-minute cash-flow surprises at the Sub-Registrar office.",
            "Broker: 'Sir, registration ke samay stamp duty aur registration fee benchmark valuation ke hisaab se lagti hai. Agar joint ya female co-applicant registration ho toh state concession rules check kar sakte hain.'",
            "Stamp duty is generally calculated on which value?",
            ["Only token amount", "Higher of Agreement Value or Government Circle/Benchmark Rate", "Brokerage fee", "Society maintenance"],
            1,
            "Sub-Registrar offices compute stamp duty on the higher of agreement value or official benchmark rate.",
            11,
        ),
        (
            "home-loan-ltv-emi-basics",
            "Home Loan LTV Ratio, Down Payment & EMI Planning",
            "Real Estate Basics",
            "Help buyers understand Loan-to-Value (LTV) limits, down-payment planning, and bank processing steps.",
            "Banks and Housing Finance Companies follow RBI Loan-to-Value (LTV) slabs:\n- Loans up to ₹30 Lakh: up to 90% LTV\n- ₹30 Lakh to ₹75 Lakh: up to 80% LTV\n- Above ₹75 Lakh: up to 75% LTV\n\nNote that stamp duty and registration charges are usually not funded in the loan and must be paid from own funds.",
            "On a ₹62 Lakh 2BHK in Patia, an 80% LTV loan covers up to ₹49.6 Lakh, meaning the buyer needs ₹12.4 Lakh down payment plus registration charges.",
            "Broker: 'Rahul ji, ₹62 lakh ke flat par typically 80% tak home loan mil sakta hai, yani lagbhag ₹12.4 lakh down payment aur registration alag se plan karna hoga.'",
            "For a ₹62 Lakh property, what is the typical maximum RBI LTV percentage?",
            ["95%", "80%", "50%", "100%"],
            1,
            "Properties in the ₹30L–₹75L loan bracket generally qualify for up to 80% LTV.",
            12,
        ),
        (
            "cibil-score-preapproval",
            "Why Home Loan Pre-Approval Accelerates Closings",
            "Customer Qualification",
            "Spot financing constraints early and guide buyers toward bank pre-approval before final negotiation.",
            "Many promising site visits stall because the buyer discovers CIBIL score issues or FOIR (Fixed Obligation to Income Ratio) limits after liking a unit. Encouraging a soft pre-approval check saves weeks for both buyer and builder.",
            "When a buyer mentions existing car or personal loans, suggest checking combined EMI capacity (FOIR <= 50% of net monthly income) early.",
            "Broker: 'Sir, site visit ke saath hi agar aap apne bank se pre-approval letter le lein, toh negotiation ke waqt builder se faster discount aur allotment milna aasaan ho jaata hai.'",
            "What does FOIR measure in home loan underwriting?",
            ["Floor-to-open-area ratio", "Existing fixed monthly debt obligations relative to net income", "Fire safety rating", "Registration fee slab"],
            1,
            "FOIR measures how much of a borrower's monthly income already goes toward EMIs and fixed obligations.",
            13,
        ),
        (
            "encumbrance-certificate-title-check",
            "Encumbrance Certificate (EC) & Chain of Title Basics",
            "Documentation Basics",
            "Understand what an Encumbrance Certificate verifies and why buyers and banks demand it.",
            "An Encumbrance Certificate (EC) issued by the Sub-Registrar records registered transactions, mortgages, or legal charges on a property over a specified period (typically 13–30 years).\n\nA 'Nil Encumbrance' certificate indicates no registered mortgage or lien during that period, though buyers should still engage a property advocate for complete legal due diligence.",
            "For resale apartments or residential plots in Tamando/Sundarpada, request the past 13+ years' EC alongside the parent sale deed and tax receipts.",
            "Broker: 'Ma'am, bank loan aur title clarity ke liye Sub-Registrar ka Encumbrance Certificate aur pichhle 13 saal ki chain of documents lawyer se verify karwana zaroori hota hai.'",
            "What does a Nil Encumbrance Certificate indicate?",
            ["The building has no lift", "No registered mortgage or legal charge recorded in the checked period", "Stamp duty is zero", "Property is rent-free"],
            1,
            "An EC shows whether registered mortgages, liens, or transfers exist in Sub-Registrar records.",
            14,
        ),
        (
            "vastu-preferences-indian-homebuyers",
            "Handling Vastu Preferences Respectfully During Shortlisting",
            "Site Visit Preparation",
            "Navigate East/North facing, kitchen placement, and entrance requests accurately without overpromising.",
            "Facing direction (East, North, North-East) is a primary filter for many Indian families. Record exact unit orientation in your CRM and verify the compass direction on the sanctioned floor plan before promising Vastu compliance.",
            "If a buyer strictly wants East-facing, shortlist verified East-facing units like GreenView Residency Unit 302 rather than guessing on-site.",
            "Broker: 'Sir, maine sanctioned floor plan check kar liya hai — yeh 3rd floor unit main entrance se East-facing hai aur balcony North-East ki taraf khulti hai.'",
            "How should a consultant verify a unit's facing direction?",
            ["Guess based on sunlight", "Check the sanctioned floor plan and site orientation", "Assume all flats are East-facing", "Ignore the question"],
            1,
            "Sanctioned floor plans show the true North arrow and entry orientation.",
            15,
        ),
        (
            "plot-conversion-kisam-bda-norms",
            "Residential Plot Basics: Land Use, Kisam & Layout Approval",
            "Property Terminology",
            "Learn key checkpoints when advising plot buyers in expanding corridors like Tamando and Hanspal.",
            "Buying a residential plot requires checking whether the land is converted for residential/homestead use (Gharabari / residential Kisam in Odisha), whether the layout has development authority approval (e.g., BDA / BMC / ORERA where applicable), and whether road width & drainage demarcation match the map.",
            "Before recommending a plot in Tamando, clearly state whether road width (e.g., 30ft blacktop) and layout approval status are broker-supplied or verified.",
            "Broker: 'Sir, plot dekhte waqt teen cheezein zaroor check karni chahiye — Gharabari residential conversion status, layout approval aur actual road width demarcation.'",
            "Why is residential land-use conversion important before buying a plot for home construction?",
            ["It reduces electricity bills", "It confirms the land is legally permitted for residential building", "It waives registration", "It adds an extra floor automatically"],
            1,
            "Agricultural or non-converted plots cannot legally obtain residential building plan approvals without proper conversion.",
            16,
        ),
        (
            "rera-channel-partner-ethics",
            "RERA Registration & Ethical Channel Partner Disclosures",
            "Customer Relationship Management",
            "Maintain long-term credibility by separating verified facts from illustrative estimates.",
            "Under RERA, real estate agents/channel partners facilitating RERA-registered projects must register with the state RERA authority and avoid misleading advertisements or unverified claims.\n\nBest practice: label illustrative cost estimates clearly, never market sold inventory as available, and share official project brochures.",
            "In Apna Ghar Mitra, every property carries an explicit provenance and verification status so you never accidentally pitch unverified details as guaranteed facts.",
            "Broker: 'Ma'am, yeh cost sheet illustrative estimate hai — final allotment aur RERA schedule hum builder ke official authorized desk se confirm karwayenge.'",
            "Which practice builds lasting RERA-compliant trust with buyers?",
            ["Promising guaranteed appreciation", "Distinguishing illustrative estimates from verified builder documents", "Hiding availability status", "Skipping written terms"],
            1,
            "Transparent disclosures protect both buyers and consultants under RERA.",
            17,
        ),
        (
            "rental-yield-investment-roi",
            "Calculating Gross Rental Yield for Investor Buyers",
            "Sales Communication",
            "Explain rental yield and tenant demand near IT & educational hubs like Patia and Chandrasekharpur.",
            "Investors compare properties using Gross Rental Yield:\n`Annual Rent / Property Purchase Price × 100`.\n\nIn Indian residential markets, gross rental yields often range around 2.5% to 4%, complemented by long-term capital appreciation near infrastructure corridors.",
            "A ₹41 Lakh 1BHK in Saheed Nagar renting at ₹13,500/month yields ₹1,62,000/year (~3.95% gross yield).",
            "Broker: 'Sir, ₹41 lakh ke 1BHK par ₹13,500 monthly rent se lagbhag 3.9% gross rental yield banti hai, plus central location liquidity strong rehti hai.'",
            "If a ₹40 Lakh flat earns ₹1,60,000 in annual rent, what is its gross rental yield?",
            ["2.0%", "4.0%", "8.0%", "10.0%"],
            1,
            "₹1,60,000 / ₹40,00,000 × 100 = 4.0% gross annual rental yield.",
            18,
        ),
        (
            "nri-homebuyer-checklist",
            "Assisting NRI Homebuyers: POA, NRE/NRO & Video Tours",
            "Customer Qualification",
            "Support overseas Indian buyers evaluating Bhubaneswar villas and apartments smoothly.",
            "NRI buyers typically evaluate projects remotely first and visit during short India trips. Key points to coordinate:\n- NRE / NRO bank account routing for payments\n- Registered Power of Attorney (POA) if a family member executes documents\n- Live unedited video walkthroughs showing approach roads and surroundings.",
            "For an NRI buyer evaluating a Raghunathpur villa, organize a crisp weekend itinerary with RERA docs, floor plans, and bank NRI desk contacts ready.",
            "Broker: 'Sir, aapke weekend Bhubaneswar visit se pehle main project walkthrough video aur NRI home-loan checklist share kar deta hoon.'",
            "Which account types are commonly used by NRIs for Indian property payments?",
            ["Only cash", "NRE / NRO banking channels", "Cryptocurrency", "Travelers cheques only"],
            1,
            "NRI property transactions must route through compliant banking channels such as NRE/NRO accounts.",
            19,
        ),
        (
            "plc-floor-rise-all-in-cost",
            "Decoding Base Price vs PLC, Floor-Rise & All-In Cost",
            "Objection Handling",
            "Prevent last-minute sticker shock by presenting transparent all-inclusive cost sheets.",
            "A flat's advertised base price is only part of the final cost. Builders often add:\n- Preferential Location Charges (PLC) for park/corner/main-road facing\n- Floor-Rise Charges above certain floors\n- Covered Car Parking, Clubhouse, Electricity/Water infrastructure, GST (on under-construction units), and Corpus Fund.",
            "Always prepare an 'All-In Cost Estimate' comparing two shortlisted 2BHK flats apples-to-apples before asking the buyer to decide.",
            "Broker: 'Ma'am, base price ₹58.5 lakh hai, aur parking + GST + registration milakar total all-in cost lagbhag ₹64.2 lakh aati hai — dono units ka exact break-up saamne rakhte hain.'",
            "Why should brokers present an all-in cost sheet early?",
            ["To confuse the buyer", "To ensure budget alignment and prevent late-stage dropouts", "To avoid showing floor plans", "To skip bank approval"],
            1,
            "All-in cost clarity prevents deals from collapsing at the booking table.",
            20,
        ),
    ]


def seed_full_dataset(db: Session) -> dict:
    """Seed the rich 100-lead, 60-property, 40-appointment, 75-reminder, 150-interaction synthetic Bhubaneswar dataset."""
    now = today_ist().replace(tzinfo=None)
    today_str = now.strftime("%Y-%m-%d")

    import secrets
    from app.core.config import settings
    from app.core.security import hash_password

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
        notification_preferences={
            "in_app_reminders": True,
            "appointment_alerts": True,
            "voice_feedback": True,
        },
        is_demo=True,
    )
    db.add(demo_user)
    db.flush()

    consultants, projects = seed_consultants_and_projects(db, today_str)
    projects_by_loc: dict[str, list[BuilderProject]] = {}
    for bp in projects:
        projects_by_loc.setdefault(bp.locality, []).append(bp)

    # --- 60 Property Listings (PR-2001 .. PR-2060) ---
    # First 3 Patia 2BHK <= 65L are preserved for E2E Rahul matching consistency!
    core_properties = [
        ("PR-2001", "GreenView Residency 2BHK", "Kalinga GreenView Residency", "Apartment", "Buy", "2BHK", "Patia", "Plot 42, KIIT Road, Patia, Bhubaneswar (Synthetic Demo)", 6200000, 845, 1020, 1140, 2, 2, "Semi-Furnished", "East", "1 Covered Car Parking", ["Lift", "24x7 Security", "Power Backup", "Children's Play Area"], "Available", 14),
        ("PR-2002", "Utkal Enclave Smart 2BHK", "Utkal Smart Enclave", "Apartment", "Buy", "2BHK", "Patia", "Sector B, Nandankanan Road, Patia, Bhubaneswar (Synthetic Demo)", 6450000, 880, 1065, 1195, 2, 2, "Semi-Furnished", "North-East", "1 Covered Car Parking", ["Clubhouse", "Gym", "CCTV", "Intercom"], "Available", 11),
        ("PR-2003", "Maitri Palm 2BHK Corner Flat", "Maitri Palm Greens", "Apartment", "Buy", "2BHK", "Patia", "Lane 6, Big Bazaar Backside, Patia, Bhubaneswar (Synthetic Demo)", 5850000, 800, 965, 1080, 2, 2, "Unfurnished", "East", "1 Stilt Parking", ["Lift", "Power Backup", "Gated Community"], "Available", 9),
        ("PR-2004", "Patia Grandeur Luxury 2BHK", "Kalinga GreenView Residency", "Apartment", "Buy", "2BHK", "Patia", "Infocity Avenue, Patia, Bhubaneswar (Synthetic Demo)", 7400000, 980, 1185, 1320, 2, 2, "Fully Furnished", "North", "1 Covered Basement Parking", ["Swimming Pool", "Gym", "Clubhouse", "EV Charging"], "Available", 18),
        ("PR-2005", "Sapphire Heights 2BHK (Sold Demo)", "Utkal Smart Enclave", "Apartment", "Buy", "2BHK", "Patia", "Square 3, Patia, Bhubaneswar (Synthetic Demo)", 6100000, 830, 1005, 1120, 2, 2, "Semi-Furnished", "East", "1 Covered Parking", ["Lift", "Security"], "Sold", 30),
    ]

    facings = ["East", "North", "North-East", "West", "South"]
    furnishings = ["Unfurnished", "Semi-Furnished", "Fully Furnished"]
    parkings = ["1 Covered Car Parking", "1 Stilt Parking", "2 Covered Parkings", "Open Visitor + 1 Reserved"]
    amenities_pool = [
        ["Lift", "24x7 Security", "Power Backup", "Intercom"],
        ["Clubhouse", "Gym", "Park Facing", "Rainwater Harvesting"],
        ["Gated Community", "Children's Play Area", "CCTV", "Solar Lighting"],
        ["Swimming Pool", "Jogging Track", "DG Backup", "EV Charging"],
    ]

    property_objs: list[Property] = []
    for (
        code, title, proj_name, ptype, tx, cfg, loc, addr, price, carpet, built, area,
        beds, baths, furn, facing, park, amens, avail, days_ago
    ) in core_properties:
        bp = next((b for b in projects if b.project_name == proj_name), projects[0])
        prop = Property(
            property_code=code,
            title=title,
            project_id=bp.id,
            project_name=bp.project_name,
            property_type=ptype,
            transaction_type=tx,
            configuration=cfg,
            location=loc,
            full_address=addr,
            price=price,
            price_note="Illustrative Demo Price",
            area_sqft=area,
            carpet_area_sqft=carpet,
            built_up_area_sqft=built,
            bedrooms=beds,
            bathrooms=baths,
            furnishing=furn,
            facing=facing,
            parking=park,
            amenities=amens,
            description=f"{title} in {loc}. Synthetic demonstration property record with illustrative pricing.",
            builder_or_owner=bp.builder_name,
            contact_details=f"Demo Desk: +91-90000-{11000 + len(property_objs) + 1}",
            availability_status=avail,
            listing_date=(now - timedelta(days=days_ago)).strftime("%Y-%m-%d"),
            images=[svg_thumb(title, loc)],
            is_demo=True,
            data_source="Synthetic Demo Data",
            verification_status="Synthetic Demo",
            source_name="Apna Ghar Mitra Demo Catalog",
            source_date=(now - timedelta(days=days_ago)).strftime("%Y-%m-%d"),
            created_at=now - timedelta(days=days_ago),
            updated_at=now - timedelta(days=max(0, days_ago - 2)),
        )
        db.add(prop)
        property_objs.append(prop)

    # Generate remaining 55 diverse properties (PR-2006 .. PR-2060)
    # Keep Patia 2BHK <= 65L strictly to the 3 exact matches above so E2E Rahul test expectations remain clean;
    # other Patia properties are 3BHK, 1BHK, Rental, or 2BHK > 68L!
    type_configs = [
        ("Apartment", "Buy", "3BHK", 3, 3, 1520, 8200000),
        ("Apartment", "Buy", "1BHK", 1, 1, 680, 3850000),
        ("Apartment", "Buy", "2BHK", 2, 2, 1140, 5650000),
        ("Villa", "Buy", "4BHK", 4, 4, 2750, 17500000),
        ("Independent House", "Buy", "3BHK", 3, 3, 1850, 9400000),
        ("Plot", "Buy", "Plot", 0, 0, 1500, 4400000),
        ("Commercial", "Buy", "Commercial", 0, 2, 1350, 12800000),
        ("Rental", "Rent", "2BHK", 2, 2, 1120, 22000),
        ("Rental", "Rent", "3BHK", 3, 2, 1480, 31000),
    ]
    avail_cycle = ["Available", "Available", "Available", "Available", "Reserved", "Available", "Sold", "Available", "Available", "Unavailable"]

    for i in range(6, 61):
        loc = LOCALITIES[(i - 1) % len(LOCALITIES)]
        ptype, tx, cfg, beds, baths, base_area, base_price = type_configs[(i - 6) % len(type_configs)]

        # Ensure no extra Patia 2BHK <= 65L Buy unit sneaks in
        if loc == "Patia" and tx == "Buy" and cfg == "2BHK":
            cfg = "3BHK"
            beds, baths, base_area, base_price = 3, 3, 1560, 8600000

        price_delta = ((i * 175000) % 1400000) - 300000
        if tx == "Rent":
            price = base_price + ((i * 1500) % 7500)
        else:
            price = max(3200000, base_price + price_delta)

        area = base_area + ((i * 35) % 180)
        carpet = round(area * 0.74) if ptype != "Plot" else area
        built = round(area * 0.88) if ptype != "Plot" else area
        bp = (projects_by_loc.get(loc) or projects)[0]
        avail = avail_cycle[i % len(avail_cycle)]
        if avail == "Sold" and tx == "Rent":
            avail = "Rented"
        days_ago = (i % 38) + 2
        title = f"{bp.project_name.split()[0]} {loc} {cfg} #{i:02d}"

        prop = Property(
            property_code=f"PR-{2000 + i}",
            title=title,
            project_id=bp.id,
            project_name=bp.project_name,
            property_type=ptype,
            transaction_type=tx,
            configuration=cfg,
            location=loc,
            full_address=f"Sector {(i % 7) + 1}, {loc}, Bhubaneswar (Synthetic Demo Address)",
            price=price,
            price_note="Illustrative Demo Price",
            area_sqft=area,
            carpet_area_sqft=carpet,
            built_up_area_sqft=built,
            bedrooms=beds,
            bathrooms=baths,
            furnishing="Unfurnished" if ptype == "Plot" else furnishings[i % len(furnishings)],
            facing=facings[i % len(facings)],
            parking="Open Plot" if ptype == "Plot" else parkings[i % len(parkings)],
            amenities=amenities_pool[i % len(amenities_pool)],
            description=f"Synthetic demonstration {cfg} {ptype.lower()} in {loc} under {bp.project_name}.",
            builder_or_owner=bp.builder_name,
            contact_details=f"Demo Desk: +91-90000-{11000 + i}",
            availability_status=avail,
            listing_date=(now - timedelta(days=days_ago)).strftime("%Y-%m-%d"),
            images=[svg_thumb(title, loc)],
            is_demo=True,
            data_source="Synthetic Demo Data",
            verification_status="Synthetic Demo",
            source_name="Apna Ghar Mitra Demo Catalog",
            source_date=(now - timedelta(days=days_ago)).strftime("%Y-%m-%d"),
            created_at=now - timedelta(days=days_ago),
            updated_at=now - timedelta(days=max(0, days_ago - 1)),
        )
        db.add(prop)
        property_objs.append(prop)
    db.flush()

    # --- 100 Customer Leads (LD-1001 .. LD-1100) ---
    # Note: Never name any seeded lead "Rahul" so the live E2E Voice Demo creates Rahul freshly!
    stages_weighted = (
        ["New"] * 12
        + ["Contacted"] * 16
        + ["Qualified"] * 22
        + ["Property Matched"] * 14
        + ["Site Visit Scheduled"] * 14
        + ["Negotiation"] * 8
        + ["Converted"] * 8
        + ["Lost"] * 6
    )
    langs = ["Hinglish", "English", "Hindi", "Odia", "Bengali"]
    sources = ["Voice Assistant", "Website", "Referral", "Portal", "Walk-in", "Builder Partner", "Facebook Ad"]
    consents = ["Opted In (Demo)", "Opted In (Demo)", "Call Only (Demo)", "Pending Consent"]

    lead_objs: list[Lead] = []
    converted_pairs: list[tuple[Lead, Property, Consultant]] = []

    for i in range(1, 101):
        fname = FIRST_NAMES[(i - 1) % len(FIRST_NAMES)]
        # Offset surname index on second cycle (i > 50) so all 100 full names are strictly unique
        lname_idx = ((i * 3) - 1 + (7 if i > 50 else 0)) % len(LAST_NAMES)
        lname = LAST_NAMES[lname_idx]
        cname = f"{fname} {lname}"
        loc = LOCALITIES[(i * 2) % len(LOCALITIES)]
        consultant = consultants[(i - 1) % len(consultants)]
        scenario = SCENARIOS[(i - 1) % len(SCENARIOS)]
        timeline = TIMELINES[(i - 1) % len(TIMELINES)]
        stage = stages_weighted[i - 1]

        if scenario == "Plot buyer":
            ptype, cfg, min_b, max_b, tx, purpose = "Plot", "Plot", 3500000, 5500000, "Buy", "Investment"
        elif scenario == "IT professional relocating" and i % 4 == 0:
            ptype, cfg, min_b, max_b, tx, purpose = "Rental", "2BHK", 18000, 28000, "Rent", "Self-Use"
        elif scenario == "Family upgrading":
            ptype, cfg, min_b, max_b, tx, purpose = "Apartment", "3BHK", 7500000, 10500000, "Buy", "Self-Use"
        elif scenario == "Residential property investor":
            ptype, cfg, min_b, max_b, tx, purpose = "Apartment", "1BHK", 3200000, 4800000, "Buy", "Investment"
        else:
            ptype, cfg, min_b, max_b, tx, purpose = "Apartment", "2BHK", 5200000, 6800000, "Buy", "Self-Use"

        days_ago = (i % 55) + 1
        last_int_dt = now - timedelta(days=max(0, days_ago - 1))
        next_fu = (
            None
            if stage in ("Converted", "Lost")
            else (now + timedelta(days=(i % 6) - 1)).strftime("%Y-%m-%d")
        )

        deal_val = None
        matched_prop = next(
            (p for p in property_objs if p.location == loc and p.transaction_type == tx),
            property_objs[i % len(property_objs)],
        )
        if stage == "Converted":
            deal_val = matched_prop.price

        lead = Lead(
            lead_code=f"LD-{1000 + i}",
            customer_name=cname,
            phone=f"+91-98611-{22000 + i:05d}",
            email=f"{fname.lower()}.{lname.lower()}{i}@example.com",
            preferred_language=langs[i % len(langs)],
            preferred_locality=loc,
            property_type=ptype,
            configuration=cfg,
            min_budget=min_b,
            max_budget=max_b,
            transaction_type=tx,
            purpose=purpose,
            scenario=scenario,
            buying_timeline=timeline,
            lead_source=sources[i % len(sources)],
            status=stage,
            priority="High" if stage in ("Qualified", "Negotiation", "Site Visit Scheduled") else ("Low" if stage == "Lost" else "Medium"),
            assigned_agent=consultant.full_name,
            consultant_id=consultant.id,
            consent_status=consents[i % len(consents)],
            last_interaction_at=last_int_dt,
            next_follow_up_date=next_fu,
            deal_value=deal_val,
            notes=f"{scenario} interested in {cfg} in {loc}. Synthetic demo lead.",
            data_source="Synthetic Demo Data",
            verification_status="Synthetic Demo",
            source_name="Apna Ghar Mitra Demo CRM",
            source_date=(now - timedelta(days=days_ago)).strftime("%Y-%m-%d"),
            created_at=now - timedelta(days=days_ago),
            updated_at=last_int_dt,
        )
        db.add(lead)
        lead_objs.append(lead)
        if stage == "Converted":
            converted_pairs.append((lead, matched_prop, consultant))

    db.flush()

    # Create valid Conversion records for every Converted lead!
    for idx, (lead, prop, consultant) in enumerate(converted_pairs, start=1):
        db.add(
            Conversion(
                conversion_code=f"CV-{idx:03d}",
                lead_id=lead.id,
                property_id=prop.id,
                consultant_id=consultant.id,
                deal_value=lead.deal_value or prop.price,
                booking_date=(lead.updated_at or now).strftime("%Y-%m-%d"),
                agreement_stage="Agreement to Sell Drafted (Synthetic Demo)",
                notes=f"Synthetic conversion record linked to {prop.property_code}.",
                data_source="Synthetic Demo Data",
                verification_status="Synthetic Demo",
            )
        )

    # --- 40 Appointments (AP-3001 .. AP-3040) ---
    # Ensure every Converted (8), Negotiation (8), and Site Visit Scheduled (14) lead gets coherent appointments first,
    # while keeping upcoming Saturday 11:00 and 15:00 open for Aarav Mohanty!
    appt_slots = ["09:30", "11:00", "12:30", "15:00", "16:30", "18:00"]
    appt_types = ["Property Site Visit", "Customer Meeting", "Builder Meeting", "Property Consultation"]
    used_agent_slots: set[tuple[str, str, str]] = set()

    prioritized_appt_leads = (
        [l for l in lead_objs if l.status == "Converted"]
        + [l for l in lead_objs if l.status == "Site Visit Scheduled"]
        + [l for l in lead_objs if l.status == "Negotiation"]
        + [l for l in lead_objs if l.status == "Property Matched"][:7]
        + [l for l in lead_objs if l.status == "Lost"][:3]
    )[:40]

    for i, lead in enumerate(prioritized_appt_leads, start=1):
        prop = next((p for p in property_objs if p.location == lead.preferred_locality), property_objs[i % len(property_objs)])
        if lead.status in ("Converted", "Negotiation", "Lost"):
            offset = -((i % 10) + 1)  # Historical completed/cancelled visits
        else:
            offset = (i % 7) + 1  # Upcoming scheduled visits

        dt = now + timedelta(days=offset)
        # Keep upcoming Saturday open for Aarav Mohanty
        if dt.weekday() == 5 and offset > 0:
            dt = dt + timedelta(days=2)
        d_str = dt.strftime("%Y-%m-%d")

        slot = appt_slots[i % len(appt_slots)]
        agent = lead.assigned_agent
        while (agent, d_str, slot) in used_agent_slots:
            dt = dt + timedelta(days=1)
            if dt.weekday() == 5 and dt > now:
                dt = dt + timedelta(days=2)
            d_str = dt.strftime("%Y-%m-%d")
        used_agent_slots.add((agent, d_str, slot))

        end_h = int(slot.split(":")[0]) + 1
        end_str = f"{end_h:02d}:{slot.split(':')[1]}"
        if lead.status == "Lost":
            status = "Cancelled"
        elif lead.status in ("Converted", "Negotiation") or offset < 0:
            status = "Completed"
        else:
            status = "Scheduled"

        db.add(
            Appointment(
                appointment_code=f"AP-{3000 + i}",
                lead_id=lead.id,
                property_id=prop.id,
                customer_name=lead.customer_name,
                property_title=prop.title,
                appointment_date=d_str,
                start_time=slot,
                end_time=end_str,
                meeting_location=prop.full_address,
                appointment_type="Property Site Visit" if lead.status in ("Site Visit Scheduled", "Converted") else appt_types[i % len(appt_types)],
                assigned_agent=agent,
                status=status,
                notes=f"Scheduled for {lead.scenario} evaluation.",
                data_source="Synthetic Demo Data",
                verification_status="Synthetic Demo",
            )
        )

    # --- 75 Follow-up Reminders (RM-4001 .. RM-4075) ---
    # Ensure Converted & Lost leads receive Completed historical follow-ups, while active pipeline leads get Pending follow-ups.
    rem_titles = [
        "Confirm weekend site visit timing",
        "Share carpet area & all-in cost sheet",
        "Check home loan pre-approval progress",
        "Follow up after brochure review",
        "Coordinate family walkthrough slot",
        "Discuss alternative nearby locality options",
    ]
    prioritized_rem_leads = (
        [l for l in lead_objs if l.status == "Converted"]
        + [l for l in lead_objs if l.status not in ("Converted", "Lost")][:67]
    )
    # Pad up to 75 using active leads so total = 75
    while len(prioritized_rem_leads) < 75:
        prioritized_rem_leads.append(lead_objs[len(prioritized_rem_leads) % 75])

    for i, lead in enumerate(prioritized_rem_leads[:75], start=1):
        if lead.status in ("Converted", "Lost"):
            offset = -((i % 6) + 2)
            status = "Completed"
        else:
            offset = (i % 9) - 1  # -1 (overdue), 0 (today), 1..7 (upcoming)
            status = "Completed" if i % 5 == 0 else "Pending"

        d_str = (now + timedelta(days=offset)).strftime("%Y-%m-%d")
        prio = "High" if i % 3 == 0 else ("Low" if i % 4 == 0 else "Medium")

        db.add(
            Reminder(
                reminder_code=f"RM-{4000 + i}",
                lead_id=lead.id,
                customer_name=lead.customer_name,
                title=f"{rem_titles[i % len(rem_titles)]} — {lead.customer_name}",
                description=f"Follow-up for {lead.configuration} requirement in {lead.preferred_locality}.",
                due_date=d_str,
                due_time=f"{10 + (i % 7):02d}:{(i % 2) * 30:02d}",
                priority=prio,
                status=status,
                data_source="Synthetic Demo Data",
            )
        )

    # --- 150 Interaction History Records ---
    # Ensure every lead has at least 1 interaction, and Converted/Negotiation/Site Visit leads have rich multi-step journeys
    int_types = ["Simulated Call", "Note", "Follow-up", "Property Match", "Appointment", "Status Change"]
    outcomes = ["Interested", "Site visit requested", "Call back later", "Shared Options", "Completed", "Qualified"]
    interaction_plan: list[tuple[Lead, str, str]] = []
    for l in lead_objs:
        interaction_plan.append((l, "Simulated Call", "Interested" if l.status != "Lost" else "Not interested"))
    for l in lead_objs:
        if l.status in ("Qualified", "Property Matched", "Site Visit Scheduled", "Negotiation", "Converted"):
            interaction_plan.append((l, "Property Match", "Shared Options"))
        if l.status in ("Site Visit Scheduled", "Negotiation", "Converted"):
            interaction_plan.append((l, "Appointment", "Site visit requested"))
        if l.status == "Converted":
            interaction_plan.append((l, "Status Change", "Converted"))
    idx_pad = 0
    while len(interaction_plan) < 150:
        lead_pad = lead_objs[idx_pad % len(lead_objs)]
        interaction_plan.append((lead_pad, int_types[idx_pad % len(int_types)], outcomes[idx_pad % len(outcomes)]))
        idx_pad += 1

    for i, (lead, itype, outcome) in enumerate(interaction_plan[:150], start=1):
        days_ago = (i % 25) + 1
        db.add(
            Interaction(
                lead_id=lead.id,
                interaction_type=itype,
                direction="Outbound" if itype in ("Simulated Call", "Appointment") else "Internal",
                summary=f"{itype} logged for {lead.customer_name} ({lead.preferred_locality} {lead.configuration})",
                outcome=outcome,
                duration_seconds=90 + (i % 180) if itype == "Simulated Call" else None,
                notes=f"Synthetic interaction #{i} under scenario: {lead.scenario}.",
                metadata_json={"synthetic_demo": True},
                created_at=now - timedelta(days=days_ago, hours=i % 8),
            )
        )

    # --- Sales Targets ---
    month_label = now.strftime("%Y-%m")
    quarter_label = f"{now.year}-Q{(now.month - 1) // 3 + 1}"
    db.add_all([
        SalesTarget(
            period_type="Monthly",
            period_label=month_label,
            sales_target_count=12,
            revenue_target=80000000,
            site_visit_target=30,
            conversion_target_pct=15.0,
        ),
        SalesTarget(
            period_type="Quarterly",
            period_label=quarter_label,
            sales_target_count=32,
            revenue_target=220000000,
            site_visit_target=85,
            conversion_target_pct=18.0,
        ),
    ])

    # --- Notifications ---
    db.add_all([
        Notification(
            title="Today's Follow-up Queue Ready",
            message="Multiple buyer follow-ups are due today in Asia/Kolkata timezone.",
            notification_type="Reminder",
            is_read=False,
        ),
        Notification(
            title="Synthetic Bhubaneswar Dataset Active",
            message="100 leads, 60 listings, 40 appointments, 75 reminders, 150 interactions, 12 consultants, 10 projects loaded.",
            notification_type="System",
            is_read=False,
        ),
    ])

    # --- 20 Learning Modules (10 core + 10 extended) ---
    from app.database.seed import CORE_LEARNING_MODULES

    all_modules = CORE_LEARNING_MODULES + build_extra_learning_modules()
    for slug, title, cat, summary, content, example, script, q, opts, ans_idx, exp, order in all_modules:
        mod = LearningModule(
            slug=slug,
            title=title,
            category=cat,
            summary=summary,
            content_markdown=content,
            practical_example=example,
            conversation_script=script,
            quiz_question=q,
            quiz_options=opts,
            quiz_correct_index=ans_idx,
            quiz_explanation=exp,
            sort_order=order,
        )
        db.add(mod)
        db.flush()
        if order <= 3:
            db.add(
                LearningProgress(
                    user_id=demo_user.id,
                    module_id=mod.id,
                    completed=True,
                    quiz_score=100,
                    completed_at=now - timedelta(days=4),
                )
            )

    db.commit()
    return {
        "seeded": True,
        "profile": "full",
        "leads": len(lead_objs),
        "properties": len(property_objs),
        "appointments": 40,
        "reminders": 75,
        "interactions": 150,
        "consultants": len(consultants),
        "builder_projects": len(projects),
        "conversions": len(converted_pairs),
        "learning_modules": len(all_modules),
    }
