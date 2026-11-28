# APNA GHAR MITRA — LIVE APPLICATION AUDIT REPORT

**Audit Date:** 2026-11-27 (IST)  
**Environment:** Windows, Python 3.11.9, Node.js v26.13.0, npm 11.20.0, Docker 29.9.2 / Compose v5.6.1  
**Audited URLs:** Frontend `http://127.0.0.1:5173/` • Backend `http://127.0.0.1:8001/api`

---

## 1. Application Startup Result

- **Database Initialization (`scripts/init_db.py --reset`):** Passed — initialized SQLite schema and seeded 21 leads, 22 fictional Bhubaneswar properties, 11 appointments, 12 follow-up reminders, monthly/quarterly sales targets, interactions, notifications, and 10 Mitra Academy modules.
- **Backend Server (`uvicorn`):** Port `8000` was already occupied on this host (`WinError 10048`), so the audit backend instance was started on `127.0.0.1:8001` (`Application startup complete`). All API calls returned `200 OK` with zero unhandled exceptions or stack traces in server logs.
- **Frontend Server (`vite`):** Started cleanly on `http://127.0.0.1:5173/` (`VITE v6.4.6 ready in 397 ms`) targeting `VITE_API_BASE_URL=http://127.0.0.1:8001/api`.
- **Console & Network Errors:** `0` browser console errors, `0` uncaught page errors, and `0` failed network requests (`>= 400`) observed across all audited pages and workflows.

---

## 2. Browser Testing Result (All 9 Modules)

| Section | Status | Verified Functionality |
|---|---|---|
| 1. Voice Assistant (`/`) | PASS | Central mic button, language selector, Voice Reply toggle, New Session, text input fallback, quick prompt chips, confirmation gate, inline results |
| 2. Dashboard (`/dashboard`) | PASS | Real DB KPIs (`21` leads -> `22` after workflow, `20` active properties, `6` -> `7` site visits, `₹2.53 Cr` closed revenue), Monthly Target Progress, Pipeline Snapshot, Alerts |
| 3. Leads (`/leads`) | PASS | Search (`Arjun`), Stage (`Qualified`) & Locality (`Patia`) filters, Add Lead modal validation, Lead Detail modal & timeline, responsive mobile cards |
| 4. Properties (`/properties`) | PASS | `22` listings loaded, filters (`Patia` + `2BHK` + `Available` -> 5), Match Finder modal, Property Details modal |
| 5. Appointments (`/appointments`) | PASS | Tabs (`Upcoming`, `Completed`, `Cancelled`, `All`), Schedule Visit modal with live `Asia/Kolkata` slot availability |
| 6. Follow-ups (`/followups`) | PASS | `12` initial reminders, buckets (`All`, `Overdue`, `Today`, `Upcoming`, `Completed`), priority filter (`High`) |
| 7. Sales Reports (`/reports`) | PASS | Period filters (`All Time`, `This Month`, `This Quarter`), Configure Targets modal, all 6 Recharts visualizations rendered (`20` Recharts SVGs) |
| 8. Mitra Academy (`/academy`) | PASS | `10` modules (`2` completed), search (`RERA`), category filter (`Negotiation Skills`), Lesson & Quiz modal |
| 9. Settings (`/settings`) | PASS | Demo profile (`Aarav Mohanty`), language & speech speed persistence (`PUT /api/settings/profile` `200 OK`) |

---

## 3. Functional Workflow Result (18-Step Rahul Journey)

Executed end-to-end in the live browser using UI controls only (no direct DB insertion):

