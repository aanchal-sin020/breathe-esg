# Data Model — Breathe ESG Prototype

## Overview
Three models form the core: `Company`, `DataUpload`, and `EmissionRecord`.

## Multi-tenancy
Every record links to a `Company` via foreign key. No cross-company 
data access is possible at the query level — all views filter by company.

## Source-of-truth tracking
`DataUpload` captures every file ingestion event: who uploaded it, 
when, from which source type, and how many rows succeeded or failed.
Every `EmissionRecord` links to exactly one `DataUpload`, making 
the lineage of every data point fully traceable.

## Scope 1/2/3 categorization
`EmissionRecord.scope` uses the GHG Protocol standard:
* Scope 1: Direct emissions (SAP fuel/procurement data)
* Scope 2: Purchased electricity (utility data)
* Scope 3: Indirect emissions (corporate travel)

## Unit normalization
Every record stores both the original quantity/unit (e.g. "500 litres") 
and a normalized quantity/unit (e.g. "500 kg" after density conversion).
The original is never modified — raw_data (JSONField) stores the 
entire source row exactly as ingested.

## Audit trail
* `EmissionRecord.status` tracks: PENDING → APPROVED / REJECTED
* `reviewed_by` and `reviewed_at` capture analyst sign-off
* `was_edited`, `edited_by`, `edited_at` track any post-ingestion changes
* `DataUpload` itself is immutable after creation

## Tradeoffs
* No separate AuditLog table (would add in production)
* Emission factors (kgCO2e conversion) not stored in DB yet
* No row-level permissions beyond company scoping