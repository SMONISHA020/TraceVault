# TraceVault
### Digital Evidence Management and Investigation Platform

TraceVault is a web-based digital investigation management platform designed to organize investigation cases, manage digital evidence, reconstruct timelines, maintain audit records, and generate PDF investigation reports.

## Features

### 1. Authentication and Dashboard
- Django session-based authentication.
- Role-based access control.
- Investigation dashboard.

### 2. Case Management
- Create, view, update, and manage investigation cases.
- Search and filter cases.
- Assign Investigators and Viewers to cases.

### 3. Evidence Management
- Upload and manage digital evidence.
- Automatic SHA-256 hash calculation.
- Evidence integrity verification.
- Missing-file and missing-hash detection.
- Authenticated evidence downloads.

### 4. Timeline Reconstruction
- Record investigation events and activities.
- Associate events with cases and evidence.
- Categorize, search, filter, and sort events.

### 5. Audit Logs
- Record important user activities.
- Search and filter audit records.
- Audit-chain integrity verification.
- Filtered CSV export.

### 6. PDF Investigation Reports
- Generate downloadable PDF reports.
- Include case details, evidence registers, integrity information, timelines, and relevant audit history.

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | React 19, Vite |
| Routing | React Router |
| API communication | Axios |
| Backend | Django 6.1 |
| API framework | Django REST Framework |
| Authentication | Django Session Authentication |
| Evidence integrity | SHA-256 |
| PDF generation | ReportLab |
| Local database | SQLite |

## Role-Based Access Control

### Administrator
- Manage users and roles.
- Create and manage cases.
- Assign Investigators and Viewers.
- Access administrative features.

### Investigator
- Access assigned cases.
- Manage evidence and timelines within assigned cases.
- Generate investigation reports.
- View relevant audit records.

### Viewer
- View permitted cases, evidence, timelines, and audit records.
- Cannot modify investigation data or download evidence.

Backend permissions enforce access restrictions independently of the frontend.

## Project Structure

```text
TraceVault/
├── backend/
│   ├── accounts/
│   ├── audit/
│   ├── cases/
│   ├── evidence/
│   ├── reports/
│   ├── timeline/
│   ├── config/
│   ├── manage.py
│   └── requirements.txt
├── frontend/
│   ├── public/
│   ├── src/
│   ├── package.json
│   └── vite.config.js
└── README.md
