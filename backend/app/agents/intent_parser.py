import re
from typing import Any, Dict, List, Optional
from app.utils.formatters import resolve_relative_date

BHUBANESWAR_LOCALITIES = [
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

LANGUAGE_DISPLAY = {
    "hi-IN": "Hindi / Hinglish",
    "en-IN": "English (India)",
    "en-US": "English",
    "or-IN": "Odia",
    "bn-IN": "Bengali",
    "mr-IN": "Marathi",
    "ta-IN": "Tamil",
    "hinglish": "Hinglish",
}

DEVANAGARI_SPEECH_MAP = [
    # Multi-word phrases
    (r"शो\s+मी", "show me"),
    (r"शो\s+टुमारो", "show tomorrow"),
    (r"शो\s+टुडे", "show today"),
    (r"टुमारो['’]?(?:एस|स|ज़|ज)?\s*लीड्स?", "tomorrow leads"),
    (r"टुमारो['’]?(?:एस|स|ज़|ज)?\s*लीड", "tomorrow lead"),
    (r"टुमारो['’]?(?:एस|स|ज़|ज)?", "tomorrow"),
    (r"टुडे['’]?(?:एस|स|ज़|ज)?\s*लीड्स?", "today leads"),
    (r"टुडे['’]?(?:एस|स|ज़|ज)?\s*लीड", "today lead"),
    (r"टुडे['’]?(?:एस|स|ज़|ज)?", "today"),
    (r"फॉलो[- ]?अप्स?|फॉलोअप्स?|फॉलो[- ]?अप|फॉलोअप", "followup"),
    (r"पेंडिंग", "pending"),
    (r"ओवरड्यू", "overdue"),
    (r"साइट\s+विजिट्स?|साइट\s+विजिट", "site visit"),
    (r"विजिट्स?|विजिट", "visit"),
    (r"अपॉइंटमेंट्स?|अपॉइंटमेंट", "appointment"),
    (r"कस्टमर्स?|कस्टमर", "customer"),
    (r"लीड्स?|लीड", "lead"),
    (r"प्रॉपर्टीज़|प्रॉपर्टीज|प्रॉपर्टी", "property"),
    (r"स्टेटस", "status"),
    (r"डिटेल्स?|डिटेल", "details"),
    (r"शेड्यूल्ड?|शेड्यूल", "schedule"),
    (r"कॉल", "call"),
    (r"कंपेयर", "compare"),
    (r"कन्वर्जन", "conversion"),
    (r"रेट", "rate"),
    (r"टारगेट", "target"),
    (r"रिपोर्ट", "report"),
    (r"पटिया", "Patia"),
    (r"राहुल", "Rahul"),
    (r"दिखाओ|दिखाइए|दिखाना", "dikhao"),
    (r"बताओ|बताइए|बताना", "batao"),
    (r"कल", "kal"),
    (r"आज", "aaj"),
    (r"परसों|परसो", "parso"),
    (r"किन्|किन", "kin"),
    (r"बात", "baat"),
    (r"करनी", "karni"),
    (r"हैं|है", "hai"),
    (r"मुझे", "mujhe"),
    (r"लाख|लख", "lakh"),
    (r"करोड़", "crore"),
    (r"का|की|के|को", lambda m: m.group(0)),
]


def normalize_speech_text(text: str) -> str:
    """
    Normalizes spoken speech text, including Devanagari transliterated English
    (e.g., 'शो मी टुमारो\'एस लीड' -> 'show me tomorrow lead') and Hindi phrases.
    """
    cleaned = text.strip()
    for pattern, repl in DEVANAGARI_SPEECH_MAP:
        if callable(repl):
            cleaned = re.sub(pattern, repl, cleaned, flags=re.IGNORECASE)
        else:
            cleaned = re.sub(pattern, repl, cleaned, flags=re.IGNORECASE)
    # Collapse multiple spaces
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def detect_script_language(text: str, selected_language: str = "hi-IN") -> str:
    if any("\u0b00" <= ch <= "\u0b7f" for ch in text):
        return "Odia"
    if any("\u0980" <= ch <= "\u09ff" for ch in text):
        return "Bengali"
    if any("\u0b80" <= ch <= "\u0bff" for ch in text):
        return "Tamil"
    if any("\u0900" <= ch <= "\u097f" for ch in text):
        return "Hindi / Marathi"
    hinglish_markers = ["karo", "chahiye", "dikhao", "mujhe", "yaad", "dilana", "kitna", "hua", "karke", "baare", "poochho", "mein", "ka ", "ke ", "ki ", "kal", "parso", "aaj", "kya", "hota", "samjhao", "doon"]
    lower = text.lower()
    if any(m in lower for m in hinglish_markers):
        return "Hinglish"
    return LANGUAGE_DISPLAY.get(selected_language, selected_language)


def extract_budget(text: str) -> tuple[Optional[int], bool]:
    """
    Extract INR budget from strings like '65 lakh', '1.25 cr', '65L', '6500000', '22 thousand'.
    Returns (amount_in_inr, is_ambiguous).
    """
    lower = text.lower().replace(",", "")

    # Check ambiguous budget words
    if re.search(r"\b(budget|price|cost|lakh|crore)\b", lower) and re.search(r"\b(approx|maybe|something|around|unclear|pata nahi)\b", lower) and not re.search(r"\d", lower):
        return None, True

    cr_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:cr|crore|crores)\b", lower)
    if cr_match:
        return int(float(cr_match.group(1)) * 10_000_000), False

    lakh_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:lakh|lakhs|lac|lacs|l)\b", lower)
    if lakh_match:
        return int(float(lakh_match.group(1)) * 100_000), False

    k_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:k|thousand|hazaar|hazar)\b", lower)
    if k_match:
        return int(float(k_match.group(1)) * 1_000), False

    num_match = re.search(r"(?:₹|rs\.?\s*|budget\s*(?:is|hai)?\s*)(\d{5,9})\b", lower)
    if num_match:
        return int(num_match.group(1)), False

    return None, False


