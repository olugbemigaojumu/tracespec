# Spec Delta

## MODIFIED Requirements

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

## ADDED Requirements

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
