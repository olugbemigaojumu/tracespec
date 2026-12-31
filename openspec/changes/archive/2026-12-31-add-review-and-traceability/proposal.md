# Proposal

## Why

Drafts are saved as JSON, which a tester cannot comfortably review, and nothing yet shows which requirements are verified by accepted tests. That proof is what ASPICE SWE.6 asks for and what customers pay for. Reviewing in Excel makes the tool usable for real work before the review UI exists.

## What Changes

- Add `tracespec export`: write drafts to an Excel review workbook with the requirement text, the number findings, a status column and a comment column.
- Let the tester accept, reject and edit drafts in Excel, and add test cases of their own.
- Read the workbook back with validation, reporting every problem by row.
- Add `tracespec matrix`: compare the reviewed workbook with the requirements file and write an Excel workbook with a summary, the traceability matrix and the accepted test cases.
- Report coverage as covered, awaiting review, only rejected or not covered, and point out accepted test cases that still contain `TBD`.

Out of scope: CSV, ReqIF and ALM exports, the review UI, combining several review workbooks, adding new drafts to a workbook under review, detecting that a requirement changed after its tests were accepted, and requirement quality checks (Milestone 4).

## Capabilities

### New Capabilities
- `draft-review`: Reviewing draft test cases in an Excel workbook and reading the decisions back.
- `traceability-matrix`: Showing which requirements are covered by accepted test cases.

### Modified Capabilities

None. Generation and its result file are only read.

## Impact

- New package `tracespec/trace/`, a review module, and two new commands.
- `README.md` describes the workflow from requirements to matrix.
- No new dependencies: `openpyxl` is already used.
