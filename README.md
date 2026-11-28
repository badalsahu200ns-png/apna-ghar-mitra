# APNA GHAR MITRA

**Your Voice-First Real Estate Business Partner**  
*"One person. One voice. An entire real estate business operation."*

Apna Ghar Mitra is a voice-first real estate business management application designed specifically for independent property consultants, channel partners, and small brokerages in India. It empowers a single consultant to manage buyer enquiries, inventory, site visits, follow-up reminders, and sales performance through natural voice commands or text interactions.

---

## 1. Application Overview

Real estate consultants often balance multiple disconnected tools—spreadsheets, chat threads, paper notes, and calendar reminders. Important follow-ups get missed, property inquiries are delayed, and valuable client requirements fall through the cracks.

**Apna Ghar Mitra** unifies these operations into a single intuitive, voice-enabled workspace:
- **Voice-Driven Efficiency**: Consult, search, match, and schedule through voice in Hindi, Hinglish, or English.
- **Client & Lead Lifecycle**: Track prospective buyers from first inquiry to property match, site visit, negotiation, and closure.
- **Verified Property Inventory**: Browse residential apartments, plots, villas, and commercial spaces with architectural photography and side-by-side comparison.
- **Operational Discipline**: Schedule conflict-free site visits, receive follow-up alerts, and monitor conversion metrics in real time.

---

## 2. Application Screenshots

All screenshots are captured directly from the latest running application interface:

### Consultant Login Portal
Branded secure entrance supporting consultant credentials and quick demonstration access.
![Consultant Login Portal](docs/screenshots/login.png)

### Business Dashboard
Central command dashboard with real-time KPI metrics, monthly target progress, follow-up alerts, and pipeline snapshots.
![Business Dashboard](docs/screenshots/dashboard.png)

### Mitra Voice Assistant
Multilingual voice assistant interface with central mic control, language selection, quick suggestion pills, and structured query responses.
![Mitra Voice Assistant](docs/screenshots/voice-assistant.png)

### Lead Management CRM
Comprehensive customer pipeline displaying enquiry stage, requirements, budget, priority, and one-click actions.
![Lead Management CRM](docs/screenshots/leads-crm.png)

### Property Inventory
Verified property catalog with architectural photography, locality badges, configuration details, price per sq ft, and status indicators.
![Property Inventory](docs/screenshots/properties.png)

### Property Details & Image Gallery
Interactive property details modal featuring high-resolution photography, thumbnail gallery, comprehensive specifications, and transparent demo disclosures.
![Property Details](docs/screenshots/property-details.png)

### Side-by-Side Property Comparison
Comparative evaluation tool comparing prices, price per sq ft, built-up vs. carpet areas, facing, and amenities across selected properties.
![Property Comparison](docs/screenshots/property-comparison.png)

### Appointments & Site Visits
Site visit calendar and scheduling manager with slot-conflict prevention and status tracking.
![Appointments & Site Visits](docs/screenshots/appointments.png)

### Follow-up & Reminder Management
Categorized follow-up hub organizing tasks by priority and urgency (Overdue, Due Today, Upcoming, and Completed).
![Follow-up & Reminder Management](docs/screenshots/followups.png)

### Sales Analytics & Reports
Business intelligence suite providing lead generation trends, conversion funnels, monthly/quarterly targets, and consultant activity.
![Sales Analytics & Reports](docs/screenshots/reports.png)

### Data Management & Provenance
Data import/export center supporting CSV and Excel datasets, template downloads, and record provenance tracking.
![Data Management](docs/screenshots/data-management.png)

---

## 3. Key Features

- **Multilingual Voice Assistant**: Natural voice interaction supporting Hindi, Hinglish, and English, with an always-ready text input alternative. Includes confirmation gates before critical changes and real estate domain explanations.
- **Lead CRM & Pipeline**: Full lifecycle tracking (`New` &rarr; `Contacted` &rarr; `Qualified` &rarr; `Property Matched` &rarr; `Site Visit Scheduled` &rarr; `Negotiation` &rarr; `Converted` / `Lost`) with duplicate detection and client requirements.
- **Property Management & Photo Galleries**: Browse, filter, search, and update property listings with categorized architectural photos, pricing, and availability states.
- **Smart Property Matching**: Instant deterministic matching connecting buyer preferences (locality, budget, configuration) with available inventory.
- **Property Comparison**: Direct side-by-side analysis of 2 to 3 properties evaluating total price, rate per sq ft, carpet area, parking, and amenities.
- **Appointment Scheduling**: Conflict-free site visit booking aligned with consultant availability.
- **Follow-up Reminders**: Task manager with clear urgency buckets (`Overdue`, `Today`, `Upcoming`, `Completed`) ensuring no prospect is forgotten.
- **Business Performance Dashboard**: Visual summary of active leads, active inventory, completed visits, closed revenue, and monthly target attainment.
- **Sales Reports & Analytics**: Interactive charts showing lead sources, conversion funnels, revenue milestones, and consultant performance.
- **Data Import & Export**: Import client and inventory records from CSV or Excel files with preview validation, and export clean data spreadsheets.
- **Mitra Academy**: Built-in learning center with structured modules and interactive quizzes covering real estate documentation, RERA guidelines, and client management.

