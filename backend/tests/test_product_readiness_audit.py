import os
import sys
from datetime import timedelta
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))
os.environ["APP_ENV"] = "test"

from app.core.config import settings
from app.database.seed import seed_database
from app.database.session import Base, get_db
from app.main import app
from app.models.entities import Appointment, Conversion, Lead, Reminder, now_ist


@pytest.fixture()
def audit_client():
    prev_auth = settings.REQUIRE_AUTH
    settings.REQUIRE_AUTH = False
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)
    Base.metadata.create_all(bind=engine)

    db = TestingSessionLocal()
    seed_database(db, force_reset=False, profile="full")
    db.close()

    def override_get_db():
        session = TestingSessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client, TestingSessionLocal
    app.dependency_overrides.clear()
    settings.REQUIRE_AUTH = prev_auth


def test_phase1_complete_property_lifecycle_and_db_updates(audit_client):
    client, SessionMaker = audit_client

    # 1. Requirement capture with consultant assignment
    create_res = client.post(
        "/api/leads",
        json={
            "customer_name": "Lifecycle Test Buyer",
            "phone": "+91-98612-55501",
            "email": "lifecycle.buyer@example.com",
            "preferred_locality": "Patia",
            "configuration": "2BHK",
            "min_budget": 5000000,
            "max_budget": 6500000,
            "assigned_agent": "Ipsita Pattnaik",
            "status": "Qualified",
        },
    )
    assert create_res.status_code == 201
    lead = create_res.json()
    lead_id = lead["id"]
    assert lead["consultant_id"] is not None

    # 2. Property discovery
    disc = client.get("/api/properties", params={"location": "Patia", "configuration": "2BHK", "availability": "Available"}).json()
    assert len(disc) >= 3
    prop_ids = [disc[0]["id"], disc[1]["id"]]

    # 3. Property matching advances Qualified -> Property Matched and logs interaction
    match_res = client.post("/api/properties/match", json={"lead_id": lead_id})
    assert match_res.status_code == 200
    assert len(match_res.json()["exact_matches"]) >= 1
    lead_after_match = client.get(f"/api/leads/{lead_id}").json()
    assert lead_after_match["status"] == "Property Matched"

    # 4. Property comparison
    comp_res = client.post("/api/properties/compare", json={"property_ids": prop_ids})
    assert comp_res.status_code == 200
    comp_body = comp_res.json()
    assert len(comp_body["compared_properties"]) == 2
    assert comp_body["compared_properties"][0]["price_per_sqft"] > 0

    # 5. Site visit scheduling inherits lead's assigned consultant and advances status
    appt_res = client.post(
        "/api/appointments",
        json={
            "lead_id": lead_id,
            "property_id": prop_ids[0],
            "appointment_date": "2026-12-20",
            "start_time": "11:00",
            "meeting_location": disc[0]["full_address"],
            "appointment_type": "Property Site Visit",
        },
    )
    assert appt_res.status_code == 201
    appt = appt_res.json()
    assert appt["assigned_agent"] == "Ipsita Pattnaik"
    assert client.get(f"/api/leads/{lead_id}").json()["status"] == "Site Visit Scheduled"

    # Complete site visit logs Appointment interaction
    appt_done = client.put(f"/api/appointments/{appt['id']}", json={"status": "Completed"})
    assert appt_done.status_code == 200

    # 6. Follow-up creation & completion
    rem_res = client.post(
        "/api/reminders",
        json={"lead_id": lead_id, "title": "Negotiate final price", "due_date": "2026-12-21", "due_time": "11:00", "priority": "High"},
    )
    assert rem_res.status_code == 201
    rem_id = rem_res.json()["id"]

    # 7. Negotiation
    neg_res = client.put(f"/api/leads/{lead_id}", json={"status": "Negotiation", "deal_value": 6150000})
    assert neg_res.status_code == 200
    assert neg_res.json()["status"] == "Negotiation"

    # 8. Conversion creates Conversion record and closes pending reminders
    conv_res = client.put(f"/api/leads/{lead_id}", json={"status": "Converted", "deal_value": 6150000})
    assert conv_res.status_code == 200

    db = SessionMaker()
    try:
        conv = db.query(Conversion).filter(Conversion.lead_id == lead_id).first()
        assert conv is not None
        assert conv.deal_value == 6150000
        assert conv.consultant_id == lead["consultant_id"]
        rem = db.query(Reminder).filter(Reminder.id == rem_id).first()
        assert rem.status == "Completed"
    finally:
        db.close()

    # Verify interaction trail covers full journey
    history = client.get(f"/api/leads/{lead_id}/history").json()
    itypes = {i["interaction_type"] for i in history}
    assert {"Note", "Property Match", "Appointment", "Follow-up", "Status Change"}.issubset(itypes)


