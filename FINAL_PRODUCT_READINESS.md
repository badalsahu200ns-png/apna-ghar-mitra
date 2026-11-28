# APNA GHAR MITRA — FINAL PRODUCT READINESS REPORT

**Audit Date:** 2026-11-27 (IST)  
**Workspace:** `apna-ghar-mitra/`  
**Environment:** Windows 11, Python 3.11.9, Node.js, Vite 6.4.6, Docker 29.9.2 / Docker Compose v5.6.1  
**Audit Scope:** Real Estate Product Lifecycle (Phase 1), Consultant Experience (Phase 2), Voice Assistant Workflows (Phase 3), Security Audit (Phase 4), Docker Deployment Verification (Phase 5).

---

## 1. Completed Functionality

### Phase 1 — Real Estate Product Lifecycle
All 8 lifecycle stages are implemented end-to-end with verified database persistence:

| Lifecycle Stage | Implementation & Database Side Effects |
|---|---|
| **Property Discovery** | `GET /api/properties` and `PropertiesPage.tsx` support search, locality, configuration, property type, availability, transaction type, and price range filters. |
| **Property Matching** | `POST /api/properties/match` (`property_service.match_properties`) strictly filters `availability_status == "Available"`, separates exact matches from nearby alternatives, logs a `"Property Match"` `Interaction`, advances `"New"`/`"Contacted"`/`"Qualified"` leads to `"Property Matched"`, and updates `lead.last_interaction_at`. |
| **Customer Requirement Capture** | `POST /api/leads` (`lead_service.create_lead`), `LeadsPage.tsx` (with consultant and deal-value fields), and Voice `CREATE_LEAD` persist requirements, resolve `consultant_id`, enforce duplicate protection (`409 Conflict`), and log initial `"Note"` `Interaction`. |
| **Property Comparison** | Added `POST /api/properties/compare` (`property_service.compare_properties`) and side-by-side comparison UI on `PropertiesPage.tsx` (2–3 properties compared on price, ₹/sq ft, super built-up & carpet area, furnishing/facing, parking, amenities, and value highlights). |
| **Site Visit Scheduling** | `POST /api/appointments` (`appointment_service.create_appointment`) checks `Asia/Kolkata` slot conflicts (`409`), inherits `lead.assigned_agent` if omitted, advances lead status to `"Site Visit Scheduled"`, creates `"Appointment"` `Interaction` + `Notification`, and updates `lead.last_interaction_at`. Updating an appointment to `"Completed"` or `"Cancelled"` logs a status `Interaction`. |
| **Follow-up Management** | `POST /api/reminders` & `PUT /api/reminders/{id}` (`reminder_service`) manage `Overdue`, `Today`, `Upcoming`, and `Completed` buckets, sync `lead.next_follow_up_date`, and log `"Follow-up"` `Interaction` + `Notification`. |
| **Negotiation** | `PUT /api/leads/{id}` supports `"Negotiation"` stage transitions and optional `deal_value`, logging `"Status Change"` `Interaction`. |
| **Conversion / Lost Closure** | Transitioning a lead to `"Converted"` creates a `Conversion` record with resolved `consultant_id` and `deal_value` (revenue is computed strictly from `Conversion` rows). Closing a lead as `"Converted"` or `"Lost"` closes remaining `"Pending"` reminders (`Completed` / `Cancelled`) to prevent stale follow-ups. |

### Phase 2 — Consultant Experience & Assignment Consistency
- **Assignment Sync:** `lead_service._resolve_consultant`, `data_management_service.commit_leads_import`, `appointment_service.create_appointment`, and `orchestrator.handle_confirmation` synchronize `assigned_agent` and `consultant_id` consistently across leads, appointments, and conversions.
- **Seeded Consultant Distribution (`backend/data/apna_ghar_mitra.db`):** Fixed a modulo-stride bug (`i % 6 == 0` in `seed_full_dataset.py` which previously left `CN-04` and `CN-10` with `0` pending follow-ups). Updated to `i % 5 == 0` so all 12 consultants (`CN-01`–`CN-12`) carry active workload:
  - Assigned leads: `8`–`9` per consultant (`100` total)
  - Pending follow-ups: `4`–`5` per consultant (`54` active pending across consultants)
  - Appointments (non-cancelled): `2`–`4` per consultant (`37` non-cancelled / `40` total)
  - Site visits: `1`–`4` per consultant
  - Conversions & revenue: `8` conversions totaling `₹7,37,25,000` (`₹7.37 Cr`) distributed across 8 consultants (`CN-03` through `CN-10`), `0` across `CN-01`, `CN-02`, `CN-11`, `CN-12`.
- **Performance Reporting:** `GET /api/reports/consultants` (`analytics_service.get_consultant_performance`) and `ReportsPage.tsx` now expose `total_leads`, `active_leads`, `appointments`, `site_visits`, `pending_followups`, `conversions`, `conversion_rate_pct`, and `revenue`.

---

## 2. Actual Test Results

All test suites and builds were executed after the final code edits:

