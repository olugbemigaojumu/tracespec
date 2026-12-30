# test-case-definition Specification

## Purpose

Defines what a test case must contain, so that generation, review, traceability and export all rely on the same structure.

## Requirements

### Requirement: Mandatory test case content
A test case SHALL have a non-empty id, linked requirement id, title, expected result, technique, priority and at least one step. Preconditions MAY be empty.

#### Scenario: Complete test case
- **WHEN** a test case is created with all mandatory content and no preconditions
- **THEN** it is accepted

#### Scenario: No requirement link
- **WHEN** a test case is created without a linked requirement id
- **THEN** it is rejected with an error naming that field

#### Scenario: No steps
- **WHEN** a test case has an empty list of steps
- **THEN** it is rejected

### Requirement: Allowed technique and priority
The technique SHALL be equivalence partitioning, boundary value analysis, state transition or decision table. The priority SHALL be high, medium or low.

#### Scenario: Known technique
- **WHEN** a test case states boundary value analysis and priority high
- **THEN** it is accepted

#### Scenario: Unknown value
- **WHEN** a test case states technique `guesswork` or priority `urgent`
- **THEN** it is rejected with an error listing the allowed values
