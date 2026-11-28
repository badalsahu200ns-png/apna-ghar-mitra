def test_health_endpoint(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["database_connected"] is True
    assert body["timezone"] == "Asia/Kolkata"


def test_lead_crud_and_duplicate_protection(client):
    # Create lead
    create_res = client.post(
        "/api/leads",
        json={
            "customer_name": "Siddharth Mohanty",
            "phone": "+91-98610-99887",
            "preferred_locality": "Patia",
            "configuration": "2BHK",
            "max_budget": 6000000,
        },
    )
    assert create_res.status_code == 201
    lead = create_res.json()
    lead_id = lead["id"]
    assert lead["customer_name"] == "Siddharth Mohanty"

    # Duplicate lead protection (same name + locality + config or phone)
    dup_res = client.post(
        "/api/leads",
        json={
            "customer_name": "Siddharth Mohanty",
            "phone": "+91-98610-99887",
            "preferred_locality": "Patia",
            "configuration": "2BHK",
            "max_budget": 6000000,
        },
    )
    assert dup_res.status_code == 409

    # Edit lead
    edit_res = client.put(f"/api/leads/{lead_id}", json={"status": "Qualified", "priority": "High"})
    assert edit_res.status_code == 200
    assert edit_res.json()["status"] == "Qualified"
    assert edit_res.json()["priority"] == "High"

    # Delete lead
    del_res = client.delete(f"/api/leads/{lead_id}")
    assert del_res.status_code == 204
    assert client.get(f"/api/leads/{lead_id}").status_code == 404


def test_property_crud_filtering_and_matching_excludes_sold(client):
    # Filter properties in Patia 2BHK
    list_res = client.get("/api/properties", params={"location": "Patia", "configuration": "2BHK"})
    assert list_res.status_code == 200
    props = list_res.json()
    assert len(props) >= 4

    # Create property
    new_prop = client.post(
        "/api/properties",
        json={
            "title": "Test Emerald 2BHK",
            "property_type": "Apartment",
            "transaction_type": "Buy",
            "configuration": "2BHK",
            "location": "Patia",
            "full_address": "Patia Test Lane, Bhubaneswar",
            "price": 5900000,
            "area_sqft": 1100,
            "bedrooms": 2,
            "bathrooms": 2,
            "description": "Clean test listing for automated verification.",
            "builder_or_owner": "Demo Test Builder",
            "contact_details": "+91-90000-12345",
        },
    )
    assert new_prop.status_code == 201

    # Match properties in Patia 2BHK <= 65 lakh
    match_res = client.post(
        "/api/properties/match",
        json={"preferred_locality": "Patia", "configuration": "2BHK", "max_budget": 6500000},
    )
    assert match_res.status_code == 200
    matches = match_res.json()["exact_matches"]
    assert len(matches) >= 3
    for item in matches:
        assert item["property"]["availability_status"] == "Available"
        assert item["property"]["price"] <= 6500000
        assert "Sold" not in item["property"]["title"]


def test_appointment_availability_and_double_booking_prevention(client):
    leads = client.get("/api/leads").json()
    lead1_id = leads[0]["id"]
    lead2_id = leads[1]["id"]
    target_date = "2026-12-12"

    slots_before = client.get("/api/appointments/available-slots", params={"date": target_date}).json()
    slot_11 = next(s for s in slots_before["slots"] if s["start_time"] == "11:00")
    assert slot_11["is_available"] is True

    # Create appointment at 11:00
    appt_res = client.post(
        "/api/appointments",
        json={
            "lead_id": lead1_id,
            "appointment_date": target_date,
            "start_time": "11:00",
            "meeting_location": "GreenView Residency, Patia",
            "appointment_type": "Property Site Visit",
        },
    )
    assert appt_res.status_code == 201

    # Verify slot 11:00 is now marked unavailable
    slots_after = client.get("/api/appointments/available-slots", params={"date": target_date}).json()
    slot_11_after = next(s for s in slots_after["slots"] if s["start_time"] == "11:00")
    assert slot_11_after["is_available"] is False

    # Attempt double-booking same agent and time
    conflict_res = client.post(
        "/api/appointments",
        json={
            "lead_id": lead2_id,
            "appointment_date": target_date,
            "start_time": "11:00",
            "meeting_location": "Patia",
            "appointment_type": "Property Site Visit",
        },
    )
    assert conflict_res.status_code == 409


def test_reminders_and_sales_targets_calculations(client):
    leads = client.get("/api/leads").json()
    lead_id = leads[0]["id"]

    rem_res = client.post(
        "/api/reminders",
        json={
            "lead_id": lead_id,
            "title": "Send Patia brochure",
            "due_date": "2026-11-30",
            "due_time": "10:30",
            "priority": "High",
        },
    )
    assert rem_res.status_code == 201
    rem_id = rem_res.json()["id"]

    complete_res = client.put(f"/api/reminders/{rem_id}", json={"status": "Completed"})
    assert complete_res.status_code == 200
    assert complete_res.json()["status"] == "Completed"

    sales_res = client.get("/api/reports/sales").json()
    assert sales_res["kpis"]["total_leads"] == 21
    assert sales_res["kpis"]["conversions"] == 4
    assert sales_res["kpis"]["revenue"] == 25300000

    # Update target and verify recalculation
    upd_target = client.put(
        "/api/reports/targets",
        json={
            "period_type": "Monthly",
            "sales_target_count": 8,
            "revenue_target": 50000000,
            "site_visit_target": 20,
            "conversion_target_pct": 25.0,
        },
    )
    assert upd_target.status_code == 200
    targets = client.get("/api/reports/targets").json()["targets"]
    monthly = next(t for t in targets if t["period_type"] == "Monthly")
    assert monthly["sales"]["target"] == 8
    assert monthly["sales"]["achieved"] == 4
    assert monthly["sales"]["completion_pct"] == 50.0


def test_required_end_to_end_voice_workflow_rahul(client):
    session_id = "e2e-rahul-session"

    # STEP 2-4: Speak/type command to add Rahul
    msg1 = client.post(
        "/api/assistant/message",
        json={
            "message": "Mitra, Rahul ka lead add karo. Usko Patia mein 2BHK chahiye, budget 65 lakh hai.",
            "language": "hi-IN",
            "session_id": session_id,
        },
    ).json()
    assert msg1["status"] == "awaiting_confirmation"
    assert msg1["requires_confirmation"] is True
    assert msg1["extracted_entities"]["customer_name"] == "Rahul"
    assert msg1["extracted_entities"]["preferred_locality"] == "Patia"
    assert msg1["extracted_entities"]["configuration"] == "2BHK"
    assert msg1["extracted_entities"]["max_budget"] == 6500000

    # STEP 5: Confirm lead creation
    cnf1 = client.post(
        "/api/assistant/confirm",
        json={"confirmation_token": msg1["confirmation_token"], "approved": True},
    ).json()
    assert cnf1["status"] == "completed"
    rahul_id = cnf1["data"]["lead"]["id"]

    # Duplicate command should NOT create duplicate lead
    dup_msg = client.post(
        "/api/assistant/message",
        json={
            "message": "Mitra, Rahul ka lead add karo. Usko Patia mein 2BHK chahiye, budget 65 lakh hai.",
            "language": "hi-IN",
            "session_id": session_id,
        },
    ).json()
    assert dup_msg["intent"] == "UPDATE_LEAD"

    # STEP 6-7: Matching properties for Rahul
    msg2 = client.post(
        "/api/assistant/message",
        json={"message": "Rahul ke liye matching properties dikhao.", "language": "hi-IN", "session_id": session_id},
    ).json()
    assert msg2["intent"] == "MATCH_PROPERTIES"
    exact = msg2["data"]["match_result"]["exact_matches"]
    assert len(exact) == 3  # GreenView, Utkal Enclave, Maitri Palm (Sold & 74L excluded!)

    # STEP 8-9: Simulated call authorization
    msg3 = client.post(
        "/api/assistant/message",
        json={
            "message": "Rahul ko call karke Saturday ki site visit ke baare mein poochho.",
            "language": "hi-IN",
            "session_id": session_id,
        },
    ).json()
    assert msg3["intent"] == "SIMULATE_CALL"
    assert msg3["requires_confirmation"] is True
    assert "DEMO SIMULATION" in msg3["reply"]

    cnf3 = client.post(
        "/api/assistant/confirm",
        json={"confirmation_token": msg3["confirmation_token"], "approved": True},
    ).json()
    assert cnf3["data"]["open_call_simulator"] is True

    # STEP 10-11: Execute call simulation
    call_res = client.post(
        "/api/calls/simulate",
        json={
            "lead_id": rahul_id,
            "outcome": "Site visit requested",
            "duration_seconds": 120,
            "notes": "Rahul prefers Saturday 11 AM in Patia",
        },
    )
    assert call_res.status_code == 200
    assert call_res.json()["demo_notice"] == "DEMO SIMULATION — NO REAL CALL PLACED"

    # STEP 12-15: Schedule Saturday site visit & verify calendar
    msg4 = client.post(
        "/api/assistant/message",
        json={
            "message": "Saturday ko Rahul ke liye site visit schedule karo.",
            "language": "hi-IN",
            "session_id": session_id,
        },
    ).json()
    assert msg4["intent"] == "SCHEDULE_APPOINTMENT"
    assert msg4["requires_confirmation"] is True
    slots = msg4["data"]["slots"]
    assert any(s["start_time"] == "11:00" and s["is_available"] for s in slots)

    cnf4 = client.post(
        "/api/assistant/confirm",
        json={"confirmation_token": msg4["confirmation_token"], "approved": True, "selected_slot": "11:00"},
    ).json()
    assert cnf4["status"] == "completed"
    assert cnf4["data"]["appointment"]["start_time"] == "11:00"

    # STEP 16: Create follow-up reminder via voice
    msg5 = client.post(
        "/api/assistant/message",
        json={
            "message": "Kal mujhe Rahul ko follow-up karne ki yaad dilana.",
            "language": "hi-IN",
            "session_id": session_id,
        },
    ).json()
    assert msg5["intent"] == "CREATE_REMINDER"
    assert msg5["requires_confirmation"] is True

    cnf5 = client.post(
        "/api/assistant/confirm",
        json={"confirmation_token": msg5["confirmation_token"], "approved": True},
    ).json()
    assert cnf5["status"] == "completed"

    # STEP 17-18: Verify everything on Dashboard & Lead Detail
    dash = client.get("/api/dashboard/summary").json()
    assert dash["kpis"]["total_leads"] == 22
    assert any(l["customer_name"] == "Rahul" for l in dash["recent_leads"])
    assert any(a["customer_name"] == "Rahul" for a in dash["upcoming_appointments"])
    assert any(r["customer_name"] == "Rahul" for r in dash["priority_reminders"])

    lead_detail = client.get(f"/api/leads/{rahul_id}").json()
    types = {i["interaction_type"] for i in lead_detail["interactions"]}
    assert {"Note", "Simulated Call", "Appointment", "Follow-up"}.issubset(types)


def test_assistant_clarification_learning_and_cancel_gate(client):
    # Ambiguous budget asks clarification
    amb = client.post(
        "/api/assistant/message",
        json={"message": "Rahul ka lead add karo", "language": "hi-IN", "session_id": "clarify-1"},
    ).json()
    assert amb["status"] == "clarification_needed"
    assert len(amb["missing_fields"]) >= 2

    # Learning intent
    learn = client.post(
        "/api/assistant/message",
        json={"message": "Agreement to Sale kya hota hai?", "language": "hi-IN", "session_id": "clarify-1"},
    ).json()
    assert learn["intent"] == "REAL_ESTATE_LEARNING"
    assert "Sale Deed" in learn["data"]["module"]["title"]

    # Cancelled confirmation does not write to DB
    msg = client.post(
        "/api/assistant/message",
        json={"message": "Mitra, Vikas ka lead add karo. Usko Patia mein 2BHK chahiye, budget 62 lakh hai.", "language": "hi-IN", "session_id": "cancel-1"},
    ).json()
    cnf = client.post(
        "/api/assistant/confirm",
        json={"confirmation_token": msg["confirmation_token"], "approved": False},
    ).json()
    assert cnf["status"] == "cancelled"
    leads = client.get("/api/leads", params={"search": "Vikas"}).json()
    assert len(leads) == 0


def test_first_time_admin_setup_and_email_login(client):
    # 1. Config reports has_admin=True when seeded
    cfg = client.get("/api/auth/config").json()
    assert cfg["has_admin"] is True
    assert cfg["needs_setup"] is False

    # 2. setup-admin is blocked when admin already exists
    blocked = client.post(
        "/api/auth/setup-admin",
        json={
            "username": "second_admin",
            "password": "Password123!",
            "full_name": "Second Admin",
        },
    )
    assert blocked.status_code == 403
    assert "already exists" in blocked.json()["detail"].lower()

    # 3. Registration accepts email and allows login via either username or email
    reg = client.post(
        "/api/auth/register",
        json={
            "username": "priya_advisor",
            "email": "priya.advisor@odishahomes.demo",
            "password": "StrongPassword!123",
            "full_name": "Priya Advisor",
            "role": "consultant",
        },
    )
    assert reg.status_code == 201

    # Login via username
    user_login = client.post(
        "/api/auth/login",
        json={"username": "priya_advisor", "password": "StrongPassword!123"},
    )
    assert user_login.status_code == 200
    assert user_login.json()["username"] == "priya_advisor"

    # Login via email
    email_login = client.post(
        "/api/auth/login",
        json={"username": "priya.advisor@odishahomes.demo", "password": "StrongPassword!123"},
    )
    assert email_login.status_code == 200
    assert email_login.json()["username"] == "priya_advisor"

    # 4. First-time setup flow on empty database with zero admins
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.pool import StaticPool
    from app.database.session import Base, get_db
    from app.main import app

    clean_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    Base.metadata.create_all(bind=clean_engine)
    CleanSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=clean_engine, future=True)

    def override_clean_db():
        s = CleanSessionLocal()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = override_clean_db
    try:
        clean_cfg = client.get("/api/auth/config").json()
        assert clean_cfg["has_admin"] is False
        assert clean_cfg["needs_setup"] is True

        setup_res = client.post(
            "/api/auth/setup-admin",
            json={
                "username": "super_admin",
                "email": "super.admin@apnagharmitra.org",
                "password": "RootAdminPass!2026",
                "full_name": "Root System Admin",
                "business_name": "Apna Ghar Mitra Core",
            },
        )
        assert setup_res.status_code == 201
        assert setup_res.json()["role"] == "admin"
        assert setup_res.json()["username"] == "super_admin"

        # Now has_admin is True, and setup-admin is permanently closed
        after_cfg = client.get("/api/auth/config").json()
        assert after_cfg["has_admin"] is True
        assert after_cfg["needs_setup"] is False

        repeat_setup = client.post(
            "/api/auth/setup-admin",
            json={
                "username": "another_admin",
                "password": "RootAdminPass!2026",
                "full_name": "Another Admin",
            },
        )
        assert repeat_setup.status_code == 403

        # Login works with both username and email for the new admin
        admin_login = client.post(
            "/api/auth/login",
            json={"username": "super.admin@apnagharmitra.org", "password": "RootAdminPass!2026"},
        )
        assert admin_login.status_code == 200
        assert admin_login.json()["role"] == "admin"
    finally:
        app.dependency_overrides.pop(get_db, None)

