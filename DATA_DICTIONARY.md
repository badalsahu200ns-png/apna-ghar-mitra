# APNA GHAR MITRA — DATA DICTIONARY

This document describes all database entities and fields in Apna Ghar Mitra's SQLite schema (`backend/app/models/entities.py`).

## 1. Leads (`leads`)
| Field | Type | Description |
|---|---|---|
| `id` | Integer (PK) | Internal auto-incrementing primary key |
| `lead_code` | String (Unique) | Human-readable identifier (e.g., `LD-1001`) |
| `customer_name` | String | Synthetic or broker-supplied buyer/tenant name |
| `phone` | String | Safe demo contact number (`+91-98611-xxxxx`) or customer phone |
| `email` | String | Demo email (`@example.com`) or contact email |
| `preferred_language` | String | Preferred interaction language (`Hindi`, `Hinglish`, `English`, `Odia`, `Bengali`, `Marathi`, `Tamil`) |
| `preferred_locality` | String | Target Bhubaneswar locality (`Patia`, `Khandagiri`, `Chandrasekharpur`, `Nayapalli`, `Saheed Nagar`, `Tamando`, `Hanspal`, `Sundarpada`, `Raghunathpur`) |
| `property_type` | String | `Apartment`, `Independent House`, `Villa`, `Plot`, `Commercial`, `Rental` |
| `configuration` | String | `1BHK`, `2BHK`, `3BHK`, `4BHK`, `Plot`, `Commercial` |
| `min_budget` / `max_budget` | Integer | Budget range in INR |
| `transaction_type` | String | `Buy` or `Rent` |
| `purpose` | String | `Self-Use`, `Investment`, or `Commercial` |
| `scenario` | String | Buyer persona scenario (e.g., First-time homebuyer, Family upgrading, IT professional relocating, Plot buyer, Investor, Comparing multiple projects, Postponing purchase, Financing constrained) |
| `buying_timeline` | String | Target purchase horizon (`Immediate (0-3 months)`, `3-6 months`, `6-12 months`, `Postponed / Exploring`) |
| `lead_source` | String | Acquisition channel (`Voice Assistant`, `Website`, `Referral`, `Portal`, `Walk-in`, `Builder Partner`, `Facebook Ad`, `CSV Import`) |
| `status` | String | Pipeline stage (`New`, `Contacted`, `Qualified`, `Property Matched`, `Site Visit Scheduled`, `Negotiation`, `Converted`, `Lost`) |
| `priority` | String | `High`, `Medium`, `Low` |
| `assigned_agent` | String | Name of assigned sales consultant |
| `consultant_id` | Integer (FK) | Foreign key referencing `consultants.id` |
| `consent_status` | String | Communication consent status (`Opted In (Demo)`, `Call Only (Demo)`, `Pending Consent`, `Do Not Disturb`) |
| `last_interaction_at` | DateTime | Timestamp of most recent customer interaction |
| `next_follow_up_date` | String (`YYYY-MM-DD`) | Next scheduled follow-up date |
| `deal_value` | Integer | Deal value in INR when converted |
| `data_source` | String | Provenance label (see `DATA_PROVENANCE.md`) |
| `verification_status` | String | `Synthetic Demo`, `Pending Verification`, `Verified`, `Rejected` |
| `source_name` / `source_date` / `verification_date` | String | Provenance audit trail fields |
| `created_at` / `updated_at` | DateTime | IST creation and modification timestamps |

## 2. Properties (`properties`)
| Field | Type | Description |
|---|---|---|
| `id` | Integer (PK) | Internal primary key |
| `property_code` | String (Unique) | Unique listing code (`PR-2001`..) |
| `title` | String | Listing title |
| `project_id` | Integer (FK) | Foreign key referencing `builder_projects.id` |
| `project_name` | String | Associated project name |
| `property_type` | String | `Apartment`, `Independent House`, `Villa`, `Plot`, `Commercial`, `Rental` |
| `transaction_type` | String | `Buy` or `Rent` |
| `configuration` | String | `1BHK`, `2BHK`, `3BHK`, `4BHK`, `Plot`, `Commercial` |
| `location` | String | Bhubaneswar locality |
| `full_address` | String | Address (marked Synthetic Demo for demo listings) |
| `price` | Integer | Illustrative asking price in INR (or monthly rent for `Rent`) |
| `price_note` | String | Explicit disclosure (`Illustrative Demo Price` / `Illustrative Asking Price`) |
| `area_sqft` | Integer | Super built-up / plot area in sq ft |
| `carpet_area_sqft` | Integer | Usable RERA carpet area in sq ft |
| `built_up_area_sqft` | Integer | Built-up area in sq ft |
| `bedrooms` / `bathrooms` | Integer | Room counts |
| `furnishing` | String | `Unfurnished`, `Semi-Furnished`, `Fully Furnished` |
| `facing` | String | `East`, `North`, `North-East`, `West`, `South` |
| `parking` | String | Parking specification |
| `amenities` | JSON Array | List of amenities |
| `availability_status` | String | `Available`, `Reserved`, `Sold`, `Rented`, `Unavailable` |
| `listing_date` | String | Date listed (`YYYY-MM-DD`) |
| `data_source` / `verification_status` / `source_name` / `source_date` / `verification_date` | String | Provenance metadata |

## 3. Consultants (`consultants`) & Builder Projects (`builder_projects`)
- **Consultants**: `consultant_code`, `full_name`, `role`, `specialization_localities` (JSON), `phone_demo`, `email_demo`, `active`, provenance fields.
- **Builder Projects**: `project_code`, `project_name`, `builder_name`, `locality`, `rera_status_note`, `unit_configurations` (JSON), `starting_price`, `completion_stage`, `total_demo_units`, provenance fields.

## 4. Appointments (`appointments`), Reminders (`reminders`), Interactions (`interactions`), Conversions (`conversions`)
- **Appointments**: `appointment_code`, `lead_id` (FK -> `leads.id`), `property_id` (FK -> `properties.id`), `appointment_date`, `start_time`, `end_time` (`Asia/Kolkata`), `meeting_location`, `appointment_type`, `assigned_agent`, `status` (`Scheduled`, `Completed`, `Cancelled`).
- **Reminders**: `reminder_code`, `lead_id` (FK -> `leads.id`), `title`, `due_date`, `due_time`, `priority`, `status` (`Pending`, `Completed`, `Postponed`).
- **Interactions**: `lead_id` (FK -> `leads.id`), `interaction_type`, `direction`, `summary`, `outcome`, `duration_seconds`, `notes`, `metadata_json`.
- **Conversions**: `conversion_code`, `lead_id` (Unique FK -> `leads.id`), `property_id` (FK -> `properties.id`), `consultant_id` (FK -> `consultants.id`), `deal_value`, `booking_date`, `agreement_stage`.

## 5. Targets, Notifications, Academy & Assistant Logs
- **SalesTarget** (`sales_targets`): `period_type`, `period_label`, `sales_target_count`, `revenue_target`, `site_visit_target`, `conversion_target_pct`.
- **Notification** (`notifications`): in-app reminder & appointment alerts.
- **LearningModule** (`learning_modules`) & **LearningProgress** (`learning_progress`): 20 educational modules, scripts, quizzes, and user completion tracking.
- **AssistantLog** (`assistant_logs`): voice/text command audit trail & single-use confirmation tokens.
