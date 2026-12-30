# draft-number-check Specification

## Purpose

Points reviewers to numbers in a draft test case that its requirement does not support, so that invented or garbled values are not overlooked.

## Requirements

### Requirement: Unsupported numbers
The system SHALL report each number in a draft's title, preconditions, steps or expected result that does not appear in the title or description of its requirement, unless it is a test point.

#### Scenario: Invented limit
- **WHEN** the requirement says "as fast as possible" and a draft expects movement "within 0.5 seconds"
- **THEN** `0.5 s` is reported as not in the requirement

#### Scenario: Garbled number
- **WHEN** the requirement says 500 ms and a draft says `50s`
- **THEN** `50 s` is reported as not in the requirement

#### Scenario: Garbled range
- **WHEN** the requirement says 200 ms and a draft says `2-200 ms`
- **THEN** `2` is reported and `200 ms` is not

#### Scenario: Supported numbers and TBD
- **WHEN** a draft uses only numbers from its requirement and `TBD`
- **THEN** nothing is reported

### Requirement: Differing units
The system SHALL report a number that appears in the requirement only with another unit or without a unit. A number that the draft gives without a unit is accepted if the requirement contains that number.

#### Scenario: Unit assumed by the model
- **WHEN** the requirement says "below 11.8" without a unit and a draft says `11.8 V`
- **THEN** `11.8 V` is reported as having a different unit from the requirement

#### Scenario: Same unit written differently
- **WHEN** the requirement says `2 s` and a draft says `2 seconds`
- **THEN** nothing is reported

### Requirement: Test points beside a limit
The system SHALL record a value as a test point, not as a warning, when it has the same unit as a value in the requirement and differs from it by at most one step of the draft value's last written digit.

#### Scenario: Values beside a limit
- **WHEN** the requirement gives limits of 8 A and 500 ms and drafts use 7.9 A, 8.1 A, 499 ms and 501 ms
- **THEN** all four are recorded as test points

#### Scenario: Further away
- **WHEN** the requirement gives 100 N and a draft uses 150 N
- **THEN** `150 N` is reported as not in the requirement

### Requirement: Numbers that are not values
The system SHALL ignore digits that belong to a name or identifier.

#### Scenario: Identifier in a draft
- **WHEN** a draft mentions `BCM-019`
- **THEN** nothing is reported for it

### Requirement: Findings do not alter drafts
Findings SHALL NOT change, reject or regenerate a draft.

#### Scenario: Draft with a finding
- **WHEN** a valid draft contains an unsupported number
- **THEN** the draft is kept unchanged and the model is not asked again
