# APNA GHAR MITRA

**Your Voice-First Real Estate Business Partner**  
*"One person. One voice. An entire real estate business operation."*

> **Demo Data & Simulation Disclosure**: All customer leads, phone numbers, Bhubaneswar property listings, builder projects, consultants, simulated telephone calls, and calendar slots seeded in development/demo mode are **fictional demonstration data**. No real telephone calls, SMS messages, or WhatsApp messages are sent, and no paid external AI or telephony API keys are required. Synthetic demo seeding and one-click demo sessions are **disabled when `APP_ENV=production`**.

---

## 1. Product Overview

Apna Ghar Mitra is a full-stack, database-backed, voice-first business operating system built for solo real estate professionals and small brokerages in India. Through natural Hindi, Hinglish, and English voice commands (with an always-available text fallback), a consultant can capture buyer requirements, match and compare verified inventory, run simulated customer calls, schedule conflict-free `Asia/Kolkata` site visits, manage follow-ups, track consultant and monthly conversion performance, and learn Indian real estate best practices.

## 2. Problem & Solution

- **Problem:** Independent property consultants and channel partners juggle buyer discovery, inventory tracking, site visits, follow-ups, and sales targets across fragmented spreadsheets and chat apps—causing missed follow-ups, double-booked site visits, inconsistent consultant handoffs, and lost deals.
- **Solution:** A unified voice-first CRM & operations platform with a 9-stage deterministic intent/confirmation pipeline, strict available-only property matching & side-by-side comparison, slot-conflict prevention, role-based bearer authentication, CSV/Excel import-export with data provenance tracking, and live SQL business intelligence.

## 3. Key Features

- **Secure Consultant Portal & RBAC**: Branded login/registration UI (`LoginPage`), HMAC-SHA256 Bearer authentication (`POST /api/auth/login`, `/api/auth/register`, `/api/auth/me`), automatic `401` session-expiration redirect, role-based access control (`admin`, `manager`, `consultant`), contact masking for non-demo leads on unauthenticated endpoints, and dev-only Demo Mode (`disabled in production`).
- **Mitra Voice Assistant**: Central microphone control with 9 explicit UI states, multilingual deterministic intent parsing (Hindi, Hinglish, English, Odia/regional script detection), clarification prompts for ambiguous commands, confirmation gates before DB mutations, cancellation safety, and text-input fallback.
- **Smart Lead CRM & Lifecycle**: Full CRUD, duplicate protection, stage pipeline (`New` -> `Contacted` -> `Qualified` -> `Property Matched` -> `Site Visit Scheduled` -> `Negotiation` -> `Converted` / `Lost`), consultant assignment sync, and interaction timeline.
- **Property Inventory, Matching & Comparison**: Full CRUD, deterministic matching excluding `Sold`/`Reserved`/`Unavailable` inventory, and side-by-side comparison (`POST /api/properties/compare`) evaluating price, ₹/sq ft, super built-up vs carpet area, and amenities.
- **Customer Calling Simulator**: Explicitly labeled (`DEMO SIMULATION — NO REAL CALL PLACED`) interactive calling workflow behind a modular `TelephonyAdapter`.
- **Appointments & Site Visits**: `Asia/Kolkata` slot availability checking, double-booking prevention, and automated lead timeline updates.
- **Follow-up & Reminder Manager**: `Overdue`, `Today`, `Upcoming`, and `Completed` buckets with priority filtering and in-app notifications.
- **Sales Reports & Consultant Analytics**: Dynamic SQL KPIs, configurable Monthly/Quarterly targets, 6 Recharts visualizations, and 12-consultant performance reporting (`GET /api/reports/consultants`).
- **Data Management & Provenance**: `.csv` / `.xlsx` preview & commit import with duplicate/validation checks, formula-injection-safe CSV exports, and source/verification audit tracking.
- **Mitra Academy**: 20 structured real estate training modules with interactive quizzes and educational disclaimers.

## 4. Technology Stack