def extract_configuration(text: str) -> Optional[str]:
    lower = text.lower()
    bhk_match = re.search(r"\b([1-5])\s*[-]?\s*bhk\b", lower)
    if bhk_match:
        return f"{bhk_match.group(1)}BHK"
    if "plot" in lower:
        return "Plot"
    if "commercial" in lower or "office" in lower or "shop" in lower:
        return "Commercial"
    return None


def extract_property_type(text: str) -> Optional[str]:
    lower = text.lower()
    if "villa" in lower:
        return "Villa"
    if "independent house" in lower or "duplex" in lower or "bungalow" in lower:
        return "Independent House"
    if "plot" in lower or "land" in lower:
        return "Plot"
    if "commercial" in lower or "office" in lower or "shop" in lower:
        return "Commercial"
    if "rent" in lower or "rental" in lower or "kiraya" in lower:
        return "Rental"
    if "bhk" in lower or "flat" in lower or "apartment" in lower:
        return "Apartment"
    return None


def extract_locality(text: str) -> Optional[str]:
    lower = text.lower()
    for loc in BHUBANESWAR_LOCALITIES:
        if loc.lower() in lower:
            return loc
    # Fuzzy check for common typos
    aliases = {
        "chandrasekhar": "Chandrasekharpur",
        "cs pur": "Chandrasekharpur",
        "cspur": "Chandrasekharpur",
        "saheednagar": "Saheed Nagar",
        "sahid nagar": "Saheed Nagar",
        "raghunath": "Raghunathpur",
    }
    for alias, canonical in aliases.items():
        if alias in lower:
            return canonical
    return None


def extract_time_slot(text: str) -> Optional[str]:
    lower = text.lower()
    # e.g., 11:00, 11 am, 3 pm, 15:00, 3:00 pm
    m = re.search(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)?\b", lower)
    if not m:
        return None
    hour = int(m.group(1))
    minute = int(m.group(2) or 0)
    ampm = m.group(3)
    # Ignore numbers that look like BHK or lakh budgets unless am/pm or ':' is present
    if not ampm and ":" not in m.group(0):
        return None
    if ampm == "pm" and hour < 12:
        hour += 12
    elif ampm == "am" and hour == 12:
        hour = 0
    if 0 <= hour <= 23 and 0 <= minute <= 59:
        return f"{hour:02d}:{minute:02d}"
    return None


def extract_uncontacted_days(text: str) -> Optional[int]:
    lower = text.lower()
    m = re.search(r"\b(\d{1,3})\s*(?:days?|din)\b", lower)
    if m:
        return int(m.group(1))
    word_nums = {
        "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
        "seven": 7, "eight": 8, "nine": 9, "ten": 10, "fourteen": 14,
        "fifteen": 15, "thirty": 30, "saat": 7,
    }
    for word, val in word_nums.items():
        if re.search(rf"\b{word}\s+(?:days?|din)\b", lower):
            return val
    if "week" in lower or "hafta" in lower:
        return 7
    return None


