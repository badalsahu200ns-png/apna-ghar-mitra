import pytest
from app.agents.intent_parser import parse_command, normalize_speech_text


def test_normalize_speech_text_transliterations():
    # Test Devanagari transliteration of "Show me tomorrow's lead"
    t1 = normalize_speech_text("शो मी टुमारो'एस लीड")
    assert "show me tomorrow lead" in t1.lower() or "tomorrow" in t1.lower()

    t2 = normalize_speech_text("शो टुमारोज़ फॉलो-अप लीड्स")
    assert "tomorrow" in t2.lower() and "followup" in t2.lower()

    t3 = normalize_speech_text("कल के leads दिखाओ")
    assert "kal" in t3.lower() and "lead" in t3.lower()


def test_intent_parser_required_queries():
    # 1. "Show me tomorrow's leads."
    p1 = parse_command("Show me tomorrow's leads.")
    assert p1["intent"] == "GET_LEADS_BY_DATE"
    assert "Tomorrow" in p1["entities"]["date_label"]

    # 2. "Show tomorrow's follow-up leads."
    p2 = parse_command("Show tomorrow's follow-up leads.")
    assert p2["intent"] == "GET_LEADS_BY_DATE"
    assert "Tomorrow" in p2["entities"]["date_label"]

    # 3. "Kal ke leads dikhao."
    p3 = parse_command("Kal ke leads dikhao.")
    assert p3["intent"] == "GET_LEADS_BY_DATE"
    assert "Tomorrow" in p3["entities"]["date_label"]

    # 4. "Kal kin customers se baat karni hai?"
    p4 = parse_command("Kal kin customers se baat karni hai?")
    assert p4["intent"] == "GET_LEADS_BY_DATE"
    assert "Tomorrow" in p4["entities"]["date_label"]

    # 5. "Show me today's leads."
    p5 = parse_command("Show me today's leads.")
    assert p5["intent"] == "GET_LEADS_BY_DATE"
    assert "Today" in p5["entities"]["date_label"]

    # 6. "Show pending follow-ups."
    p6 = parse_command("Show pending follow-ups.")
    assert p6["intent"] == "VIEW_FOLLOWUPS"

    # 7. "Show overdue follow-ups."
    p7 = parse_command("Show overdue follow-ups.")
    assert p7["intent"] == "GET_OVERDUE_FOLLOWUPS"

    # 8. "Show Rahul's lead details."
    p8 = parse_command("Show Rahul's lead details.")
    assert p8["intent"] == "GET_LEAD_DETAILS"
    assert p8["entities"]["customer_name"] == "Rahul"

    # 9. "Find properties in Patia under 60 lakh."
    p9 = parse_command("Find properties in Patia under 60 lakh.")
    assert p9["intent"] == "MATCH_PROPERTIES"
    assert p9["entities"]["preferred_locality"] == "Patia"
    assert p9["entities"]["max_budget"] == 6_000_000

    # 10. "Show tomorrow's site visits."
    p10 = parse_command("Show tomorrow's site visits.")
    assert p10["intent"] == "GET_SITE_VISITS"
    assert "Tomorrow" in p10["entities"]["date_label"]

    # 11. Devanagari "शो मी टुमारो'एस लीड"
    p11 = parse_command("शो मी टुमारो'एस लीड")
    assert p11["intent"] == "GET_LEADS_BY_DATE"
    assert "Tomorrow" in p11["entities"]["date_label"]


def test_api_date_leads_and_details_execution(client):
    sid = "test-date-session-1"

    # Query tomorrow's leads
    r_tomorrow = client.post(
        "/api/assistant/message",
        json={"message": "Show me tomorrow's leads.", "language": "en-IN", "session_id": sid},
    ).json()
    assert r_tomorrow["status"] == "completed"
    assert r_tomorrow["intent"] == "GET_LEADS_BY_DATE"
    assert "leads" in r_tomorrow["data"]
    # Verify no generic suggestion commands are returned
    assert "Here are direct commands you can run right now" not in r_tomorrow["reply"]

    # Query tomorrow's site visits
    r_visits = client.post(
        "/api/assistant/message",
        json={"message": "Show tomorrow's site visits.", "language": "en-IN", "session_id": sid},
    ).json()
    assert r_visits["status"] == "completed"
    assert r_visits["intent"] == "GET_SITE_VISITS"
    assert "appointments" in r_visits["data"]

    # Query overdue follow-ups
    r_overdue = client.post(
        "/api/assistant/message",
        json={"message": "Show overdue follow-ups.", "language": "en-IN", "session_id": sid},
    ).json()
    assert r_overdue["status"] == "completed"
    assert r_overdue["intent"] == "GET_OVERDUE_FOLLOWUPS"
    assert "reminders" in r_overdue["data"]

    # Query Devanagari transliteration
    r_devanagari = client.post(
        "/api/assistant/message",
        json={"message": "शो मी टुमारो'एस लीड", "language": "hi-IN", "session_id": sid},
    ).json()
    assert r_devanagari["status"] == "completed"
    assert r_devanagari["intent"] == "GET_LEADS_BY_DATE"
    assert "leads" in r_devanagari["data"]
    assert "Here are direct commands" not in r_devanagari["reply"]
