# traceability-matrix Specification

## Purpose

Shows which requirements are verified by accepted test cases and where the gaps are, in a form that can be given to customers and assessors.

## Requirements

### Requirement: Coverage status
Each requirement in the requirements file SHALL have exactly one status: `covered` with at least one accepted test case; otherwise `awaiting review` with at least one draft; otherwise `only rejected` with at least one rejected test case; otherwise `not covered`.

#### Scenario: Accepted and rejected
- **WHEN** a requirement has one accepted and two rejected test cases
- **THEN** its status is `covered`

#### Scenario: Undecided and rejected
- **WHEN** a requirement has one draft and one rejected test case
- **THEN** its status is `awaiting review`

#### Scenario: All rejected
- **WHEN** a requirement has only rejected test cases
- **THEN** its status is `only rejected`

#### Scenario: No test cases
- **WHEN** a requirement has no test cases in the workbook
- **THEN** its status is `not covered`

### Requirement: Matrix workbook
`tracespec matrix <review workbook> --requirements <file> --out <workbook>` SHALL write a workbook with a summary, a traceability matrix and the accepted test cases.

#### Scenario: Every requirement is listed
- **WHEN** the matrix is created for 27 requirements
- **THEN** it has 27 rows in the order of the requirements file, each with id, title, ASIL, component, status, accepted test case ids and the number of accepted, undecided and rejected test cases

#### Scenario: Only accepted test cases are delivered
- **WHEN** a workbook has accepted, draft and rejected test cases
- **THEN** the test case sheet contains only the accepted ones, each with its requirement id

#### Scenario: Summary
- **WHEN** 20 of 27 requirements are covered
- **THEN** the summary shows the number of requirements per status, 74 % coverage, the two source files and the creation time

### Requirement: Unfinished accepted test cases
The system SHALL point out accepted test cases that contain `TBD`, on screen, in the summary and in the matrix row of their requirement. They still count as accepted.

#### Scenario: Requirement covered only by an unfinished test
- **WHEN** the only accepted test case of `BCM-025` expects movement within `TBD ms`
- **THEN** `BCM-025` is `covered`, and its row names the test case as containing `TBD`

### Requirement: Unknown requirements
Test cases whose requirement is not in the requirements file SHALL be listed on screen and in the summary, and SHALL NOT count towards coverage.

#### Scenario: Requirement removed
- **WHEN** an accepted test case is linked to `BCM-099`, which is not in the requirements file
- **THEN** the matrix is created and names the test case and `BCM-099`

### Requirement: Outcome of the command
The command SHALL show the number of requirements per status. It SHALL exit with 0 when the workbook is written, even if there are gaps, and 2 when it cannot be created. It MUST NOT overwrite an existing file unless `--force` is given, nor either of its input files.

#### Scenario: Gaps remain
- **WHEN** three requirements are not covered
- **THEN** they are named on screen and the exit code is 0

#### Scenario: Review workbook has errors
- **WHEN** the review workbook contains an invalid row
- **THEN** the errors are shown, nothing is written and the exit code is 2