def extract_property_codes(text: str) -> List[str]:
    return [c.upper() for c in re.findall(r"\bPR-\d+\b", text, flags=re.IGNORECASE)]


def extract_customer_name(text: str, known_names: List[str] | None = None) -> Optional[str]:
    # 1. Check against known lead names in DB first (longest match first)
    lower = text.lower()
    if known_names:
        for name in sorted(known_names, key=len, reverse=True):
            first = name.split()[0].lower()
            if re.search(rf"\b{re.escape(name.lower())}\b", lower):
                return name
            if len(first) >= 3 and re.search(rf"\b{re.escape(first)}\b", lower):
                return name

    # 2. Pattern-based extraction for new leads like "Rahul ka lead add karo" or "Rahul ko Patia mein..."
    cleaned = re.sub(r"^(?:hey\s+|hi\s+|namaste\s+|mitra[\s,]+)", "", text.strip(), flags=re.IGNORECASE)
    patterns = [
        r"(?:status\s+(?:of|for)\s+)([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)?)(?:'s)?(?:\s+lead)?",
        r"(?:details?\s+(?:of|for)\s+)([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)?)(?:'s)?(?:\s+lead)?",
        r"([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)?)(?:'s)\s+(?:lead|status|appointment|visit|details?)",
        r"([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)?)\s+(?:lead\s+)?(?:details?|profile)",
        r"(?:add\s+(?:a\s+new\s+)?(?:lead|customer)\s+(?:for|named)?\s*|create\s+(?:lead|customer)\s+(?:for|named)?\s*)([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)?)",
        r"^([A-Za-z]{2,20}(?:\s+[A-Za-z]{2,20})?)\s+(?:ka|ki|ke|ko)\s+(?:lead|status|naam|detail|details|2bhk|3bhk|1bhk|4bhk|matching|call|site|follow|appointment)",
        r"(?:call|remind|schedule|match|visit|for|to)\s+([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)?)\b",
        r"mujhe\s+([A-Za-z]{2,20}(?:\s+[A-Za-z]{2,20})?)\s+ko\s+(?:follow|call|yaad)",
        r"([A-Za-z]{2,20})\s+ko\s+(?:Patia|Khandagiri|Chandrasekharpur|Nayapalli|Saheed|Tamando|Hanspal|Sundarpada|Raghunathpur)",
    ]
    stopwords = {
        "mitra", "kal", "aaj", "parso", "today", "tomorrow", "saturday", "sunday", "monday",
        "tuesday", "wednesday", "thursday", "friday", "new", "lead", "leads", "property", "properties",
        "site", "visit", "matching", "call", "follow", "followup", "reminder", "reminders",
        "appointment", "budget", "show", "mera", "mere", "my", "please", "add", "create",
        "schedule", "usko", "isko", "for", "to", "the", "a", "an", "in", "on", "at", "of",
        "and", "or", "with", "from", "by", "about", "proposed", "customer", "customers",
        "client", "buyer", "buyers", "looking", "two", "below", "under", "above", "monthly",
        "conversion", "performance", "pending", "seven", "days", "week", "compare", "find",
        "cancel", "bhk", "lakh", "lakhs", "crore", "patia", "khandagiri", "chandrasekharpur",
        "nayapalli", "saheed", "tamando", "hanspal", "sundarpada", "raghunathpur", "who",
        "have", "not", "been", "contacted", "named", "me", "us",
    }
    for pat in patterns:
        m = re.search(pat, cleaned, flags=re.IGNORECASE)
        if m:
            candidate = re.sub(r"['’]s?$", "", m.group(1).strip())
            raw_words = candidate.split()
            if any(w.lower() in stopwords for w in raw_words):
                words = [w for w in raw_words if w.lower() not in stopwords]
            else:
                words = raw_words
            if words:
                return " ".join(w.capitalize() for w in words[:2])
    return None


