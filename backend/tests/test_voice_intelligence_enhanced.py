import pytest
from app.models.entities import Lead, Property


def test_voice_intelligence_status_and_queries(client):
    sid = "vi-test-session"

    # Step 0: Create and confirm lead "Rahul"
    m_lead = client.post(
        "/api/assistant/message",
        json={"message": "Mitra, Rahul ka lead add karo. Patia mein 2BHK chahiye, budget 65 lakh", "language": "hi-IN", "session_id": sid},
    ).json()
    assert m_lead["status"] == "awaiting_confirmation"
    c_lead = client.post(
        "/api/assistant/confirm",
        json={"confirmation_token": m_lead["confirmation_token"], "approved": True},
    ).json()
    assert c_lead["status"] == "completed"

    # 1. "What is the status of Rahul's lead?"
    r1 = client.post(
        "/api/assistant/message",
        json={"message": "What is the status of Rahul's lead?", "language": "en-IN", "session_id": sid},
    ).json()
    assert r1["intent"] == "GET_LEAD_STATUS"
    assert r1["status"] == "completed"
    assert "Rahul" in r1["reply"]

    # 2. "Show properties under ₹60 lakh"
    r2 = client.post(
        "/api/assistant/message",
        json={"message": "Show properties under ₹60 lakh", "language": "en-IN", "session_id": sid},
    ).json()
    assert r2["intent"] == "MATCH_PROPERTIES"
    assert r2["status"] == "completed"
    assert len(r2["data"]["match_result"]["exact_matches"]) >= 1

    # 3. "Show properties in Patia"
    r3 = client.post(
        "/api/assistant/message",
        json={"message": "Show properties in Patia", "language": "en-IN", "session_id": sid},
    ).json()
    assert r3["intent"] == "MATCH_PROPERTIES"
    assert r3["status"] == "completed"
    assert "Patia" in r3["reply"]

    # 4. "What is a 2BHK?"
    r4 = client.post(
        "/api/assistant/message",
        json={"message": "What is a 2BHK?", "language": "en-IN", "session_id": sid},
    ).json()
    assert r4["intent"] == "REAL_ESTATE_LEARNING"
    assert r4["status"] == "completed"
    assert "2 Bedrooms, 1 Hall" in r4["reply"] or "2BHK" in r4["reply"]

    # 5. "What is Agreement to Sale?"
    r5 = client.post(
        "/api/assistant/message",
        json={"message": "What is Agreement to Sale?", "language": "en-IN", "session_id": sid},
    ).json()
    assert r5["intent"] == "REAL_ESTATE_LEARNING"
    assert r5["status"] == "completed"
    assert "Agreement to Sale" in r5["reply"] or "ATS" in r5["reply"]

    # 6. "What is the difference between Agreement to Sale and Sale Deed?"
    r6 = client.post(
        "/api/assistant/message",
        json={"message": "What is the difference between Agreement to Sale and Sale Deed?", "language": "en-IN", "session_id": sid},
    ).json()
    assert r6["intent"] == "REAL_ESTATE_LEARNING"
    assert r6["status"] == "completed"
    assert "Difference between Agreement to Sale" in r6["reply"] or "Sale Deed" in r6["reply"]

    # 7. "How many follow-ups are pending?"
    r7 = client.post(
        "/api/assistant/message",
        json={"message": "How many follow-ups are pending?", "language": "en-IN", "session_id": sid},
    ).json()
    assert r7["intent"] == "VIEW_FOLLOWUPS"
    assert r7["status"] == "completed"
    assert "pending" in r7["reply"].lower()

    # 8. "Which leads have not been contacted in 7 days?"
    r8 = client.post(
        "/api/assistant/message",
        json={"message": "Which leads have not been contacted in 7 days?", "language": "en-IN", "session_id": sid},
    ).json()
    assert r8["intent"] == "STALE_LEADS"
    assert r8["status"] == "completed"

    # 9. "What is my monthly conversion rate?"
    r9 = client.post(
        "/api/assistant/message",
        json={"message": "What is my monthly conversion rate?", "language": "en-IN", "session_id": sid},
    ).json()
    assert r9["intent"] in ("CONVERSION_RATE", "SALES_REPORT")
    assert r9["status"] == "completed"
    assert "conversion rate" in r9["reply"].lower()

    # 10. "Call Rahul" - Explains simulation, never fakes real call
    r10 = client.post(
        "/api/assistant/message",
        json={"message": "Call Rahul", "language": "en-IN", "session_id": sid},
    ).json()
    assert r10["intent"] == "SIMULATE_CALL"
    assert "DEMO SIMULATION" in r10["reply"]
    assert "real" in r10["reply"].lower() or "demo" in r10["reply"].lower()