| Suite / Command | Outcome | Details |
|---|---|---|
| **Backend Pytest (`backend/.venv/Scripts/pytest.exe -v`)** | **17 / 17 PASSED** (`10.31s`) | `test_api_and_e2e.py` (7), `test_dataset_and_data_management.py` (6), `test_product_readiness_audit.py` (4 — Phases 1–4 end-to-end). |
| **Frontend Vitest (`npm test`)** | **7 / 7 PASSED** (`5.69s`) | `src/test/app.test.tsx` (1 file, 7 tests; mocked API layer). |
| **Frontend Production Build (`npm run build`)** | **PASSED** (`7.53s`) | `tsc -b && vite build` succeeded with `0` TypeScript errors (`dist/assets/index-aJQ8v2e7.js` 926.12 kB). |
| **DB Reset & Integrity Check (`scripts/init_db.py --reset`)** | **PASSED** | Seeded `100` leads, `60` properties, `40` appointments, `75` reminders, `150` interactions, `12` consultants, `10` builder projects, `8` conversions, `20` learning modules. |

---

## 3. Voice Workflow Findings (Phase 3)

Tested all 8 natural-language commands against `/api/assistant/message` on the seeded full dataset:

| # | Natural-Language Command | Intent | Outcome | Verified Behavior |
|---|---|---|---|---|
| 1 | `"Add a new customer looking for a 2 BHK in Patia."` | `CREATE_LEAD` | `clarification_needed` | Extracts `Patia` & `2BHK`; asks for missing `customer_name` and `max_budget` without writing to DB. |
| 2 | `"Find properties below ₹60 lakh."` | `MATCH_PROPERTIES` | `completed` | Extracts `max_budget: 6000000`; returns available properties `<= ₹60 Lakh`, excluding sold/unavailable units. |
| 3 | `"Show my pending follow-ups."` | `VIEW_FOLLOWUPS` | `completed` | Returns live pending follow-up count (`overdue` vs `today` breakdown) and task list. |
| 4 | `"Schedule a property visit for Saturday."` | `SCHEDULE_APPOINTMENT` | `clarification_needed` | Fixed preposition false-positive (`customer_name` no longer captures `"For"`). Resolves Saturday date and requests existing customer name. |
| 5 | `"Find customers who have not been contacted in seven days."` | `STALE_LEADS` | `completed` | Added `STALE_LEADS` intent + `extract_uncontacted_days` + `lead_service.find_uncontacted_leads(days=7)`; returns active uncontacted leads sorted oldest-first. |
| 6 | `"Compare two properties."` | `COMPARE_PROPERTIES` | `clarification_needed` -> `completed` | Ambiguous `"Compare two properties."` requests clarification with sample property codes; explicit request (e.g., `"Compare PR-2001 and PR-2002 properties."`) returns side-by-side metrics. |
| 7 | `"Show my monthly conversion performance."` | `SALES_REPORT` | `completed` | Added `report_period="monthly"` extraction and calls `get_sales_analytics(db, period="monthly")` + monthly target progress. |
| 8 | `"Cancel the proposed appointment."` | `CANCEL_APPOINTMENT` | `cancelled` | Cancels active `awaiting_confirmation` `SCHEDULE_APPOINTMENT` token in the session and creates `0` appointment rows in DB. |

### Voice Safety & Fallback Verification
- **Ambiguity & Confirmation Gates:** Incomplete/ambiguous commands return `clarification_needed`; all DB mutations require explicit `/api/assistant/confirm` (`requires_confirmation=True`).
- **Cancellation Safety:** Cancelling via confirmation gate (`approved=False`) or `"Cancel the proposed appointment."` leaves database tables unchanged.
- **Voice Error Fallback:** `voiceAdapter.ts` and `VoiceContext.tsx` transition cleanly to `Microphone permission required` or `Failed` on browser/network speech errors while keeping the text command input active.
- **No False Telephony Claims:** `SIMULATE_CALL` and `CallSimulatorModal.tsx` explicitly disclose `DEMO SIMULATION — NO REAL CALL PLACED`.

---

## 4. Security Findings (Phase 4)

