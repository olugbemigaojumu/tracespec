# Tasks

## 1. Preparation

- [x] 1.1 Turn `tracespec/cli.py` into a package with one file per command and shared output-file checks, without changing behaviour; verify all existing tests pass and `tracespec generate` still runs
- [x] 1.2 Add `tracespec/excel.py` with safe text cells, sheet formatting and one-step saving; verify tests cover text starting with `=`, control characters, `°C` and a file that cannot be written

## 2. Review workbook

- [x] 2.1 Add the review types and writing of the workbook; verify tests cover the columns, order, findings, the status list and an unknown requirement
- [x] 2.2 Add reading with validation; verify tests cover an unedited round trip, edits, added steps and rows, status spellings, and all problems reported by row
- [x] 2.3 Add `tracespec export`; verify tests cover every remaining scenario in the `draft-review` spec, including an existing workbook

## 3. Traceability matrix

- [x] 3.1 Add the coverage rules in `tracespec/trace/matrix.py`; verify tests cover the four statuses, their combinations, `TBD` and unknown requirements
- [x] 3.2 Add writing of the matrix workbook; verify tests read it back and check the summary, all requirement rows and that only accepted test cases are included
- [x] 3.3 Add `tracespec matrix`; verify tests cover exit codes, gaps shown on screen, existing output and protection of both input files

## 4. Documentation and final check

- [x] 4.1 Describe the workflow and its limits in `README.md`; verify the documented commands run as written, using the mock provider
- [x] 4.2 Run the full test suite and `openspec validate --strict`; verify all pass
- [x] 4.3 Export the saved trial drafts, set a mix of statuses with a script, create the matrix, and check the contents of both workbooks; verify the result is summarised

## Workflow follow-up

- Open both workbooks in Excel and judge layout and readability as a tester.
- Review, then archive this change before proposing Milestone 4 (requirement quality and gap checks).
