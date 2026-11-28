# APNA GHAR MITRA — RELEASE READINESS CHECKLIST

## 1. Completed Verification
- [x] **Full Repository & Audit Review**: Verified modular frontend/backend architecture, zero paid API dependencies, and [LIVE_AUDIT_REPORT.md](LIVE_AUDIT_REPORT.md).
- [x] **Backend Pytest Suite**: `7 / 7 passed` (`backend/.venv/Scripts/pytest.exe -v`) covering health, lead CRUD & duplicate protection, property matching excluding sold inventory, slot availability & double-booking prevention, reminders, sales/target math, clarification/cancel gates, and the 18-step Rahul E2E workflow.
- [x] **Frontend Build & Vitest Suite**: `tsc -b && vite build` succeeded with `0` TypeScript errors; `5 / 5` Vitest tests passed (`npm test`).
- [x] **Live Browser Audit (Desktop `1440x900`, Tablet `768x1024`, Mobile `390x844`)**: Verified all 9 routes, interactive controls, 18-step Rahul workflow, confirmation gates, and responsive layouts with `0` console errors and `0` failed network requests.
- [x] **Docker Compose Build & Runtime**: `docker compose up --build -d` built both images, both containers (`apna-ghar-mitra-backend` and `apna-ghar-mitra-frontend`) reported `(healthy)`, Nginx `/api/` proxy returned `200 OK`, and SQLite volume (`apna_ghar_sqlite_data`) persisted records across restarts and `down`/`up`.
- [x] **Security & Configuration Hygiene**:
  - `.gitignore` excludes `.env`, `.env.local`, `.env.*.local`, `*.db`, `*.sqlite`, `.venv/`, `node_modules/`, `dist/`, `.pytest_cache/`, `*.tsbuildinfo`, `*.pem`, `*.key`, `*.log`.
  - `.env.example` contains safe non-secret defaults/placeholders only; no `.env` or secret files exist in the workspace.
  - Seeded records use explicitly fictional Bhubaneswar demo data (`Demo Desk`, `@example.com`, sequential `+91-98611-220xx` / `+91-90000-110xx`), and calling displays `DEMO SIMULATION — NO REAL CALL PLACED`.
  - `/api/settings/reset-demo` is blocked outside `development`/`test` environments (`403 Forbidden`).

## 2. Remaining Blockers (Before Public Submission)
- [ ] **README Screenshots**: `docs/screenshots/` currently does not contain captured `.png` files referenced in `README.md` Section 5 (`voice-assistant.png`, `dashboard.png`, `leads-crm.png`, `properties.png`, `reports.png`). Capture and add clean UI screenshots before final submission.
- [ ] **Git Repository Initialization & Remote Push**: `.git` is not initialized yet and nothing has been pushed to GitHub (awaiting explicit user authorization).
- [ ] **Host Port `8000` Note**: During local audit, another process on the test host occupied `127.0.0.1:8000` (Docker mapped `0.0.0.0:8000->8000` cleanly); verify port `8000` is free when running `uvicorn` locally without Docker, or use `--port 8001` with `VITE_API_BASE_URL=http://127.0.0.1:8001/api`.

## 3. Exact Local Startup Commands

### Option A — Local Python + Vite
```powershell
# 1. Initialize database (from apna-ghar-mitra/backend)
cd "apna-ghar-mitra/backend"
.\.venv\Scripts\python.exe ../scripts/init_db.py
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000

# 2. Start Frontend (new terminal, from apna-ghar-mitra/frontend)
cd "apna-ghar-mitra/frontend"
npm run dev
```
Open `http://localhost:5173` (Backend Swagger UI: `http://localhost:8000/docs`).

### Option B — Docker Compose (Single Command)
```powershell
cd "apna-ghar-mitra"
docker compose up --build
```
Open `http://localhost:3000` (Backend Swagger UI: `http://localhost:8000/docs`).

## 4. Docker Verification Status
- `docker compose config -q`: **PASS**
- `docker compose up --build -d`: **PASS** (both containers healthy)
- `http://localhost:3000/api/health`: **PASS** (`status: ok`, `database_connected: true`)
- `apna_ghar_sqlite_data` volume persistence across `docker compose restart backend` and `down`/`up`: **PASS**
- Cleaned up test containers via `docker compose down`.

## 5. GitHub Publication Checklist
- [ ] Capture screenshots into `docs/screenshots/` matching `README.md` Section 5.
- [ ] Run `python scripts/init_db.py --reset` (or delete `backend/data/*.db`) before `git init` so local SQLite files stay untracked.
- [ ] Initialize git and review `git status` to ensure `.venv/`, `node_modules/`, `dist/`, `.env`, and `*.db` are ignored:
  ```bash
  cd apna-ghar-mitra
  git init
  git status
  ```
- [ ] Verify `LICENSE` (MIT) and demo-data disclosure in `README.md`.
- [ ] Create GitHub repository and push only after explicit user approval.

## 6. Demo Video Checklist (Competition Submission)
- [ ] Reset demo DB first (`python scripts/init_db.py --reset`) so Rahul is ready to be created live.
- [ ] Open `http://localhost:5173` (or `http://localhost:3000`) in Chromium/Edge with microphone enabled (or use text fallback).
- [ ] Record the 18-step end-to-end flow:
  1. Show Welcome message + Voice State badge on Voice Assistant (`/`).
  2. Speak/type: `"Mitra, Rahul ka lead add karo. Usko Patia mein 2BHK chahiye, budget 65 lakh hai."` -> show extracted entities -> **Approve & Execute**.
  3. Speak/type: `"Rahul ke liye matching properties dikhao."` -> highlight 3 exact Patia matches `<= ₹65 Lakh`.
  4. Speak/type: `"Rahul ko call karke Saturday ki site visit ke baare mein poochho."` -> point out `DEMO SIMULATION — NO REAL CALL PLACED` -> log `"Site visit requested"`.
  5. Speak/type: `"Saturday ko Rahul ke liye site visit schedule karo."` -> select `11:00 AM` -> confirm booking.
  6. Speak/type: `"Kal mujhe Rahul ko follow-up karne ki yaad dilana."` -> confirm reminder.
  7. Tour **Dashboard**, **Leads** (Rahul's activity timeline), **Appointments**, **Follow-ups**, **Sales Reports**, and **Mitra Academy**.
- [ ] Briefly demonstrate Mobile responsive layout (`390px` viewport) and explicitly state in narration that all data & calls are simulated demo data.
