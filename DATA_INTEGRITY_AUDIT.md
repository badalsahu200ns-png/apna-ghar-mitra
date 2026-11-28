# APNA GHAR MITRA — DATA INTEGRITY & REAL-WORLD BUSINESS VALIDATION AUDIT

**Audit Date:** 2026-11-27 (IST)  
**Database Inspected:** `backend/data/apna_ghar_mitra.db` (SQLite) + in-memory Pytest suites  
**Seed Profile:** `full` (Synthetic Bhubaneswar Demonstration Dataset)

---

## 1. Total Records Checked

| Entity | Seeded Count | Verification |
|---|---|---|
| Leads (`leads`) | 100 | Verified (`LD-1001` – `LD-1100`) |
| Properties (`properties`) | 60 | Verified (`PR-2001` – `PR-2060`) |
| Appointments (`appointments`) | 40 | Verified (`AP-3001` – `AP-3040`) |
| Follow-up Reminders (`reminders`) | 75 | Verified (`RM-4001` – `RM-4075`) |
| Interaction History (`interactions`) | 150 | Verified |
| Sales Consultants (`consultants`) | 12 | Verified (`CN-01` – `CN-12`) |
| Builder / Project Profiles (`builder_projects`) | 10 | Verified (`BP-01` – `BP-10`) |
| Conversions (`conversions`) | 8 | Verified (`CV-001` – `CV-008`) |
| Mitra Academy Modules (`learning_modules`) | 20 | Verified |
| **Total Records Audited** | **475** | **0 orphaned or corrupted records** |

---

## 2. Foreign-Key Integrity

Checked programmatically across all 475 records in SQLite (`PRAGMA foreign_keys=ON`):
- **Appointments -> Leads & Properties:** `0` orphaned `lead_id` (`40/40` valid) and `0` missing/orphaned `property_id` (`40/40` valid).
- **Reminders -> Leads:** `0` orphaned `lead_id` (`75/75` valid).
- **Interactions -> Leads:** `0` orphaned `lead_id` (`150/150` valid).
- **Conversions -> Leads & Properties & Consultants:** `0` orphaned `lead_id`, `0` missing `property_id`, `8/8` `Converted` leads linked to valid `Conversion` records.
- **Leads -> Consultants:** `0` orphaned `consultant_id` (`100/100` match valid `Consultant` records).
- **Properties -> Builder Projects:** `0` orphaned `project_id` (`60/60` match valid `BuilderProject` records).

---

## 3. Duplicate Records & Business Realism Findings

### Initial Inconsistencies Found During Audit
1. **50 Duplicate Synthetic Customer Names:** The initial full-dataset generator paired 50 first names with 30 last names in lockstep, causing leads `1..50` and `51..100` to share identical `customer_name` strings (50 duplicate name pairs).
2. **Incomplete Customer Journeys on Seeded `Converted` & `Site Visit Scheduled` Leads:** Initially, `8/8` `Converted` leads lacked `Appointment` and `Reminder` records, and `7/14` `Site Visit Scheduled` leads lacked an `Appointment` record because appointments and reminders were distributed via modulo strides rather than stage-aware journeys.
3. **Unchecked Codes & String Budgets in Tabular Imports:** `preview_leads_import` and `preview_properties_import` did not check duplicate `lead_code` / `property_code` within uploaded files or existing DB, and non-numeric `min_budget` strings (e.g., `"abc"`) were silently coerced to `None`.
4. **Empty File Handling:** Uploading a `0`-byte or header-only CSV returned `total_rows=0` silently instead of rejecting with a clear `400 Bad Request` error.

### Fixes Applied & Re-Verified
- Offset surname cycling in `seed_full_dataset.py` -> verified **`100 / 100` unique customer names** (`0` duplicate codes across Leads, Properties, Appointments, Reminders).
- Rebuilt appointment, reminder, and interaction seeding around stage coherence -> verified:
  - **`0`** `Converted` leads without an `Appointment`, `Reminder`, `Interaction`, or `Conversion` record (`8/8` complete end-to-end journeys).
  - **`0`** `Site Visit Scheduled` leads without a `Scheduled` `Appointment` (`14/14` matched).
  - Converted and Lost leads hold `Completed` / `Cancelled` tasks rather than stale `Pending` follow-ups.

---

## 4. Business Logic Audit Findings

