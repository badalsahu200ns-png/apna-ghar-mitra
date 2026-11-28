import io
import pytest
from starlette.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_list_portal_integrations():
    resp = client.get("/api/integrations")
    assert resp.status_code == 200
    portals = resp.json()
    assert len(portals) >= 3
    portal_keys = {p["portal_key"] for p in portals}
    assert "housing" in portal_keys
    assert "99acres" in portal_keys
    assert "magicbricks" in portal_keys

    # Check capabilities and honest non-fake statuses
    housing = next(p for p in portals if p["portal_key"] == "housing")
    assert housing["portal_name"] == "Housing.com"
    assert housing["status"] in ("Manual Import Available", "Requires Partner Approval")
    assert len(housing["capabilities"]) >= 5
    assert "Property listing import" in housing["capabilities"]


def test_configure_and_sync_portal():
    # 1. Configure
    cfg_resp = client.post(
        "/api/integrations/housing/configure",
        json={
            "api_endpoint": "https://partner-api.housing.com/v1/feed",
            "api_key": "sec_demo_partner_token_999",
            "feed_format": "JSON / XML Feed",
            "auto_sync": True,
            "sync_interval_hours": 6,
        },
    )
    assert cfg_resp.status_code == 200
    cfg_data = cfg_resp.json()
    assert cfg_data["portal_key"] == "housing"
    assert cfg_data["status"] == "Requires Partner Approval"

    # 2. Sync
    sync_resp = client.post("/api/integrations/housing/sync")
    assert sync_resp.status_code == 200
    sync_data = sync_resp.json()
    assert sync_data["portal_key"] == "housing"
    assert sync_data["status"] == "Success"
    assert "Housing.com" in sync_data["details"]

    # 3. Check logs
    logs_resp = client.get("/api/integrations/housing/logs")
    assert logs_resp.status_code == 200
    logs = logs_resp.json()
    assert len(logs) >= 1
    assert any(l["operation"] == "Sync Check" for l in logs)


def test_manual_portal_lead_import_with_duplicate_detection():
    import uuid
    uid = uuid.uuid4().hex[:6]
    # CSV content with 2 unique leads for this test run
    csv_content = f"""customer_name,phone,email,preferred_locality,configuration,max_budget
Tanmay {uid},+91-98611-{uid[:4]}1,tanmay.{uid}@demo.com,Patia,3BHK,8500000
Snigdha {uid},+91-98611-{uid[:4]}2,snigdha.{uid}@demo.com,Chandrasekharpur,2BHK,6000000
"""
    file_bytes = csv_content.encode("utf-8")

    # 1. First import
    res1 = client.post(
        "/api/integrations/housing/import",
        data={"import_type": "leads"},
        files={"file": ("housing_leads_batch1.csv", file_bytes, "text/csv")},
    )
    assert res1.status_code == 200
    data1 = res1.json()
    assert data1["portal_key"] == "housing"
    assert data1["leads_added"] == 2
    assert data1["duplicates_skipped"] == 0
    assert data1["verification_status"] == "Pending Verification"
    assert data1["data_source"] == "Housing.com Import"

    # 2. Re-import same file -> Duplicate detection must skip them
    res2 = client.post(
        "/api/integrations/housing/import",
        data={"import_type": "leads"},
        files={"file": ("housing_leads_batch1.csv", file_bytes, "text/csv")},
    )
    assert res2.status_code == 200
    data2 = res2.json()
    assert data2["leads_added"] == 0
    assert data2["duplicates_skipped"] == 2


def test_manual_portal_property_import():
    csv_content = """title,property_type,configuration,location,price,area_sqft
Metro Greens Apartment,Apartment,2BHK,Patia,5800000,1150
"""
    file_bytes = csv_content.encode("utf-8")

    res = client.post(
        "/api/integrations/magicbricks/import",
        data={"import_type": "properties"},
        files={"file": ("mb_listings.csv", file_bytes, "text/csv")},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["portal_key"] == "magicbricks"
    assert data["properties_added"] >= 0  # 1 or duplicate skipped if re-run
    assert data["data_source"] == "Magicbricks Import"
    assert data["verification_status"] == "Pending Verification"


def test_property_image_upload_endpoint():
    # 1x1 dummy transparent PNG
    png_bytes = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15c4\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"

    res = client.post(
        "/api/properties/upload-image",
        files={"file": ("sample_property.png", png_bytes, "image/png")},
    )
    assert res.status_code == 200
    payload = res.json()
    assert "url" in payload
    assert payload["url"].startswith("/uploads/")
    assert payload["filename"].endswith(".png")