def parse_command(text: str, selected_language: str = "hi-IN", known_names: List[str] | None = None) -> Dict[str, Any]:
    # Normalize speech text (including Devanagari transliterated English e.g. "शो मी टुमारो'एस लीड")
    norm_text = normalize_speech_text(text)
    lower = norm_text.lower().strip()
    raw_lower = text.lower().strip()
    recognized_lang = detect_script_language(text, selected_language)

    budget, budget_ambiguous = extract_budget(norm_text)
    if budget is None and norm_text != text:
        budget, budget_ambiguous = extract_budget(text)
    config = extract_configuration(norm_text) or extract_configuration(text)
    locality = extract_locality(norm_text) or extract_locality(text)
    prop_type = extract_property_type(norm_text) or extract_property_type(text)
    customer_name = extract_customer_name(norm_text, known_names) or extract_customer_name(text, known_names)
    date_iso, date_label = resolve_relative_date(norm_text)
    if not date_iso:
        date_iso, date_label = resolve_relative_date(text)
    time_slot = extract_time_slot(norm_text) or extract_time_slot(text)
    uncontacted_days = extract_uncontacted_days(norm_text) or extract_uncontacted_days(text)
    property_codes = extract_property_codes(norm_text) or extract_property_codes(text)
    tx_type = "Rent" if any(w in lower for w in ["rent", "rental", "kiraya", "lease"]) else "Buy"
    report_period = "monthly" if any(w in lower for w in ["monthly", "this month", "mahine"]) else ("quarterly" if "quarterly" in lower else "all")

    entities: Dict[str, Any] = {
        "customer_name": customer_name,
        "preferred_locality": locality,
        "configuration": config,
        "property_type": prop_type or ("Rental" if tx_type == "Rent" else "Apartment"),
        "max_budget": budget,
        "budget_ambiguous": budget_ambiguous,
        "transaction_type": tx_type,
        "date": date_iso,
        "date_label": date_label,
        "time_slot": time_slot,
        "uncontacted_days": uncontacted_days,
        "property_codes": property_codes,
        "report_period": report_period,
    }

    # --- Intent classification (deterministic priority order) ---

    # 1. Date-based lead retrieval & scheduling checks
    # e.g., "Show me tomorrow's leads", "Show tomorrow's follow-up leads", "Kal ke leads dikhao",
    # "Kal kin customers se baat karni hai?", "Show me today's leads", "Aaj ke leads dikhao"
    is_date_lead_query = False
    if any(phrase in lower for phrase in [
        "tomorrow's lead", "tomorrow lead", "tomorrow's follow", "tomorrow follow",
        "today's lead", "today lead", "today's follow", "today follow",
        "kal ke lead", "kal ki lead", "kal kin customer", "kal kis customer",
        "aaj ke lead", "aaj ki lead", "aaj kin customer", "aaj kis customer",
        "leads for tomorrow", "leads for today", "lead for tomorrow", "lead for today",
        "leads tomorrow", "lead tomorrow", "leads today", "lead today",
    ]):
        is_date_lead_query = True
    elif (date_label or any(w in lower for w in ["tomorrow", "kal", "today", "aaj"])) and any(w in lower for w in ["leads", "lead", "customers se baat", "customer se baat", "baat karni hai"]):
        if not any(w in lower for w in ["add", "create", "naya", "nava", "schedule visit", "site visit", "cancel"]):
            is_date_lead_query = True

    if is_date_lead_query:
        return {"intent": "GET_LEADS_BY_DATE", "recognized_language": recognized_lang, "entities": entities}

    # 2. Site visits query / view
    # e.g., "Show tomorrow's site visits", "Show today's site visits", "Aaj ke scheduled site visits dikhao", "Scheduled site visits"
    is_view_visits = (
        any(v in lower for v in ["site visit", "site visits", "scheduled visit", "scheduled visits"])
        and any(w in lower for w in ["show", "dikhao", "list", "get", "view", "kya hai", "kitne", "scheduled"])
        and not any(w in lower for w in ["call", "phone", "poochho", "puchho", "contact", "baat kar", "schedule a", "book", "fix", "karo", "karna", "cancel", "hatao"])
    )
    if is_view_visits and not (customer_name and any(w in lower for w in ["for", "ke liye", "karo"])):
        return {"intent": "GET_SITE_VISITS", "recognized_language": recognized_lang, "entities": entities}

    # 3. Overdue follow-ups
    # e.g., "Show overdue follow-ups", "Overdue follow-ups", "Pichhle bache huye follow-up"
    if any(t in lower for t in ["overdue", "pichhle follow"]):
        return {"intent": "GET_OVERDUE_FOLLOWUPS", "recognized_language": recognized_lang, "entities": entities}

    # 4. Lead details profile (e.g. "Show Rahul's lead details", "Rahul lead details", "Rahul ka pura detail")
    if (customer_name or "lead" in lower) and any(w in lower for w in ["detail", "details", "profile", "pura detail", "ki detail", "ke detail"]):
        return {"intent": "GET_LEAD_DETAILS", "recognized_language": recognized_lang, "entities": entities}

    # 5. Lead status check (e.g. "What is the status of Rahul's lead?", "Rahul ka status kya hai")
    if "status" in lower and (customer_name or any(t in lower for t in ["lead", "customer", "rahul", "ka status", "ki status", "stage"])):
        return {"intent": "GET_LEAD_STATUS", "recognized_language": recognized_lang, "entities": entities}
    if customer_name and any(t in lower for t in ["kahan tak", "lead status", "current stage", "lead update"]):
        return {"intent": "GET_LEAD_STATUS", "recognized_language": recognized_lang, "entities": entities}

    # 6. Conversion rate & targets & sales reports
    if any(t in lower for t in ["sales report", "revenue report", "analytics", "performance", "report dikhao", "dashboard summary", "conversion performance", "monthly conversion"]):
        return {"intent": "SALES_REPORT", "recognized_language": recognized_lang, "entities": entities}
    if "conversion rate" in lower or "conversion percentage" in lower or "kitna conversion" in lower:
        return {"intent": "CONVERSION_RATE", "recognized_language": recognized_lang, "entities": entities}
    if any(t in lower for t in ["target", "sales target", "goal", "kitna complete", "achieved"]):
        return {"intent": "TARGET_STATUS", "recognized_language": recognized_lang, "entities": entities}

    # 7. Follow-up / Reminders count & view (e.g. "How many follow-ups are pending?", "Show pending follow-ups", "Mujhe kal ke pending follow-ups dikhao")
    if any(t in lower for t in ["how many follow", "pending follow", "follow-up pending", "followup pending", "follow up pending", "reminders pending", "pending reminders", "kitne follow", "kitne reminder"]):
        return {"intent": "VIEW_FOLLOWUPS", "recognized_language": recognized_lang, "entities": entities}
    if ("pending" in lower or "kitne" in lower or "how many" in lower or "show" in lower or "list" in lower) and any(t in lower for t in ["follow-up", "followup", "follow up", "reminders", "reminder"]):
        return {"intent": "VIEW_FOLLOWUPS", "recognized_language": recognized_lang, "entities": entities}
    if any(t in lower for t in ["complete", "done", "finish", "mark"]) and any(t in lower for t in ["follow-up", "followup", "follow up", "reminder"]):
        return {"intent": "COMPLETE_REMINDER", "recognized_language": recognized_lang, "entities": entities}
    if any(t in lower for t in ["yaad", "remind", "reminder", "follow-up", "followup", "follow up"]):
        return {"intent": "CREATE_REMINDER", "recognized_language": recognized_lang, "entities": entities}

    # 8. Stale / uncontacted leads (e.g. "Which leads have not been contacted in 7 days?")
    if any(t in lower for t in ["not been contacted", "uncontacted", "not contacted", "no contact", "baat nahi hui", "contact nahi"]):
        if not entities.get("uncontacted_days"):
            entities["uncontacted_days"] = 7
        return {"intent": "STALE_LEADS", "recognized_language": recognized_lang, "entities": entities}

    # 5. Real estate learning / educational questions
    edu_terms = [
        "2bhk", "1bhk", "3bhk", "4bhk", "bhk", "agreement to sale", "agreement to sell",
        "ats", "sale deed", "difference between", "carpet area", "super built", "built-up",
        "built up", "stamp duty", "rera", "orera", "encumbrance", "patta", "khata",
        "possession letter", "allotment letter", "freehold", "leasehold", "mutation",
        "bant", "qualify a buyer", "discount", "objection", "sikhao", "learn", "academy",
    ]
    edu_asks = [
        "what is", "kya hota", "kya hai", "meaning of", "explain", "difference",
        "samjhao", "batao", "kaise", "define", "rule", "rules", "guideline",
    ]
    if any(term in lower for term in edu_terms) and (any(ask in lower for ask in edu_asks) or "difference" in lower or "vs" in lower):
        return {"intent": "REAL_ESTATE_LEARNING", "recognized_language": recognized_lang, "entities": entities}
    if "difference between" in lower:
        return {"intent": "REAL_ESTATE_LEARNING", "recognized_language": recognized_lang, "entities": entities}

    # 6. Explain property price
    if any(t in lower for t in ["price", "rate", "cost", "emi", "keemat"]) and any(t in lower for t in ["explain", "samjhao", "batao"]) and any(t in lower for t in ["property", "flat", "sqft", "sq ft"]):
        return {"intent": "EXPLAIN_PROPERTY_PRICE", "recognized_language": recognized_lang, "entities": entities}

    # 7. Call simulation (e.g. "Call Rahul", "Rahul ko call karo")
    if any(t in lower for t in ["call", "phone", "baat kar", "poochho", "puchho", "contact karne"]) and not any(t in lower for t in ["yaad dilana", "reminder", "remind"]):
        return {"intent": "SIMULATE_CALL", "recognized_language": recognized_lang, "entities": entities}

    # 8. Appointments / Site visits (e.g. "Schedule a site visit for Rahul on Saturday")
    if any(t in lower for t in ["cancel", "hatao", "delete"]) and any(t in lower for t in ["visit", "appointment", "meeting", "slot"]):
        return {"intent": "CANCEL_APPOINTMENT", "recognized_language": recognized_lang, "entities": entities}
    if any(t in lower for t in ["site visit", "property visit", "appointment", "schedule", "book slot", "meeting fix", "visit fix", "visit schedule"]):
        return {"intent": "SCHEDULE_APPOINTMENT", "recognized_language": recognized_lang, "entities": entities}

    # 9. Property comparison (e.g. "Compare these two properties")
    if "compare" in lower and (any(t in lower for t in ["propert", "flat", "unit", "pr-", "two", "2", "these", "bhk", "house"]) or property_codes):
        return {"intent": "COMPARE_PROPERTIES", "recognized_language": recognized_lang, "entities": entities}

    # 10. Property search & matching (e.g. "Show properties under ₹60 lakh", "Show properties in Patia")
    if any(t in lower for t in ["match", "matching", "dikhao", "suggest", "options", "shortlist", "find", "show", "search", "below", "under"]) and any(t in lower for t in ["propert", "flat", "home", "ghar", "2bhk", "3bhk", "1bhk", "4bhk", "bhk", "villa", "plot", "commercial"]) and not any(t in lower for t in ["add ", "create ", "new customer", "new lead"]):
        return {"intent": "MATCH_PROPERTIES", "recognized_language": recognized_lang, "entities": entities}
    if (budget or locality or config) and any(t in lower for t in ["show", "find", "search", "dikhao", "properties", "property"]):
        return {"intent": "MATCH_PROPERTIES", "recognized_language": recognized_lang, "entities": entities}
    if any(t in lower for t in ["add property", "create property", "new property", "property add"]):
        return {"intent": "CREATE_PROPERTY", "recognized_language": recognized_lang, "entities": entities}
    if any(t in lower for t in ["update property", "property status", "mark sold", "mark unavailable"]):
        return {"intent": "UPDATE_PROPERTY", "recognized_language": recognized_lang, "entities": entities}

    # 11. Lead search / Update / Create
    if any(t in lower for t in ["search lead", "find lead", "show leads", "leads dikhao", "list leads", "find customer", "search customer"]):
        return {"intent": "SEARCH_LEADS", "recognized_language": recognized_lang, "entities": entities}
    if any(t in lower for t in ["update lead", "status change", "lead update"]):
        return {"intent": "UPDATE_LEAD", "recognized_language": recognized_lang, "entities": entities}
    if any(t in lower for t in ["lead", "customer", "buyer", "add karo", "add a new", "create", "chahiye", "budget", "nava lead", "looking for"]):
        return {"intent": "CREATE_LEAD", "recognized_language": recognized_lang, "entities": entities}

    # 12. General conversation & greetings
    if any(t in lower for t in ["hello", "hi", "hey", "namaste", "good morning", "good afternoon", "good evening", "kaise ho", "how are you", "who are you", "aap kaun", "kya kar sakte", "thank you", "thanks", "dhanyawad", "shukriya", "alvida", "bye", "help", "madad"]):
        return {"intent": "GENERAL_CONVERSATION", "recognized_language": recognized_lang, "entities": entities}

    return {"intent": "GENERAL_HELP", "recognized_language": recognized_lang, "entities": entities}
