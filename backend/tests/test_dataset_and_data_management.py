import io
import os
import sys
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from openpyxl import Workbook
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))
os.environ["APP_ENV"] = "test"
os.environ["REQUIRE_AUTH"] = "false"

from app.core.config import settings
from app.database.seed import seed_database
from app.database.session import Base, get_db
from app.main import app
from app.models.entities import Appointment, Conversion, Interaction, Lead, Property, Reminder


@pytest.fixture()
def full_client():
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


def test_full_dataset_counts_and_foreign_key_relationships(full_client):
    client, SessionMaker = full_client
    overview = client.get("/api/data/overview").json()
    counts = overview["counts"]

    assert counts["leads"] == 100
    assert counts["properties"] == 60
    assert counts["appointments"] == 40
    assert counts["reminders"] == 75
    assert counts["interactions"] == 150
    assert counts["consultants"] == 12
    assert counts["builder_projects"] == 10
    assert counts["learning_modules"] == 20
    assert counts["conversions"] >= 8

    # Verify all provenance labels on seeded records are Synthetic Demo Data
    assert overview["lead_provenance"] == {"Synthetic Demo Data": 100}
    assert overview["property_provenance"] == {"Synthetic Demo Data": 60}

    # Verify all 100 customer names are unique and Converted / Site Visit Scheduled journeys are coherent
    db = SessionMaker()
    try:
        all_leads = db.query(Lead).all()
        assert len({l.customer_name for l in all_leads}) == 100

        converted_leads = [l for l in all_leads if l.status == "Converted"]
        assert len(converted_leads) == counts["conversions"]
        for cl in converted_leads:
            assert cl.conversion is not None
            assert cl.conversion.deal_value > 0
            assert len(cl.interactions) >= 1
            assert len(cl.appointments) >= 1
            assert len(cl.reminders) >= 1

        sv_leads = [l for l in all_leads if l.status == "Site Visit Scheduled"]
        assert len(sv_leads) == 14
        for sv in sv_leads:
            assert any(a.status == "Scheduled" for a in sv.appointments)

        for appt in db.query(Appointment).all():
            assert appt.lead is not None
            assert appt.property is not None

        for rem in db.query(Reminder).all():
            assert rem.lead is not None

        for inter in db.query(Interaction).all():
            assert inter.lead is not None

        # Ensure non-destructive re-seed preserves user-entered records
        user_lead = Lead(
            lead_code="LD-USER-1",
            customer_name="Preserved User Lead",
            preferred_locality="Patia",
            max_budget=6200000,
        )
        db.add(user_lead)
        db.commit()

        res = seed_database(db, force_reset=False, profile="full")
        assert res["seeded"] is False
        assert db.query(Lead).filter(Lead.lead_code == "LD-USER-1").first() is not None
    finally:
        db.close()