def test_phase2_consultant_consistency_and_reporting(audit_client):
    client, _ = audit_client
    perf = client.get("/api/reports/consultants").json()
    assert len(perf) == 12
    for row in perf:
        assert row["total_leads"] >= 8
        assert row["appointments"] >= 2
        assert row["site_visits"] >= 1
        assert row["pending_followups"] >= 1
        assert "conversions" in row
        assert "revenue" in row
    # 8 seeded conversions contribute revenue
    assert sum(r["conversions"] for r in perf) == 8
    assert sum(r["revenue"] for r in perf) > 0


def test_phase3_eight_voice_commands_and_safety_guards(audit_client):
    client, SessionMaker = audit_client

    # Seed one explicitly stale active lead (>7 days old) so command #5 returns deterministic results
    db = SessionMaker()
    try:
        stale_lead = Lead(
            lead_code="LD-STALE-1",
            customer_name="Stale Contact Lead",
            preferred_locality="Patia",
            configuration="2BHK",
            max_budget=5800000,
            status="Qualified",
            assigned_agent="Badal Sahu",
            last_interaction_at=now_ist() - timedelta(days=120),
            created_at=now_ist() - timedelta(days=125),
        )
        db.add(stale_lead)
        db.commit()
    finally:
        db.close()

    sid = "phase3-audit-session"

    # 1. Add a new customer looking for a 2 BHK in Patia -> clarification for name & budget
    r1 = client.post("/api/assistant/message", json={"message": "Add a new customer looking for a 2 BHK in Patia.", "language": "en-IN", "session_id": sid}).json()
    assert r1["intent"] == "CREATE_LEAD"
    assert r1["status"] == "clarification_needed"
    assert r1["extracted_entities"]["preferred_locality"] == "Patia"
    assert r1["extracted_entities"]["configuration"] == "2BHK"
    assert r1["extracted_entities"]["customer_name"] is None

    # 2. Find properties below ₹60 lakh -> returns available matches <= 60L
    r2 = client.post("/api/assistant/message", json={"message": "Find properties below ₹60 lakh.", "language": "en-IN", "session_id": sid}).json()
    assert r2["intent"] == "MATCH_PROPERTIES"
    assert r2["status"] == "completed"
    exact_2 = r2["data"]["match_result"]["exact_matches"]
    assert len(exact_2) >= 1
    assert all(m["property"]["price"] <= 6000000 and m["property"]["availability_status"] == "Available" for m in exact_2)

    # 3. Show my pending follow-ups
    r3 = client.post("/api/assistant/message", json={"message": "Show my pending follow-ups.", "language": "en-IN", "session_id": sid}).json()
    assert r3["intent"] == "VIEW_FOLLOWUPS"
    assert r3["status"] == "completed"
    assert len(r3["data"]["reminders"]) >= 1

    # 4. Schedule a property visit for Saturday (without customer) -> clarification needed, no fake 'For' name
    r4 = client.post("/api/assistant/message", json={"message": "Schedule a property visit for Saturday.", "language": "en-IN", "session_id": sid}).json()
    assert r4["intent"] == "SCHEDULE_APPOINTMENT"
    assert r4["status"] == "clarification_needed"
    assert r4["extracted_entities"]["customer_name"] is None
    assert r4["extracted_entities"]["date"] is not None

    # 5. Find customers who have not been contacted in seven days
    r5 = client.post("/api/assistant/message", json={"message": "Find customers who have not been contacted in seven days.", "language": "en-IN", "session_id": sid}).json()
    assert r5["intent"] == "STALE_LEADS"
    assert r5["status"] == "completed"
    assert r5["data"]["total_count"] >= 1
    assert any(l["lead_code"] == "LD-STALE-1" for l in r5["data"]["leads"])

    # 6. Compare two properties -> ambiguous asks clarification; explicit codes compares side by side
    r6_amb = client.post("/api/assistant/message", json={"message": "Compare two properties.", "language": "en-IN", "session_id": sid}).json()
    assert r6_amb["intent"] == "COMPARE_PROPERTIES"
    assert r6_amb["status"] == "clarification_needed"

    r6_ok = client.post("/api/assistant/message", json={"message": "Compare PR-2001 and PR-2002 properties.", "language": "en-IN", "session_id": sid}).json()
    assert r6_ok["intent"] == "COMPARE_PROPERTIES"
    assert r6_ok["status"] == "completed"
    assert len(r6_ok["data"]["comparison"]["compared_properties"]) == 2

    # 7. Show my monthly conversion performance
    r7 = client.post("/api/assistant/message", json={"message": "Show my monthly conversion performance.", "language": "en-IN", "session_id": sid}).json()
    assert r7["intent"] == "SALES_REPORT"
    assert r7["status"] == "completed"
    assert r7["data"]["period"] == "monthly"
    assert "Monthly Conversion Performance" in r7["reply"]

    # 8. Propose an appointment for an existing lead, then "Cancel the proposed appointment." -> zero DB appointments created
    appts_before = len(client.get("/api/appointments").json())
    prop_appt = client.post("/api/assistant/message", json={"message": "Saturday ko Stale Contact Lead ke liye site visit schedule karo.", "language": "en-IN", "session_id": "cancel-prop-sess"}).json()
    assert prop_appt["intent"] == "SCHEDULE_APPOINTMENT"
    assert prop_appt["status"] == "awaiting_confirmation"

    r8 = client.post("/api/assistant/message", json={"message": "Cancel the proposed appointment.", "language": "en-IN", "session_id": "cancel-prop-sess"}).json()
    assert r8["status"] == "cancelled"
    appts_after = len(client.get("/api/appointments").json())
    assert appts_after == appts_before

    # Verify simulated call never claims a real phone call was placed
    call_prompt = client.post("/api/assistant/message", json={"message": "Stale Contact Lead ko call karo.", "language": "en-IN", "session_id": "call-guard"}).json()
    assert call_prompt["intent"] == "SIMULATE_CALL"
    assert "NO REAL CALL PLACED" in call_prompt["reply"]


