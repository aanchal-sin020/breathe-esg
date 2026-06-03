# TRADEOFFS.md

## 1. No Emission Factor Calculations
**What it means:** The app stores activity data (litres of diesel,
kWh of electricity, km of travel) but does not convert to kgCO2e.
**Why not built:** Emission factors vary by region, year, and
fuel type. A production system would need a maintained emission
factor database (DEFRA, EPA, IEA). Building this correctly would
take more time than the prototype allows.
**What's needed:** Integration with DEFRA or GHG Protocol
emission factor datasets, with versioning so historical
calculations remain reproducible.

## 2. No Role-Based Access Control
**What it means:** Any logged-in user can upload, review,
and approve data. There's no separation between data uploaders
and analysts.
**Why not built:** Django's permission system supports this
but wiring it into the React frontend cleanly takes time.
For a single-analyst prototype, one role is sufficient.
**What's needed:** At minimum: Uploader role (can upload,
cannot approve) and Analyst role (can approve, cannot upload
their own data).

## 3. No PDF or API Ingestion
**What it means:** All three sources only accept CSV uploads.
Real utility data often comes as PDF bills. Real SAP and
travel platforms have APIs.
**Why not built:** PDF parsing (pdfplumber, Camelot) is fragile
and format-dependent. API integrations require client-specific
credentials and OAuth flows.
**What's needed:** A PDF extraction pipeline for utility bills,
and OAuth-based API connectors for SAP OData and Concur/Navan.