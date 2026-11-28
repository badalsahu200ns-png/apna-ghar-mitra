# Real Estate Portal Integrations Report

**Project**: Apna Ghar Mitra — Your Voice-First Real Estate Business Partner  
**Date**: November 28, 2026  
**Status**: Completed & Verified  

---

## 1. Executive Summary

A unified **Real Estate Portal Integrations** system has been designed and implemented in Apna Ghar Mitra under Settings. The integration architecture supports India's three primary real estate marketplaces:
1. **Housing.com**
2. **99acres.com**
3. **Magicbricks**

In strict adherence to technical and legal compliance guidelines, the application rejects web scraping, CAPTCHA circumvention, and simulated false connections. Instead, it offers genuine partner integration readiness via authorized developer feeds, webhooks, and manual CSV/Excel data exchanges with duplicate prevention and data provenance tracking.

---

## 2. Platform Comparison & Legal Architecture

| Dimension | Housing.com | 99acres.com | Magicbricks |
|---|---|---|---|
| **Default Status** | `Manual Import Available` | `Manual Import Available` | `Manual Import Available` |
| **Connection Method** | Housing Developer Feed & Manual CSV/Excel Import | 99acres XML/JSON Feed & LMS Webhook | Magicbricks Lead Plus API & CSV Data Exchange |
| **Supported Feed Format** | JSON / XML Feed | XML Feed | JSON Feed |
| **Partner Approval Req.** | Registered Broker ID & OAuth credential authorization from Elara Technologies | Active paid broker package & authorized IP whitelisting from Info Edge | Developer credentials & designated static IP whitelisting from Magicbricks |
| **Scraping / Bot Policy** | **Strictly Prohibited** (Zero scraping) | **Strictly Prohibited** (Zero scraping) | **Strictly Prohibited** (Zero scraping) |

---

## 3. Capabilities Implemented

1. **Property Listing Import**:
   - Parses titles, configurations, localities, pricing, and areas.
   - Automatically attaches curated architectural photography matching the property configuration.
2. **Lead Import & Source Attribution**:
   - Captures customer name, phone, email, preferred locality, and budget.
   - Stamped with explicit provenance: `data_source=f"{portal.portal_name} Import"`.
   - Never auto-verified: stamped with `verification_status="Pending Verification"`.
3. **Duplicate Detection & Prevention**:
   - Leads are matched against existing records by phone number and email. Duplicates are skipped with detailed counter logging.
   - Properties are matched by title and locality to prevent duplicate inventory pollution.
4. **Configuration & Feed Management**:
   - Consultant can store authorized API endpoints, webhook URLs, sync frequencies (6h, 12h, 24h), and masked partner tokens.
   - Transitions status transparently to `Requires Partner Approval` when credentials are added.
5. **Synchronisation Audit Logs**:
   - Every manual import, connectivity check, and credential modification is logged in `portal_sync_logs` with records processed, additions, and duplicates skipped.

---

## 4. REST API Endpoints

- `GET /api/integrations`: Lists all 3 portals with status, connection method, sync stats, and capabilities.
- `POST /api/integrations/{portal_key}/configure`: Updates endpoints, masked tokens, auto-sync, and feed formats.
- `POST /api/integrations/{portal_key}/sync`: Triggers manual synchronization verification and appends audit log.
- `POST /api/integrations/{portal_key}/disconnect`: Clears credentials and resets status to `Not Configured`.
- `GET /api/integrations/{portal_key}/logs`: Retrieves chronological audit trail for the portal.
- `POST /api/integrations/{portal_key}/import`: Multipart CSV/Excel upload endpoint for leads or property listings.
