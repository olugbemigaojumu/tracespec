# traceability-matrix Specification

## Purpose

Shows which requirements are verified by accepted test cases and where the gaps are, in a form that can be given to customers and assessors.

## Requirements

### Requirement: Coverage status
Each requirement in the requirements file SHALL have exactly one status: `covered` with at least one accepted test case that is not outdated; otherwise `outdated` with at least one outdated test case; otherwise `awaiting review` with at least one draft; otherwise `only rejected` with at least one rejected test case; otherwise `not covered`.

#### Scenario: Accepted and rejected
- **WHEN** a requirement has one accepted and two rejected test cases
- **THEN** its status is `covered`

#### Scenario: Accepted for an earlier version
- **WHEN** all accepted test cases of a requirement are outdated
- **THEN** its status is `outdated`, and it does not count towards the coverage percentage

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
`tracespec matrix <review workbook> --requirements <file> --out <workbook>` SHALL write a workbook with a summary, a traceability matrix and the accepted test cases that are not outdated.

#### Scenario: Every requirement is listed
- **WHEN** the matrix is created for 27 requirements
- **THEN** it has 27 rows in the order of the requirements file, each with id, title, ASIL, component, status, accepted test case ids, outdated test case ids and the number of accepted, outdated, undecided and rejected test cases

#### Scenario: Only accepted test cases are delivered
- **WHEN** a workbook has accepted, outdated, draft and rejected test cases
- **THEN** the test case sheet contains only the accepted ones that are not outdated, each with its requirement id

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

### Requirement: Changed requirements
An accepted test case SHALL be outdated when the title, description or ASIL in its review row differs from the requirements file. Differences in spaces and line breaks are ignored.

#### Scenario: Limit changed
- **WHEN** a test case was accepted for "within 200 ms" and the requirements file now says "within 150 ms"
- **THEN** the test case is outdated

#### Scenario: Only the layout changed
- **WHEN** the description differs only in line breaks or repeated spaces
- **THEN** the test case is not outdated

#### Scenario: Workbook without ASIL
- **WHEN** the review workbook was exported before the ASIL column existed
- **THEN** title and description are compared, and the command says that a changed ASIL cannot be found

### Requirement: Rows without requirement text
A row that has no requirement description, such as one added by the reviewer, SHALL be treated as outdated if another row of the same requirement shows that it changed. If no row of the requirement has a description, its accepted test cases count, and the command names them as not checked for changes.

#### Scenario: Added test case beside a changed one
- **WHEN** the reviewer added a test case for `BCM-016` without requirement text, and other rows show that `BCM-016` changed
- **THEN** the added test case is outdated too

#### Scenario: Nothing to compare with
- **WHEN** the only test case of a requirement was added by the reviewer without requirement text
- **THEN** the requirement is `covered`, and the test case is named as not checked