- **Pending / Active Leads vs. Converted Leads:** Added `active_leads` KPI (`status not in ("Converted", "Lost")`) so pending pipeline counts exclude closed/lost leads (`86` active out of `100` total in seed).
- **Conversion Rate Denominator:** `conversions / total_leads * 100` (e.g., `8 / 100 = 8.0%`).
- **Revenue Strictly from Valid Conversion Records:** Removed the fallback to `Lead.deal_value` in `analytics_service.py` so revenue in `get_dashboard_summary`, `get_sales_analytics`, `_build_target_progress`, and `get_consultant_performance` is calculated **only** from valid `Conversion` table rows (verified by inserting an unbacked `Converted` lead in pytest and confirming revenue remained unchanged).
- **Property Matching:** Strictly filters `availability_status == "Available"`, excludes `Sold`/`Reserved`/`Rented`/`Unavailable`, and returns explicit `match_reasons` and `mismatch_notes`.
- **Follow-up Buckets:** Distinguishes `Completed`, `Overdue` (`Pending` with `due_date < today_ist`), and `Upcoming/Today` (`Pending` with `due_date >= today_ist`).
- **Consultant Performance:** Added `get_consultant_performance(db)` + `GET /api/reports/consultants` + Consultant Performance table in `ReportsPage.tsx`, calculated dynamically from linked `Lead`, `Appointment`, `Reminder`, and `Conversion` records.

---

## 5. Import Audit Results (CSV & Excel `.xlsx`)

Verified via automated tests in `backend/tests/test_dataset_and_data_management.py`:
- **Valid CSV & `.xlsx` Imports:** Preview and commit succeed cleanly with accurate row counts and provenance tracking.
- **Empty / Header-only Files:** Rejected with HTTP `400 Bad Request`.
- **Unsupported Formats (`.txt`):** Rejected with HTTP `400 Bad Request`.
- **Missing Required Columns & Invalid Budgets (`0`, negative, `"abc"`):** Flagged in `preview_rows` (`status="invalid"`) and `errors` report; excluded from commit.
- **Duplicate Customer Identifiers (`lead_code`, `phone`, `customer_name + preferred_locality`) & Duplicate `property_code`:** Detected both against existing DB records and within the uploaded file (`status="duplicate"`).
- **Partial Failures:** Valid rows in a mixed file are imported while invalid/duplicate rows are skipped and reported.
- **Repeated Import of Same File:** Second import detects previously committed rows as duplicates (`imported_count = 0`).

---

## 6. Data Safety & Security Findings

- **Non-Destructive Initialization:** Running `scripts/init_db.py` or `scripts/seed_demo.py` without `--reset` checks existing records and preserves user-entered data (`seeded: False`).
- **Explicit Reset Confirmation:** In-app `Settings -> Reset Demo Data` requires `ConfirmDialog` approval and is restricted to `development`/`test` environments (`403` otherwise); CLI reset requires `--reset`.
- **Non-Auto-Verification:** Imported or manually created leads/properties cannot auto-assign `Verified` or `Verified by Authorized Source` (`_sanitize_import_provenance` clamps to `Broker Supplied` + `Pending Verification` until explicitly updated via `PUT /api/data/provenance/{entity_type}/{entity_id}`).
- **Contact Masking in Public Demo Exports:** Fixed `export_leads_csv` in `data_management_service.py` to mask `phone` (`******9001` via `mask_phone`) and `email` (`v***@example.com` via `_mask_email`) so raw contact strings are never exposed in CSV exports.

---

## 7. Files Changed

- `backend/app/database/seed_full_dataset.py` — 100 unique customer names and stage-coherent journeys for Converted, Site Visit Scheduled, Negotiation, and Lost leads.
- `backend/app/services/analytics_service.py` — strict `Conversion`-only revenue calculation, `active_leads` KPI, and `get_consultant_performance`.
- `backend/app/api/insights_routes.py` — added `GET /api/reports/consultants`.
- `backend/app/services/data_management_service.py` — empty file rejection, strict integer validation, duplicate `lead_code`/`phone`/`property_code` detection, and masked `phone`/`email` in `export_leads_csv`.
- `frontend/src/pages/ReportsPage.tsx` — added Consultant Performance table backed by linked database records.
- `backend/tests/test_dataset_and_data_management.py` — expanded integrity, journey coherence, import edge-case, export masking, strict revenue, and consultant performance tests.

---

## 8. Tests Executed & Actual Results

- **SQLite Diagnostic & Journey Coherence Check (`backend/data/apna_ghar_mitra.db`):**
  - `UNIQUE_NAMES: 100 / 100`
  - `CONVERTED_NO_APPT: 0`, `CONVERTED_NO_REM: 0`, `SV_NO_APPT: 0`
  - `TOTAL_RECORDS: 475` (`0` FK orphans, `0` duplicate codes)
- **Backend Pytest (`backend/.venv/Scripts/pytest.exe -v`):** **13 / 13 passed** (`9.30s`)
- **Frontend Production Build (`tsc -b && vite build`):** **Passed** (`10.78s`, `0` TypeScript errors)
- **Frontend Vitest (`npm test`):** **7 / 7 passed** (`5.38s` test runtime; mocked API layer)