1. **Create Lead via Voice Assistant:** Typed `"Mitra, Rahul ka lead add karo. Usko Patia mein 2BHK chahiye, budget 65 lakh hai."` -> extracted `Rahul`, `Patia`, `2BHK`, `₹65 Lakh` -> confirmation gate displayed -> clicked **Approve & Execute** -> created `LD-1022` (`Rahul`). **PASS**
2. **Verify in CRM & Dashboard:** Confirmed `Rahul (LD-1022)` in `/leads` (`22` rows) and Total Leads `22` on `/dashboard`. **PASS**
3. **Matching Properties:** Submitted `"Rahul ke liye matching properties dikhao."` -> returned the 3 exact Patia `2BHK` available units `<= ₹65 Lakh` (`Maitri Palm 2BHK Corner Flat` ₹58.50L, `GreenView Residency 2BHK` ₹62L, `Utkal Enclave Smart 2BHK` ₹64.50L), excluding sold/over-budget units. **PASS**
4. **Simulated Customer Call:** Submitted `"Rahul ko call karke Saturday ki site visit ke baare mein poochho."` -> authorized confirmation gate -> Customer Calling Simulator modal displayed `DEMO SIMULATION — NO REAL CALL PLACED` -> selected `"Site visit requested"`, added notes, clicked **Save Call Outcome** -> `"Simulated Call Logged"` toast confirmed. **PASS**
5. **Schedule Saturday Site Visit:** Submitted `"Saturday ko Rahul ke liye site visit schedule karo."` -> selected available `11:00 AM` slot (`28 Nov 2026`) -> clicked **Approve & Execute** -> confirmed `AP-3012` on `/appointments`. **PASS**
6. **Follow-up Reminder:** Submitted `"Kal mujhe Rahul ko follow-up karne ki yaad dilana."` -> approved confirmation gate -> confirmed `RM-4013` on `/followups`. **PASS**
7. **Updated Reports & Dashboard Metrics:** Verified `/reports` and `/dashboard` reflected `22` Total Leads (`16` qualified), `7` Site Visits, `11` Pending Follow-ups, `12` Property Matches, and Rahul entries across Recent Leads, Upcoming Visits, and Follow-up Alerts. **PASS**

---

## 4. Voice Testing Result

- **Language Switching:** Verified switching across `Hindi`, `English (India)`, and `Hinglish`. **PASS**
- **Microphone Permission & Speech Recognition Handling:** Clicking the central microphone button transitioned the state badge to `Voice: Listening` (with active stop/cancel controls), and when the Chromium webview Web Speech API reported a network unavailability error (`network`), the UI transitioned cleanly to `Voice: Failed` with an accessible dismissible alert (`"Browser speech service encountered a network issue. Please use text input or retry."`) while keeping text input active. **PASS**
- **Text Input Fallback:** Full 18-step workflow executed cleanly via text input fallback. **PASS**
- **Incomplete Command Guard:** `"Rahul ka lead add karo"` triggered `clarification_needed` asking for missing locality/configuration/budget without creating any record. **PASS**
- **Confirmation Cancellation Gate:** `"Mitra, TestCancel ka lead add karo..."` followed by clicking **Cancel** aborted execution cleanly with zero DB writes. **PASS**

---

## 5. Mobile & Tablet Responsiveness Result

Tested at **Desktop (`1440x900`)**, **Tablet (`768x1024`)**, and **Mobile (`390x844`)**:
- Desktop sidebar collapses cleanly into mobile top hamburger drawer + mobile bottom navigation bar (`55.5px` height, 5 primary tabs).
- Voice Assistant, Dashboard, Properties, Appointments, Follow-ups, Sales Reports, Mitra Academy, and Settings stack cleanly at `375px` content width inside the `390px` mobile viewport with zero horizontal page overflow.
- Following the initial audit fixes, `/leads` renders dedicated mobile cards (`md:hidden`) so all 5 lead action buttons fit cleanly within `390px` width without horizontal table scrolling.

---

## 6. Backend and Frontend Test Results

- **Backend Pytest (`backend/.venv/Scripts/pytest.exe -v`):** **7 / 7 passed** (`4.09s`) after all edits.
- **Frontend Production Build (`npm run build`):** `tsc -b && vite build` succeeded cleanly (`8.82s`).
- **Frontend Vitest (`npm test`):** **5 / 5 passed** (`2.46s` test runtime; mocked API client) after responsive UI updates.

---

## 7. Docker Verification Result

