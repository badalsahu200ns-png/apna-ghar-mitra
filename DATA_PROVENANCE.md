# APNA GHAR MITRA — DATA PROVENANCE & VERIFICATION POLICY

## 1. Purpose
Real estate professionals rely on accurate inventory availability, pricing, and customer consent. Apna Ghar Mitra enforces strict **data provenance** and **verification transparency** so demonstration data is never mistaken for verified market listings or real customer records.

## 2. Seeded Demonstration Data (Synthetic)
All pre-seeded records created by `scripts/init_db.py` or `scripts/seed_demo.py` are **100% synthetic demonstration data**:
- **100 Customer Leads (`LD-1001` – `LD-1100`)**: Fictional customer profiles with safe non-real demo phones (`+91-98611-22xxx`) and `@example.com` emails.
- **60 Property Listings (`PR-2001` – `PR-2060`)**: Fictional Bhubaneswar listings with `price_note = "Illustrative Demo Price"` — these are **not** live market quotes or verified builder inventory.
- **12 Consultants (`CN-01` – `CN-12`) & 10 Builder Projects (`BP-01` – `BP-10`)**: Fictional demo advisor and project profiles.
- **40 Appointments, 75 Reminders, 150 Interactions, Conversions**: Internally consistent synthetic operational history.
- Every seeded record carries:
  - `data_source = "Synthetic Demo Data"`
  - `verification_status = "Synthetic Demo"`

## 3. Provenance Categories Supported
1. **`Synthetic Demo Data`**: Generated demonstration records bundled for evaluation and training.
2. **`Broker Supplied`**: Leads or listings manually entered or imported via CSV/Excel by a broker/consultant.
3. **`Builder Supplied`**: Inventory or project data supplied directly by a builder or channel desk.
4. **`Publicly Sourced — Pending Verification`**: Records collected from public brochures or portals awaiting human confirmation.
5. **`Verified by Authorized Source`**: Records explicitly reviewed and verified by an authorized person with `source_name` and `verification_date`.

## 4. Non-Auto-Verification Guarantee
- Manual record creation, Voice Assistant lead creation, and CSV/Excel imports **never automatically assign** `Verified` status or `Verified by Authorized Source`.
- Even if an uploaded spreadsheet contains `Verified by Authorized Source`, the backend import sanitizer clamps it to `Broker Supplied` + `Pending Verification` until an authorized reviewer explicitly updates provenance via the **Data Management** page (`PUT /api/data/provenance/{entity_type}/{entity_id}`).

## 5. How Real Records Should Be Verified Before Production Use
1. **Property Listings**: Confirm state RERA registration ID on the official state RERA portal, verify sanctioned floor plans/carpet area, and confirm unit availability and all-in cost sheet directly with the builder/owner before changing `verification_status` to `Verified`.
2. **Customer Leads**: Confirm explicit customer communication consent (`consent_status`) under applicable privacy and telecom rules before outreach.
3. **Database Initialization Safety**: Running `scripts/init_db.py` or `scripts/seed_demo.py` without `--reset` checks whether records already exist and **never overwrites user-entered or imported data**.
