from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")


def format_inr(amount: int | float | None) -> str:
    """Format an integer amount in Indian Rupee notation (Lakhs / Crores / Indian comma grouping)."""
    if amount is None:
        return "N/A"
    value = int(round(amount))
    if value >= 10_000_000:
        crores = value / 10_000_000
        return f"₹{crores:.2f} Cr"
    if value >= 100_000:
        lakhs = value / 100_000
        if lakhs.is_integer():
            return f"₹{int(lakhs)} Lakh"
        return f"₹{lakhs:.2f} Lakh"
    return f"₹{value:,}"


def format_inr_exact(amount: int | float | None) -> str:
    """Format exact INR with Indian comma grouping (e.g. ₹65,00,000)."""
    if amount is None:
        return "N/A"
    n = int(round(amount))
    negative = n < 0
    s = str(abs(n))
    if len(s) <= 3:
        res = s
    else:
        last3 = s[-3:]
        rest = s[:-3]
        parts = []
        while len(rest) > 2:
            parts.append(rest[-2:])
            rest = rest[:-2]
        if rest:
            parts.append(rest)
        res = ",".join(reversed(parts)) + "," + last3
    return f"-₹{res}" if negative else f"₹{res}"


def today_ist() -> datetime:
    return datetime.now(IST)


def resolve_relative_date(text: str, base_dt: datetime | None = None) -> tuple[str | None, str | None]:
    """
    Resolve Hindi/Hinglish/English relative date expressions in Asia/Kolkata timezone.
    Returns (YYYY-MM-DD, human_readable_label) or (None, None) if ambiguous/not found.
    """
    import re

    now = base_dt or today_ist()
    lower = text.lower()

    # Explicit YYYY-MM-DD
    iso_match = re.search(r"\b(20\d{2}-\d{2}-\d{2})\b", lower)
    if iso_match:
        dt = datetime.strptime(iso_match.group(1), "%Y-%m-%d")
        return iso_match.group(1), dt.strftime("%A, %d %b %Y")

    if any(w in lower for w in ["aaj", "today", "आज", "टुडे"]):
        return now.strftime("%Y-%m-%d"), f"Today ({now.strftime('%a, %d %b %Y')})"
    if any(w in lower for w in ["kal", "tomorrow", "कल", "टुमारो", "टुमारोज़", "टुमारो'एस"]):
        dt = now + timedelta(days=1)
        return dt.strftime("%Y-%m-%d"), f"Tomorrow ({dt.strftime('%a, %d %b %Y')})"
    if any(w in lower for w in ["parso", "day after tomorrow", "परसों"]):
        dt = now + timedelta(days=2)
        return dt.strftime("%Y-%m-%d"), f"Day after tomorrow ({dt.strftime('%a, %d %b %Y')})"
    if any(w in lower for w in ["yesterday", "beeta kal", "यस्टरडे", "बीता कल"]):
        dt = now - timedelta(days=1)
        return dt.strftime("%Y-%m-%d"), f"Yesterday ({dt.strftime('%a, %d %b %Y')})"

    weekdays = {
        "monday": 0, "somwar": 0, "somvar": 0, "सोमवार": 0,
        "tuesday": 1, "mangalwar": 1, "mangalvar": 1, "मंगलवार": 1,
        "wednesday": 2, "budhwar": 2, "budhvar": 2, "बुधवार": 2,
        "thursday": 3, "guruwar": 3, "guruvar": 3, "गुरुवार": 3,
        "friday": 4, "shukrawar": 4, "shukravar": 4, "शुक्रवार": 4,
        "saturday": 5, "shanivar": 5, "shaniwar": 5, "शनिवार": 5,
        "sunday": 6, "ravivar": 6, "raviwar": 6, "रविवार": 6,
    }
    for name, target_wd in weekdays.items():
        if re.search(rf"\b{name}\b", lower):
            days_ahead = (target_wd - now.weekday()) % 7
            if days_ahead == 0:
                days_ahead = 7  # Next upcoming occurrence if today is already that day
            dt = now + timedelta(days=days_ahead)
            return dt.strftime("%Y-%m-%d"), dt.strftime("%A, %d %b %Y")

    return None, None