def test_phase4_security_contact_masking_auth_and_upload_guards(audit_client):
    client, SessionMaker = audit_client
    from app.core.security import create_access_token
    from app.models.entities import User

    # Create non-demo lead ("Broker Supplied") and ensure unauthenticated GET masks contact info
    created = client.post(
        "/api/leads",
        json={
            "customer_name": "Private Customer",
            "phone": "+91-98619-44321",
            "email": "private.customer@example.com",
            "preferred_locality": "Patia",
            "configuration": "2BHK",
            "max_budget": 6000000,
            "data_source": "Broker Supplied",
        },
    ).json()

    public_list = client.get("/api/leads", params={"search": "Private Customer"}).json()
    assert public_list[0]["phone"] == "******4321"
    assert public_list[0]["email"] == "p***@example.com"

    public_detail = client.get(f"/api/leads/{created['id']}").json()
    assert public_detail["phone"] == "******4321"

    # Register a standard consultant account and an admin login, verify invalid credentials & RBAC
    reg_res = client.post(
        "/api/auth/register",
        json={
            "username": "neha_consultant",
            "password": "StrongTestPassword!99",
            "full_name": "Neha Consultant",
            "role": "consultant",
        },
    )
    assert reg_res.status_code == 201
    consultant_token = reg_res.json()["access_token"]
    assert reg_res.json()["role"] == "consultant"

    bad_login = client.post("/api/auth/login", json={"username": "neha_consultant", "password": "wrong"})
    assert bad_login.status_code == 401

    login_res = client.post("/api/auth/login", json={"username": "neha_consultant", "password": "StrongTestPassword!99"})
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]
    auth_detail = client.get(f"/api/leads/{created['id']}", headers={"Authorization": f"Bearer {token}"}).json()
    assert auth_detail["phone"] == "+91-98619-44321"

    # Dev demo-session works in non-production without hardcoded passwords
    demo_sess = client.post("/api/auth/demo-session")
    assert demo_sess.status_code == 200
    admin_token = demo_sess.json()["access_token"]
    assert demo_sess.json()["role"] == "admin"

    # Expired token is rejected cleanly with 401
    db = SessionMaker()
    try:
        u = db.query(User).filter(User.username == "neha_consultant").first()
        expired_tok = create_access_token(u.username, u.id, role=u.role, expires_seconds=-10)
    finally:
        db.close()
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {expired_tok}"}).status_code == 401

    # Enforce auth & RBAC when REQUIRE_AUTH is enabled
    prev_req_auth = settings.REQUIRE_AUTH
    settings.REQUIRE_AUTH = True
    try:
        assert client.get("/api/leads").status_code == 401
        assert client.get("/api/health").status_code == 200
        assert client.get("/api/auth/config").status_code == 200
        assert client.get("/api/leads", headers={"Authorization": f"Bearer {token}"}).status_code == 200

        # Consultant role cannot perform admin/manager provenance override or admin reset-demo
        prov_forbidden = client.put(
            f"/api/data/provenance/lead/{created['id']}",
            headers={"Authorization": f"Bearer {consultant_token}"},
            json={"data_source": "Broker Supplied", "verification_status": "Verified"},
        )
        assert prov_forbidden.status_code == 403
        reset_forbidden = client.post("/api/settings/reset-demo", headers={"Authorization": f"Bearer {consultant_token}"})
        assert reset_forbidden.status_code == 403

        # Admin role succeeds
        prov_ok = client.put(
            f"/api/data/provenance/lead/{created['id']}",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={"data_source": "Broker Supplied", "verification_status": "Verified"},
        )
        assert prov_ok.status_code == 200
    finally:
        settings.REQUIRE_AUTH = prev_req_auth

    # Production startup validation fails when AUTH_SECRET_KEY is missing or weak, and demo-session is blocked
    prev_env = settings.APP_ENV
    prev_key = settings.AUTH_SECRET_KEY
    try:
        settings.APP_ENV = "production"
        settings.AUTH_SECRET_KEY = ""
        with pytest.raises(RuntimeError):
            settings.validate_production_security()
        settings.AUTH_SECRET_KEY = "short"
        with pytest.raises(RuntimeError):
            settings.validate_production_security()
        settings.AUTH_SECRET_KEY = "A" * 40
        settings.validate_production_security()
        assert client.post("/api/auth/demo-session").status_code == 403
    finally:
        settings.APP_ENV = prev_env
        settings.AUTH_SECRET_KEY = prev_key

    # SQL injection payload safely handled
    sqli = client.get("/api/leads", params={"search": "' OR '1'='1"})
    assert sqli.status_code == 200
    assert sqli.json() == []

    # Invalid date param returns 422 instead of 500
    bad_date = client.get("/api/dashboard/summary", params={"start_date": "not-a-date"})
    assert bad_date.status_code == 422

    # File upload size limit (> 5MB) and invalid xlsx magic bytes rejected
    oversize = client.post("/api/data/leads/preview", files={"file": ("big.csv", b"a" * (5 * 1024 * 1024 + 10), "text/csv")})
    assert oversize.status_code == 413

    fake_xlsx = client.post("/api/data/properties/preview", files={"file": ("fake.xlsx", b"not-a-zip-file", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")})
    assert fake_xlsx.status_code == 400

    # CSV formula injection neutralization on export
    client.post(
        "/api/leads",
        json={
            "customer_name": "=CMD|'/C calc'!A0",
            "preferred_locality": "Patia",
            "configuration": "2BHK",
            "max_budget": 5500000,
        },
    )
    exp = client.get("/api/data/leads/export")
    assert exp.status_code == 200
    assert "'=CMD" in exp.text