---

## 4. How to Use the Application

1. **Sign In**: Launch the application and sign in with your consultant credentials or enter through the demonstration workspace.
2. **Review the Dashboard**: Check your daily KPI summary, overdue follow-ups, and upcoming site visits.
3. **Capture Client Enquiries**: Use the Voice Assistant or the Leads CRM to record new buyer requirements (budget, location, BHK configuration).
4. **Match Properties**: Run the smart matcher to find available properties matching the buyer's criteria.
5. **Compare Options**: Select suitable properties and open the side-by-side comparison table to review pricing, carpet areas, and amenities.
6. **Schedule Site Visits**: Book site visit appointments for interested clients with automatic conflict checks.
7. **Manage Follow-ups**: Review and complete pending follow-up reminders.
8. **Track Progress**: Inspect sales analytics and monthly target completion in the Reports section.

*Note: Available capabilities and administrative actions adjust automatically based on user role assignments.*

---

## 5. Technology Stack

### Frontend
- **Framework & Language**: React 18, TypeScript
- **Build Tool**: Vite 6
- **Styling**: Tailwind CSS, Lucide React
- **State & Data Fetching**: TanStack Query (React Query)
- **Forms & Validation**: React Hook Form, Zod
- **Visualizations**: Recharts
- **Voice & Speech**: Web Speech API (`SpeechRecognition` & `SpeechSynthesis`) with Kokoro-82M neural TTS integration

### Backend
- **Framework**: Python 3.11, FastAPI
- **ORM & Data Layer**: SQLAlchemy 2.0, Alembic
- **Validation**: Pydantic v2
- **Audio & TTS**: Soundfile, Kokoro engine support

### Database
- **Database Engine**: SQLite

### DevOps & Testing
- **Containerization**: Docker, Docker Compose
- **Web Server / Reverse Proxy**: Nginx
- **Automated Testing**: Vitest (Frontend), Pytest (Backend), Playwright (E2E & Screenshots)

---

## 6. Installation and Local Setup

### Prerequisites
- **Python**: Version 3.11 or higher
- **Node.js**: Version 20 or higher (with npm)
- **Git**

### 1. Clone the Repository
```bash
git clone https://github.com/badalsahu200ns-png/apna-ghar-mitra.git
cd apna-ghar-mitra
```

### 2. Backend Setup
```bash
cd backend

# Create and activate virtual environment
python -m venv .venv

# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run database migrations and seed demonstration data
alembic upgrade head
python ..\scripts\init_db.py

# Start backend server
uvicorn app.main:app --reload --port 8000
```
The backend API documentation is available at `http://localhost:8000/docs`.

### 3. Frontend Setup
In a new terminal window:
```bash
cd frontend

# Install dependencies
npm install

# Start Vite development server
npm run dev
```
Open `http://localhost:5173` in your browser.

---

## 7. Docker One-Command Setup

If Docker and Docker Compose are installed on your system, you can build and start the entire stack with a single command:

```bash
docker compose up --build
```

- **Frontend Application**: `http://localhost:3000`
- **Backend API**: `http://localhost:8000`

---

## 8. Demo and Data Disclosure

- **Demonstration Records**: All customer leads, phone numbers, Bhubaneswar property listings, builder projects, and calendar slots provided in development/demo mode are **fictional demonstration data**.
- **Simulated Communications**: The customer calling simulator and messaging workflows are strictly interactive demonstrations. No real telephone calls, SMS messages, or WhatsApp messages are transmitted.
- **External Integrations**: Third-party portal sync and voice synthesis capabilities operate in demonstration mode and depend on your local environment configuration.
- **Production Safety**: Demonstration session shortcuts and synthetic seeding are disabled automatically when configured for production environments.

---

## 9. Project Structure

```text
apna-ghar-mitra/
├── backend/                  # FastAPI backend application
│   ├── alembic/              # Database schema migrations
│   ├── app/                  # Application core, API routes, models & services
│   └── tests/                # Automated backend test suite (Pytest)
├── frontend/                 # React + TypeScript single-page application
│   ├── public/               # Static assets, branding logo & favicon
│   ├── src/                  # Components, pages, context, hooks & services
│   └── src/test/             # Automated frontend test suite (Vitest)
├── docs/                     # Documentation & technical reports
│   └── screenshots/          # Application screenshot library
├── scripts/                  # Database initialization and maintenance utilities
├── docker-compose.yml        # Multi-container Docker deployment configuration
└── README.md                 # Primary project documentation
```

---

## 10. Automated Testing

Run the automated test suites to verify system functionality:

```bash
# Frontend Vitest Suite
cd frontend
npm test

# Backend Pytest Suite
cd backend
pytest -v
```

---

## 11. License

This project is licensed under the terms of the [MIT License](LICENSE).

---

## 12. Author & Repository

- **Repository**: [https://github.com/badalsahu200ns-png/apna-ghar-mitra](https://github.com/badalsahu200ns-png/apna-ghar-mitra)
- **Maintainer**: Badal Sahu
