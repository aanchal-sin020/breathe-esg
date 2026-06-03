# SOURCES.md

## SAP Fuel & Procurement Data

**Real-world format researched:** SAP flat file export (transaction
MB51 or ME2M). Exports use technical field names in German or
English depending on system configuration. Common fields:
MANDT (client), BUKRS (company code), BELNR (document number),
BLDAT (document date in YYYYMMDD format), MATNR (material number),
MENGE (quantity), MEINS (unit of measure), WERKS (plant code),
TXZ01 (short text/description).

**What I learned:** SAP dates are in YYYYMMDD format with no
separators. Units use SAP internal codes (L for litres, M3 for
cubic metres, KG for kilograms). Descriptions can be in German
depending on system language settings. Plant codes are
client-specific and meaningless without a lookup table.

**Sample data:** 5 rows covering diesel, petrol, natural gas,
and heavy fuel oil across 3 plant codes. Dates in YYYYMMDD
format, German descriptions (Dieselkraftstoff, Benzin, Erdgas,
Schweröl), mixed units.

**What would break in production:** Plant code lookup table not
implemented. German/English field name detection not implemented.
IDoc format not supported. Large exports (100k+ rows) would
need batch processing.

## Utility Electricity Data

**Real-world format researched:** UK utility portal CSV exports
(British Gas, EDF, OVO). Fields typically include account number,
meter ID (MPAN in UK), site name, billing period start/end,
consumption in kWh, peak demand in kW, tariff code, and cost.

**What I learned:** Billing periods rarely align with calendar
months — a meter read might cover Jan 15 to Feb 14. Half-hourly
(HH) meters used by large sites have different tariff structures
than non-half-hourly (NHH) meters used by SMEs. Some sites have
multiple meters.

**Sample data:** 4 rows across 3 meters and 2 billing periods,
with non-aligned billing periods (MTR-B1 covers Jan 15 to Feb 14),
mixed tariff codes (HH-BUSINESS, NHH-SME, HH-INDUSTRIAL).

**What would break in production:** Half-hourly interval data
not supported. Multiple meters per site need aggregation logic.
Non-kWh units (therms, cubic metres for gas) not handled.

## Corporate Travel Data

**Real-world format researched:** Concur Expense and Navan
(formerly TripActions) CSV exports. Fields include trip ID,
employee ID, travel date, travel type (flight/hotel/ground),
origin, destination, distance (sometimes), cabin class,
number of nights (for hotels), transport mode, and cost.

**What I learned:** Flight records often have only airport codes
(IATA codes like LHR, JFK) without distances — distance must
be calculated. Hotel records have no origin/destination, only
location and number of nights. Ground transport may have
distance or only a description. Business vs economy class
has different emission factors.

**Sample data:** 5 rows covering flights (LHR-JFK, BOM-DXB,
SIN-SYD), a hotel stay in New York, and ground transport in
London. Flights have only airport codes — distances calculated
using Haversine formula.

**What would break in production:** Only 8 airports in lookup
table — unknown airports return 0 distance. Cabin class emission
factor multipliers not implemented. Hotel emission factors
(per night per room) not implemented.