def test_csv_import_validation_duplicates_and_non_auto_verification(full_client):
    client, _ = full_client

    csv_content = (
        "customer_name,phone,preferred_locality,configuration,min_budget,max_budget,data_source,source_name\n"
        "Valid Broker Buyer,+91-98611-99001,Patia,2BHK,5500000,6400000,Verified by Authorized Source,Fake Auto Verify\n"
        "Valid Broker Buyer,+91-98611-99001,Patia,2BHK,5500000,6400000,Broker Supplied,Duplicate Row\n"
        "X,,Patia,2BHK,5000000,0,Broker Supplied,Invalid Row\n"
    ).encode("utf-8")

    # Preview
    prev = client.post(
        "/api/data/leads/preview",
        files={"file": ("leads_test.csv", csv_content, "text/csv")},
    )
    assert prev.status_code == 200
    body = prev.json()
    assert body["total_rows"] == 3
    assert body["valid_count"] == 1
    assert body["duplicate_count"] == 1
    assert body["error_count"] == 1

    # Commit import
    commit = client.post(
        "/api/data/leads/import",
        files={"file": ("leads_test.csv", csv_content, "text/csv")},
    )
    assert commit.status_code == 200
    c_body = commit.json()
    assert c_body["imported_count"] == 1
    assert c_body["skipped_duplicates"] == 1
    assert c_body["error_count"] == 1

    # Confirm non-auto-verification clamped 'Verified by Authorized Source' -> 'Broker Supplied' + 'Pending Verification'
    imported_leads = client.get("/api/leads", params={"search": "Valid Broker Buyer"}).json()
    assert len(imported_leads) == 1
    lead = imported_leads[0]
    assert lead["data_source"] == "Broker Supplied"
    assert lead["verification_status"] == "Pending Verification"

    # Explicit authorized provenance update sets Verified + verification_date
    prov = client.put(
        f"/api/data/provenance/lead/{lead['id']}",
        json={
            "data_source": "Verified by Authorized Source",
            "verification_status": "Verified",
            "source_name": "Authorized Compliance Desk",
        },
    )
    assert prov.status_code == 200
    assert prov.json()["verification_status"] == "Verified"
    assert prov.json()["verification_date"] is not None

    # CSV export masks raw phone and email while preserving provenance columns
    exp = client.get("/api/data/leads/export")
    assert exp.status_code == 200
    assert "Valid Broker Buyer" in exp.text
    assert "Verified by Authorized Source" in exp.text
    assert "+91-98611-99001" not in exp.text
    assert "******9001" in exp.text


def test_import_edge_cases_empty_unsupported_repeated_and_duplicate_codes(full_client):
    client, _ = full_client

    # Empty 0-byte file
    empty_res = client.post("/api/data/leads/preview", files={"file": ("empty.csv", b"", "text/csv")})
    assert empty_res.status_code == 400

    # Header-only CSV
    header_only = client.post(
        "/api/data/leads/preview",
        files={"file": ("headers.csv", b"customer_name,preferred_locality,max_budget\n", "text/csv")},
    )
    assert header_only.status_code == 400

    # Unsupported format
    bad_fmt = client.post("/api/data/leads/preview", files={"file": ("notes.txt", b"hello", "text/plain")})
    assert bad_fmt.status_code == 400

    # Invalid non-numeric budget + duplicate lead_code + partial failure + repeated import
    batch_csv = (
        "lead_code,customer_name,phone,preferred_locality,configuration,min_budget,max_budget\n"
        "LD-9901,Batch Buyer One,+91-98611-77001,Patia,2BHK,5000000,6200000\n"
        "LD-9902,Batch Buyer Two,+91-98611-77002,Khandagiri,3BHK,7000000,8500000\n"
        "LD-1001,Dup Code Buyer,+91-98611-77003,Patia,2BHK,5000000,6000000\n"
        "LD-9904,Bad Budget Buyer,+91-98611-77004,Patia,2BHK,abc,6000000\n"
    ).encode("utf-8")

    first_import = client.post("/api/data/leads/import", files={"file": ("batch.csv", batch_csv, "text/csv")}).json()
    assert first_import["imported_count"] == 2
    assert first_import["skipped_duplicates"] == 1
    assert first_import["error_count"] == 1

    # Repeated import of the exact same file skips previously imported rows as duplicates
    second_import = client.post("/api/data/leads/import", files={"file": ("batch.csv", batch_csv, "text/csv")}).json()
    assert second_import["imported_count"] == 0
    assert second_import["skipped_duplicates"] == 3
    assert second_import["error_count"] == 1

    # Duplicate property_code detection in property import
    prop_csv = (
        "property_code,title,property_type,configuration,location,price,area_sqft\n"
        "PR-2001,Unique Title Dup Code,Apartment,2BHK,Patia,6100000,1100\n"
    ).encode("utf-8")
    prop_prev = client.post("/api/data/properties/preview", files={"file": ("pdup.csv", prop_csv, "text/csv")}).json()
    assert prop_prev["duplicate_count"] == 1
    assert prop_prev["valid_count"] == 0


