# Tasks

## 1. Finding changes

- [x] 1.1 Add the ASIL column to the export and read the requirement text of each row; verify tests cover a round trip and a workbook without the ASIL column
- [x] 1.2 Add the shared comparison in `tracespec/review.py`; verify tests cover a changed title, description and ASIL, layout-only differences and rows without requirement text

## 2. Matrix

- [x] 2.1 Add the status `outdated` to the coverage rules; verify tests cover its rank among the other statuses, mixed current and outdated test cases, and the percentage
- [x] 2.2 Show outdated test cases in the summary and matrix sheets and leave them out of the test case sheet; verify tests read the workbook back
- [x] 2.3 Show outdated and unchecked test cases on screen, with a hint to `tracespec update`; verify tests cover both and the message for workbooks without ASIL

## 3. Update command

- [x] 3.1 Add updating of a review workbook in `tracespec/review.py`; verify tests cover changed and unchanged rows, reviewer columns and comments, findings, rows without text and a second update
- [x] 3.2 Add `tracespec update`; verify tests cover every remaining scenario of the update requirements, including that the original file stays unchanged

## 4. Documentation and final check

- [x] 4.1 Update `README.md` with the new status and the update step, and remove the old limitation; verify the documented commands run as written
- [x] 4.2 Run the full test suite and `openspec validate --strict`; verify all pass
- [x] 4.3 With the trial review, change one limit and add the missing unit to `BCM-027` in a copy of the requirements, then run matrix, update and matrix again; verify the result is summarised

## Workflow follow-up

- Review, then archive this change before proposing Milestone 4 (requirement quality and gap checks).