- `docker compose config -q`: **PASS** (`docker-compose.yml` validated cleanly).
- `docker compose up --build -d`: **PASS** — both `apna-ghar-mitra-backend` (`8000->8000`) and `apna-ghar-mitra-frontend` (`3000->80`) built cleanly and reached `(healthy)` status.
- **Nginx -> FastAPI Proxy Connectivity (`http://localhost:3000/api/health`):** **PASS** (`{"status":"ok","database_connected":true,"timezone":"Asia/Kolkata"}`).
- **SQLite Volume Persistence (`apna_ghar_sqlite_data`):** **PASS** — verified test lead creation via `http://localhost:3000/api/leads`, `docker compose restart backend`, and full `docker compose down` / `up` cycle retained data cleanly.

---

## 8. Bugs Found

1. **Floating "Ask Mitra" FAB overlapping bottom-right UI controls:** On Desktop and Mobile, bottom-most buttons (`Reset Demo Data`, `Mark Completed`, `Open Lesson & Quiz`, and bottom-right table actions) could overlap the fixed bottom-right FAB when scrolled to the bottom.
2. **Customer Calling Simulator modal fold (`1440x900`):** `Cancel` and `Save Call Outcome` buttons sat slightly below the initial modal viewport fold on `1440x900`.
3. **Mobile/Tablet Leads table horizontal overflow:** On `390x844`, the multi-column Leads `<table>` (`~863px` wide) required horizontal scrolling inside its card container to reach action icons.
4. **Mobile drawer `<nav>` accessibility label:** The slide-out mobile drawer `<nav>` lacked an explicit `aria-label`.

---

## 9. Bugs Fixed

1. **`AppShell.tsx` FAB clearance & mobile positioning:** Increased `<main>` bottom padding (`pb-36 lg:pb-24`) and adjusted FAB bottom offset (`bottom-16 lg:bottom-5 right-4 lg:right-5`). Re-verified on `/settings` at `1440x900` (`57px` vertical gap between `Reset Demo Data` and `Ask Mitra`, zero overlap).
2. **`CallSimulatorModal.tsx` compact spacing:** Tightened vertical spacing and card padding so both `Cancel` and `Save Call Outcome` fit completely inside the modal and `1440x900` viewport without scrolling (verified via bounding boxes).
3. **`LeadsPage.tsx` responsive mobile cards:** Added a dedicated `md:hidden` mobile card layout alongside the `hidden md:block` desktop table. Verified at `390x844` that all 5 lead action buttons (`Match`, `Call`, `Details`, `Edit`, `Delete`) render inside `390px` with zero horizontal scroll.
4. **`AppShell.tsx` mobile drawer accessibility:** Added `aria-label="Mobile drawer navigation"` to the mobile drawer `<nav>` (verified in live DOM).

---

## 10. Remaining Limitations

- **Web Speech API Browser & Network Dependency:** Browser-native `SpeechRecognition` / `webkitSpeechRecognition` depends on Chromium/Edge support and online speech service reachability; regional Indian languages (`Odia`, `Bengali`, `Marathi`, `Tamil`) depend on OS/browser speech packs. Text input fallback is always available.
- **Simulated Calling & Local Calendar:** No real telephony, SMS, or WhatsApp dispatch occurs (`DEMO SIMULATION — NO REAL CALL PLACED`).

---

## 11. Final Run Instructions

### Local Development
```powershell
# 1. Initialize database (if needed)
cd "apna-ghar-mitra"
.\backend\.venv\Scripts\python.exe scripts/init_db.py

# 2. Start Backend (Terminal 1)
cd "apna-ghar-mitra/backend"
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000

# 3. Start Frontend (Terminal 2)
cd "apna-ghar-mitra/frontend"
npm run dev
```
Open `http://localhost:5173` (ensure port `8000` is free, or set `VITE_API_BASE_URL` if running backend on another port).

### Docker (Once Docker Desktop is Running)
```powershell
cd "apna-ghar-mitra"
docker compose up --build
```
Open `http://localhost:3000` (Frontend) and `http://localhost:8000/docs` (Backend Swagger).