def test_business_logic_revenue_only_from_conversions_and_consultant_perf(full_client):
    client, SessionMaker = full_client

    dash_before = client.get("/api/dashboard/summary").json()
    rev_before = dash_before["kpis"]["revenue"]
    assert dash_before["kpis"]["active_leads"] == 100 - 8 - 6  # excludes Converted (8) and Lost (6)

    # Insert a Converted lead WITHOUT a Conversion record; strict revenue calculation must ignore stray deal_value
    db = SessionMaker()
    try:
        stray = Lead(
            lead_code="LD-STRAY-1",
            customer_name="Stray Unbacked Lead",
            preferred_locality="Patia",
            assigned_agent="Unassigned",
            status="Converted",
            deal_value=9900000,
        )
        db.add(stray)
        db.commit()
    finally:
        db.close()

    dash_after = client.get("/api/dashboard/summary").json()
    assert dash_after["kpis"]["revenue"] == rev_before

    # Consultant performance endpoint returns metrics for all 12 consultants
    perf = client.get("/api/reports/consultants").json()
    assert len(perf) == 12
    assert sum(p["total_leads"] for p in perf) == 100  # unassigned stray lead isn't counted under consultants
    assert sum(p["revenue"] for p in perf) == rev_before


def test_excel_property_import_and_export(full_client):
    client, _ = full_client

    wb = Workbook()
    ws = wb.active
    ws.append(["title", "property_type", "configuration", "location", "price", "area_sqft", "data_source"])
    ws.append(["Excel Patia 3BHK", "Apartment", "3BHK", "Patia", 8400000, 1520, "Builder Supplied"])
    ws.append(["Bad Row", "Apartment", "2BHK", "", 0, 1000, "Broker Supplied"])

    buf = io.BytesIO()
    wb.save(buf)
    xlsx_bytes = buf.getvalue()

    prev = client.post(
        "/api/data/properties/preview",
        files={"file": ("props.xlsx", xlsx_bytes, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert prev.status_code == 200
    assert prev.json()["valid_count"] == 1
    assert prev.json()["error_count"] == 1

    commit = client.post(
        "/api/data/properties/import",
        files={"file": ("props.xlsx", xlsx_bytes, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert commit.status_code == 200
    assert commit.json()["imported_count"] == 1

    exp = client.get("/api/data/properties/export")
    assert exp.status_code == 200
    assert "Excel Patia 3BHK" in exp.text


def test_dashboard_dynamic_filters_matching_appointments_and_followups(full_client):
    client, _ = full_client

    # Unfiltered dashboard reflects 100 leads & 60 properties
    dash_all = client.get("/api/dashboard/summary").json()
    assert dash_all["kpis"]["total_leads"] == 100
    assert dash_all["kpis"]["total_properties"] == 60
    assert dash_all["kpis"]["conversions"] >= 8
    assert dash_all["kpis"]["conversion_rate_pct"] > 0

    # Filter by locality & consultant & stage
    dash_patia = client.get("/api/dashboard/summary", params={"locality": "Patia"}).json()
    assert 0 < dash_patia["kpis"]["total_leads"] < 100
    assert dash_patia["kpis"]["total_properties"] < 60

    dash_aarav = client.get("/api/dashboard/summary", params={"consultant": "Aarav Mohanty", "stage": "Qualified"}).json()
    assert dash_aarav["kpis"]["total_leads"] == dash_aarav["kpis"]["qualified_leads"]

    # Property matching, appointment creation, and follow-up creation on full dataset
    match = client.post(
        "/api/properties/match",
        json={"preferred_locality": "Patia", "configuration": "2BHK", "max_budget": 6500000},
    ).json()
    assert len(match["exact_matches"]) == 3

    leads = client.get("/api/leads").json()
    lead_id = leads[0]["id"]
    appt = client.post(
        "/api/appointments",
        json={
            "lead_id": lead_id,
            "appointment_date": "2026-12-19",
            "start_time": "11:00",
            "meeting_location": "Patia Site Office",
            "appointment_type": "Property Site Visit",
        },
    )
    assert appt.status_code == 201

    rem = client.post(
        "/api/reminders",
        json={"lead_id": lead_id, "title": "Full dataset test reminder", "due_date": "2026-12-01", "due_time": "11:00"},
    )
    assert rem.status_code == 201
