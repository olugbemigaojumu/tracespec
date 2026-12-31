# requirement-quality Specification

## Purpose

Shows which requirements are ambiguous or hard to test, before test cases are generated from them.

## Requirements

### Requirement: Check command
`tracespec check <requirements file>` SHALL examine the description of every requirement and show, per requirement, each finding with its level, the text concerned and the reason, followed by the number of requirements with problems, with only hints and without findings.

#### Scenario: Sample requirements
- **WHEN** `examples/bcm_requirements.csv` is checked
- **THEN** exactly `BCM-024`, `BCM-025`, `BCM-026` and `BCM-027` have problems, and at most 6 other requirements have hints

#### Scenario: Nothing found
- **WHEN** no requirement has a finding
- **THEN** the command says so, and adds that the rules cannot find every weakness

### Requirement: Vague words
Words that leave the expected behavior open SHALL be reported as a problem. Words such as "low" and "fast" are reported only when they describe a quantity, and words written entirely in capitals, which name states, are not reported.

#### Scenario: Vague wording
- **WHEN** a description says "as fast as possible" or "appropriately"
- **THEN** the words are reported as a problem

#### Scenario: Undefined quantity
- **WHEN** a description says "at low vehicle speed"
- **THEN** "low vehicle speed" is reported as a problem

#### Scenario: Names are not vague
- **WHEN** a description says "low beam" or "SLOW"
- **THEN** nothing is reported for it

### Requirement: Missing units
A number without a unit SHALL be reported as a problem, unless it counts something or shares the unit of a range.

#### Scenario: Unit missing
- **WHEN** a description says "drops below 11.8."
- **THEN** `11.8` is reported as a problem

#### Scenario: Counted things
- **WHEN** a description says "at most 3 times" or "45 wipes per minute"
- **THEN** nothing is reported for these numbers

#### Scenario: Range with one unit
- **WHEN** a description says "4 to 6 Nm"
- **THEN** nothing is reported for `4`

### Requirement: Open values
`TBD`, `TBC` and `??` SHALL be reported as a problem.

#### Scenario: Limit not decided
- **WHEN** a description says "within TBD ms"
- **THEN** `TBD` is reported as a problem

### Requirement: Missing tolerances
An exact value with a unit SHALL be reported as a hint if it has no tolerance and is not a limit, a duration after "for" or part of a range.

#### Scenario: Exact value
- **WHEN** a description says "retry after 10 s"
- **THEN** `10 s` is reported as a hint

#### Scenario: Limits and tolerances
- **WHEN** a description says "within 200 ms", "at least 125 mm", "4 mm to 200 mm" or "30 s ± 1 s"
- **THEN** nothing is reported for these values

### Requirement: No measurable value
A description that contains neither a number nor an open value SHALL be reported as a hint.

#### Scenario: Behavior without a value
- **WHEN** a description says "the BCM shall activate the rear wiper" and contains no number
- **THEN** a hint says that there is no value to test against, such as a reaction time

### Requirement: Excel report
With `--out <workbook>`, the findings SHALL also be written to a workbook with one row per finding: requirement id, title, description, level, text concerned and reason, and an empty comment column. An existing file is overwritten only with `--force`, and the requirements file never.

#### Scenario: Report for the author
- **WHEN** a requirement has two findings
- **THEN** the workbook has two rows for it, each with the full description

#### Scenario: Existing file
- **WHEN** the workbook already exists and `--force` is not given
- **THEN** the command stops and the file is unchanged

### Requirement: Findings do not block
The check MUST NOT change requirements. It exits with 0 when it has run, also with findings, and with 2 when it cannot run.

#### Scenario: Problems found
- **WHEN** four requirements have problems
- **THEN** the exit code is 0

#### Scenario: Requirements file invalid
- **WHEN** the requirements file cannot be imported
- **THEN** the import errors are shown and the exit code is 2
