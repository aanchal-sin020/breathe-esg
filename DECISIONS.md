# DECISIONS.md

## SAP Data Format
**Choice:** Flat file CSV export (not IDoc or OData)
**Why:** Flat file exports are the most common SAP export format
for sustainability teams who don't have developer access to BAPI
or OData services. IDoc is too complex for a prototype.
**What I'd ask the PM:** Which SAP modules are the client using?
Do they have BASIS team support for OData, or are they exporting
manually?

## Utility Data Format
**Choice:** Portal CSV export
**Why:** Most utility providers offer CSV exports from their
customer portals. PDF parsing is fragile and API access requires
utility-specific integrations. CSV is the most realistic format
for a facilities team.
**What I'd ask the PM:** Are billing periods always monthly or
do some sites have non-standard billing cycles?

## Travel Data Format
**Choice:** CSV export from Concur/Navan style platform
**Why:** Most corporate travel platforms support CSV export.
API integration requires OAuth setup per client which is
out of scope for a prototype.
**What I'd ask the PM:** Does the client use Concur or Navan?
Do they capture distance or only origin/destination?

## Flight Distance Calculation
**Choice:** Haversine formula using airport coordinates
**Why:** Travel exports often only provide airport codes, not
distances. The Haversine formula gives great-circle distance
which is standard for flight emissions calculations.
**Limitation:** Doesn't account for actual flight paths which
are longer than great-circle distance.

## Authentication
**Choice:** Django session authentication
**Why:** Simple and built into Django. For a prototype with
one analyst role, session auth is sufficient.
**What I'd change in production:** JWT tokens for stateless
auth, proper role-based permissions.

## Scope Assignment
**Choice:** Hardcoded by source type
**Why:** SAP fuel = Scope 1, Utility = Scope 2, Travel = Scope 3.
This is correct for the GHG Protocol standard.
**Limitation:** Some SAP procurement data could be Scope 3
(purchased goods). A production system would need category
mapping.