- **Frontend**: React 18, TypeScript, Vite 6, Tailwind CSS, Lucide React, React Router, TanStack Query, React Hook Form + Zod, Recharts, Web Speech API (`SpeechRecognition` + `SpeechSynthesis`), Vitest.
- **Backend**: Python 3.11, FastAPI, SQLAlchemy 2.0, Pydantic v2, SQLite, Alembic, Bcrypt, Pytest.
- **DevOps**: Docker, Docker Compose, Nginx reverse proxy.

## 5. Architecture

```mermaid
flowchart LR
  U["User (Voice / Text / Browser)"] --> FE["React + Vite + Nginx (:3000 / :5173)"]
  FE -->|"Bearer Auth + JSON/FormData (/api/*)"| API["FastAPI Backend (:8000)"]
  API --> AUTH["HMAC-SHA256 Auth & RBAC (security.py)"]
  API --> ORCH["Voice Orchestrator & Intent Parser"]
  ORCH -->|"Clarify / Confirmation Token"| FE
  ORCH -->|"Approved Actions"| SVC["Domain Services (Lead, Property, Appt, Reminder, Analytics)"]
  API --> SVC
  SVC --> DB["SQLAlchemy ORM + Alembic -> SQLite (/app/data/apna_ghar_mitra.db)"]
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the detailed 9-stage voice pipeline breakdown.

## 6. Genuine Application Screenshots

Captured live from the running Dockerized application (`1440x900` viewport):

| Screen | Preview |
|---|---|
| **Consultant Login Portal** | ![Login](docs/screenshots/login.png) |
| **Voice Assistant** | ![Voice Assistant](docs/screenshots/voice-assistant.png) |
| **Business Dashboard** | ![Dashboard](docs/screenshots/dashboard.png) |
| **Leads CRM** | ![Leads CRM](docs/screenshots/leads-crm.png) |
| **Property Inventory** | ![Properties](docs/screenshots/properties.png) |
| **Property Comparison** | ![Property Comparison](docs/screenshots/property-comparison.png) |
| **Appointments Calendar** | ![Appointments](docs/screenshots/appointments.png) |
| **Follow-up Reminders** | ![Follow-ups](docs/screenshots/followups.png) |
| **Sales & Consultant Reports** | ![Sales Reports](docs/screenshots/reports.png) |
| **Data Management & Provenance** | ![Data Management](docs/screenshots/data-management.png) |

## 7. Local Setup

### Prerequisites
- Python 3.11+
- Node.js 20+ and npm

### Backend Setup
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
python ..\scripts\init_db.py
uvicorn app.main:app --reload --port 8000
```

### Frontend Setup
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`. Backend Swagger UI (in non-production mode) is at `http://localhost:8000/docs`.

## 8. Docker One-Command Setup

```bash
docker compose up --build
```
- Frontend UI (Nginx proxy): `http://localhost:3000`
- Backend API: `http://localhost:8000`
- Persistent database volume: `apna_ghar_sqlite_data` mounted at `/app/data/apna_ghar_mitra.db`

## 9. Environment Configuration

Copy `.env.example` to `.env` before customizing settings (never commit `.env` to Git):

| Variable | Default (`development`) | Description |
|---|---|---|
| `APP_ENV` | `development` | `development`, `test`, or `production`. In `production`, demo sessions and demo seeding are disabled. |
| `DEBUG` | `false` | Must be `false` in `production` (startup fails otherwise). |
| `REQUIRE_AUTH` | `true` | Enforces Bearer authentication on all CRM, Ops, Assistant, Reports, and Data Management endpoints. |
| `AUTH_SECRET_KEY` | Ephemeral in dev | **Mandatory 32+ char random secret in `production`** (e.g. `openssl rand -hex 32`). Startup aborts if missing or weak in production. |
| `ACCESS_TOKEN_TTL_SECONDS` | `28800` | Bearer token lifetime (8 hours default). |
| `DEMO_USER_PASSWORD` | Random if unset | Optional local dev password for `aarav_demo` (never hardcoded in source). |
| `INITIAL_ADMIN_USERNAME` / `INITIAL_ADMIN_PASSWORD` | Unset | Optional bootstrap admin credentials when starting `production` on an empty DB. |
| `DATABASE_URL` | `sqlite:///./data/apna_ghar_mitra.db` | SQLAlchemy database connection string. |
| `TIMEZONE` | `Asia/Kolkata` | Slot scheduling and follow-up date timezone. |
| `CORS_ORIGINS` | `http://localhost:5173,http://localhost:3000,...` | Explicit comma-separated origin allowlist (wildcard `*` forbidden in production). |
| `VITE_API_BASE_URL` | `http://localhost:8000/api` (`/api` in Docker) | Frontend API base URL. |

