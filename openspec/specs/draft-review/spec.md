# draft-review Specification

## Purpose

Lets a tester review draft test cases in Excel, and gives the tool reliable decisions to build traceability on.

## Requirements

### Requirement: Export for review
`tracespec export <result file> --requirements <file> --out <workbook>` SHALL write one row per draft with its test case fields, the title, description and ASIL of its requirement, its number findings, a status and an empty comment. Every draft starts with the status `draft`.

#### Scenario: Export drafts
- **WHEN** a result file with 17 drafts is exported
- **THEN** the workbook has 17 rows with status `draft`, in the same order as the result file

#### Scenario: Draft with a number finding
- **WHEN** a draft has the finding `50 s`, not in the requirement
- **THEN** its row shows that finding

#### Scenario: Draft for an unknown requirement
- **WHEN** a draft's requirement is not in the requirements file
- **THEN** the export stops, names the requirement and writes nothing

### Requirement: Status choices
The status SHALL be `draft`, `accepted` or `rejected`, offered as a list in the workbook. When read back, case and surrounding spaces are ignored and an empty status means `draft`.

#### Scenario: Status typed by hand
- **WHEN** the status is `Accepted `
- **THEN** the test case counts as accepted

#### Scenario: Unknown status
- **WHEN** the status in row 5 is `ok`
- **THEN** reading fails with an error naming row 5 and the allowed values

### Requirement: Text survives the round trip
Text SHALL be stored as text, never as a formula. An unedited workbook SHALL give back exactly the exported test cases, except that control characters are removed and line breaks within a step or precondition become spaces.

#### Scenario: Unedited workbook
- **WHEN** a workbook is exported and read back without changes
- **THEN** the test cases equal the exported drafts, including their separate steps and preconditions

#### Scenario: Text that looks like a formula
- **WHEN** a step begins with `=`
- **THEN** Excel shows it as text and it is read back unchanged

### Requirement: Edits by the reviewer
Changes made in Excel SHALL be used in place of the generated text, and rows added by the reviewer SHALL be read as test cases.

#### Scenario: Corrected draft
- **WHEN** the reviewer changes the expected result and accepts the test case
- **THEN** the changed expected result is used

#### Scenario: Added step
- **WHEN** the reviewer adds a line to the steps cell, with or without a number
- **THEN** it is read as an additional step

#### Scenario: Added test case
- **WHEN** the reviewer adds a complete row with a new id
- **THEN** it is read as a test case with the status given

### Requirement: Validation when reading
Reading SHALL check every row against the test case definition and report all problems together with their row numbers. If there is any problem, no result is produced. Duplicate test case ids are a problem; fully empty rows are skipped.

#### Scenario: Several problems
- **WHEN** row 3 has no expected result and row 8 repeats an id
- **THEN** reading fails and reports both rows

#### Scenario: Not a review workbook
- **WHEN** the file lacks the expected columns or is not a workbook
- **THEN** reading fails with a message naming the problem

### Requirement: Protect review work
The command MUST NOT overwrite an existing workbook unless `--force` is given.

#### Scenario: Workbook already reviewed
- **WHEN** the review workbook exists and `--force` is absent
- **THEN** the export stops and the workbook is unchanged

### Requirement: Update a review
`tracespec update <review workbook> --requirements <file> --out <workbook>` SHALL write a copy of the review in which every test case of a changed requirement has the status `draft`, the new requirement text, the previous requirement text and the previous status.

#### Scenario: One requirement changed
- **WHEN** the limit in `BCM-016` changes from 500 ms to 400 ms and its 8 test cases have been decided
- **THEN** those 8 rows have the status `draft`, show both versions of the requirement and their previous status

#### Scenario: Nothing else changes
- **WHEN** a review is updated
- **THEN** rows of unchanged requirements keep their status, and all rows keep their test case text and comments

#### Scenario: Nothing to update
- **WHEN** no requirement has changed
- **THEN** the command says so, and the copy has the same decisions

### Requirement: Findings follow the requirement
When a requirement has changed, the update SHALL replace the number findings of its test cases with findings against the new text.

#### Scenario: Unit added to the requirement
- **WHEN** `BCM-027` changes from "below 11.8" to "below 11.8 V" and a draft uses `11.8 V`
- **THEN** the updated row no longer reports `11.8 V`

#### Scenario: Limit changed
- **WHEN** a limit changes from 500 ms to 400 ms and a test case still uses 500 ms
- **THEN** the updated row reports `500 ms` as not in the requirement

### Requirement: New and removed requirements
The update SHALL name requirements that have no test case in the review, and test cases whose requirement is no longer in the requirements file. Rows of removed requirements stay unchanged.

#### Scenario: Requirement removed
- **WHEN** `BCM-017` is no longer in the requirements file
- **THEN** its test cases are named on screen and their rows are unchanged

### Requirement: The original review is kept
The update MUST NOT change the review workbook it reads, and MUST NOT overwrite another existing file unless `--force` is given. It exits with 0 when the copy is written and 2 when it cannot be created.

#### Scenario: Same file given twice
- **WHEN** `--out` is the review workbook itself, even with `--force`
- **THEN** the command stops and the workbook is unchanged

#### Scenario: Invalid review
- **WHEN** the review workbook contains an invalid row
- **THEN** the errors are shown and nothing is written