| Area | Status | Findings & Controls Implemented / Verified |
|---|---|---|
| **Authentication & Authorization** | **Hardened (Opt-in / Prod-Enforced)** | Added HMAC-SHA256 bearer auth (`POST /api/auth/login` verified against bcrypt `User.hashed_password`) and `get_optional_auth_user` dependency across CRM, Ops, Insights, Assistant, and Data Management routes. Auth is automatically enforced when `APP_ENV=production` or `REQUIRE_AUTH=true`, while kept optional in `development`/`test` so the single-broker local demo opens without a login wall. |
| **Customer Contact Information** | **Hardened** | Unauthenticated `GET /api/leads`, `GET /api/leads/{id}`, and `GET /api/settings/profile` now mask `phone` (`******4321`) and `email` (`p***@example.com`) for all non-demo records (`data_source != "Synthetic Demo Data"`). `GET /api/data/leads/export` masks all exported phone/email columns. |
| **CORS** | **Hardened** | Explicit origin allowlist (`settings.cors_origins_list`, no wildcard `*`), restricted in `main.py` to `GET, POST, PUT, DELETE, OPTIONS` and `Authorization, Content-Type, Accept`. |
| **Input Validation** | **Hardened** | Pydantic v2 schemas validate payloads; added `min_budget <= max_budget` check on `LeadUpdate` and regex date validation (`YYYY-MM-DD`) on analytics/dashboard `start_date`/`end_date` query params (`422` instead of `500`). |
| **File Upload & Export Security** | **Hardened** | Added 5 MB upload size cap (`413`), 5,000-row cap, `.xlsx` ZIP magic-byte check (`b"PK"`), guaranteed `wb.close()`, and CSV formula injection neutralization (`=`, `+`, `-`, `@`, `\t`, `\r` prefixed with `'`) in exports. |
| **SQL Injection Exposure** | **Clean** | All queries use SQLAlchemy ORM bound parameters (verified `' OR '1'='1` search returns `200 []`). |
| **Environment Variables & Demo Data** | **Clean** | No `.env` or secret files committed; `.gitignore` excludes `.env`, `*.db`, `.venv/`, `node_modules/`, `dist/`. `/api/settings/reset-demo` returns `403 Forbidden` outside `development`/`test`. |

---

## 5. Docker Status (Phase 5)

Verified live against **Docker Desktop 29.9.2 / Compose v5.6.1** starting from a **clean empty volume** (`docker compose down -v`):

- **Image Build (`docker compose up --build -d`):** Both `apna-ghar-mitra-backend` (`python:3.11-slim`) and `apna-ghar-mitra-frontend` (`node:22-alpine` -> `nginx:alpine`) built cleanly (`exit code 0`).
- **Clean Startup from Empty Database:** On first boot with an empty `apna_ghar_sqlite_data` volume, FastAPI lifespan initialized SQLite tables and seeded `100` leads, `60` properties, `40` appointments, `75` reminders, `150` interactions, `12` consultants, `10` builder projects, `8` conversions, and `20` learning modules.
- **Health Endpoints & Connectivity:**
  - `GET http://localhost:8000/api/health` -> `200 OK` (`database_connected: true`, `timezone: Asia/Kolkata`).
  - `GET http://localhost:3000/` -> `200 OK` (React bundle served by Nginx).
  - `GET http://localhost:3000/api/health` (Nginx `/api/` -> FastAPI proxy) -> `200 OK` (`database_connected: true`).
- **Database Persistence:** Created `LD-1101` (`Docker Persist Audit Lead`, `consultant_id=2`) via `http://localhost:3000/api/leads`, verified survival across `docker compose restart backend` AND full `docker compose down` / `docker compose up -d`. Cleaned up test stack afterwards (`docker compose down -v`).
- **README Alignment:** `README.md` local and Docker commands match verified behavior; minor note: `README.md` Section 4 still mentions "10 structured training modules" while full seed loads 20, and Section 5 references `docs/screenshots/*.png` which are not yet captured.

---

## 6. Remaining Blockers

1. **Production Auth Login UI & Multi-User RBAC:** Backend enforces mandatory Bearer authentication when `APP_ENV=production` or `REQUIRE_AUTH=true` (`POST /api/auth/login`), **but the React frontend does not yet include a login screen or token storage/refresh flow**. Enabling `REQUIRE_AUTH=true` in production requires adding a frontend sign-in flow and per-consultant role/record scoping.
2. **Missing `docs/screenshots/*.png` Assets:** `README.md` Section 5 links 5 screenshot paths under `docs/screenshots/`, which does not currently exist in the repository.
3. **Production Secret & Database Migration Hygiene:** Default `AUTH_SECRET_KEY` in `config.py` is a development placeholder and must be overridden via environment secret in production; SQLite is single-node (`DATABASE_URL` should migrate to PostgreSQL with Alembic migrations for multi-user cloud hosting).
4. **Browser Web Speech API Dependency:** Live microphone transcription relies on browser-native `SpeechRecognition` (Chromium/Edge) and external browser speech services; regional Indian accents/languages depend on OS/browser packs (text input fallback is always functional).

---

## 7. Recommended Release Priorities

1. **P0 — Before Any Public/Internet Deployment:**
   - Add frontend login modal/page wired to `POST /api/auth/login` + `Authorization: Bearer` header injection, and deploy with `APP_ENV=production`, `REQUIRE_AUTH=true`, a strong `AUTH_SECRET_KEY`, HTTPS/TLS termination, and API rate limiting.
2. **P1 — Before Repository / Competition Submission:**
   - Capture the 5 UI screenshots into `docs/screenshots/` and update the `README.md` academy module count (`10` -> `20`).
   - Initialize `.git` cleanly (excluding `backend/data/*.db`, `.venv/`, `node_modules/`, `dist/`) only upon explicit user approval.
3. **P2 — Scale & Telephony Readiness:**
   - Migrate `DATABASE_URL` from SQLite to managed PostgreSQL with Alembic versioned migrations.
   - Implement a production `TelephonyAdapter` (click-to-call / WhatsApp Business API) and optional server-side STT adapter (IndicWhisper / Bhashini) while keeping the confirmation gate intact.