## 10. Database Migrations, Backup & Restore

- **Migrations (Alembic):**
  ```powershell
  cd backend
  .\.venv\Scripts\alembic.exe upgrade head
  ```
- **Online SQLite Backup (Local or Docker):**
  ```powershell
  # Local:
  .\backend\.venv\Scripts\python.exe scripts/backup_restore.py backup --output backups/agm_backup.db

  # Docker (hot online backup from named volume):
  docker compose exec backend python -c "import sqlite3; s=sqlite3.connect('/app/data/apna_ghar_mitra.db'); d=sqlite3.connect('/app/data/backup.db'); s.backup(d); d.close(); s.close()"
  docker cp apna-ghar-mitra-backend:/app/data/backup.db ./agm_backup.db
  ```
- **Verified SQLite Restore:**
  ```powershell
  # Local:
  .\backend\.venv\Scripts\python.exe scripts/backup_restore.py restore --input backups/agm_backup.db --yes

  # Docker:
  docker compose stop backend
  docker cp ./agm_backup.db apna-ghar-mitra-backend:/app/data/apna_ghar_mitra.db
  docker compose start backend
  ```
- **Safe Initialization & Reset Guard:** Running `scripts/init_db.py` preserves existing records (`seeded: False`). `scripts/init_db.py --reset` and `POST /api/settings/reset-demo` are blocked outside `development`/`test` and require `admin` role when authenticated.

## 11. API Documentation

- **Public Endpoints:** `GET /`, `GET /api/health`, `GET /api/auth/config`, `POST /api/auth/login`, `POST /api/auth/register` (restricted in production once initialized), `POST /api/auth/demo-session` (disabled in production with `403`).
- **Protected Endpoints (`Authorization: Bearer <token>`):**
  - Auth: `GET /api/auth/me`
  - Dashboard & Reports: `GET /api/dashboard/summary`, `GET /api/reports/sales`, `GET /api/reports/conversions`, `GET /api/reports/consultants`, `GET/PUT /api/reports/targets`
  - Leads: `GET/POST /api/leads`, `GET/PUT/DELETE /api/leads/{id}`, `GET/POST /api/leads/{id}/interactions`
  - Properties: `GET/POST /api/properties`, `POST /api/properties/match`, `POST /api/properties/compare`, `GET/PUT/DELETE /api/properties/{id}`
  - Appointments & Follow-ups: `GET/POST/PUT/DELETE /api/appointments`, `GET /api/appointments/available-slots`, `GET/POST/PUT/DELETE /api/reminders`, `POST /api/calls/simulate`
  - Data Management: `GET /api/data/overview`, `GET /api/data/consultants`, `GET /api/data/projects`, `POST /api/data/{leads|properties}/preview`, `POST /api/data/{leads|properties}/import`, `GET /api/data/{leads|properties}/export`, `PUT /api/data/provenance/{entity_type}/{entity_id}` (`admin`/`manager` only)
  - Assistant & Academy & Settings: `POST /api/assistant/message`, `POST /api/assistant/confirm`, `GET /api/academy/modules`, `POST /api/academy/progress`, `GET/PUT /api/settings/profile`, `POST /api/settings/reset-demo` (`admin` only, dev/test only)

## 12. Testing Instructions

```powershell
# Backend Pytest Suite (17 tests)
cd apna-ghar-mitra
.\backend\.venv\Scripts\pytest.exe -v

# Frontend Vitest Suite (8 tests) & TypeScript Production Build
cd frontend
npm test
npm run build
```
