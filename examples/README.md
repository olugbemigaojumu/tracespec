# Example requirements

`bcm_requirements.csv` and `bcm_requirements.xlsx` hold the same 27 requirements
for a fictional body control module (BCM).

**All data here is synthetic.** It was invented for TraceSpec and does not come
from any employer, client, product or standard. Limits and ASIL levels are
chosen to look plausible, not to be used in a real design.

The CSV is the source. If you change it, change the Excel file too; a test fails
if the two differ.

## Material for each test design technique

| Technique | Good candidates |
|---|---|
| Equivalence partitioning | BCM-014, BCM-015 |
| Boundary value analysis | BCM-002, BCM-019, BCM-022 |
| State transition | BCM-010, BCM-016 |
| Decision table | BCM-001, BCM-017, BCM-020 |

## Deliberately weak requirements

These are written badly on purpose, to exercise the quality checks. A test
makes sure that `tracespec check` finds problems in exactly these.

| Id | Defect |
|---|---|
| BCM-024 | Vague words ("smoothly", "quickly"); no dimming time |
| BCM-025 | Untestable ("as fast as possible"); no response time limit |
| BCM-026 | Undefined terms ("low vehicle speed", "appropriately"); no values |
| BCM-027 | Missing unit and tolerance on the threshold 11.8; no debounce time |
