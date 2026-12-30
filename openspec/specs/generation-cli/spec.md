# generation-cli Specification

## Purpose

Lets a tester run generation on a requirements file from the command line and keep the results for later review.

## Requirements

### Requirement: Generate command
`tracespec generate <file> --out <result file>` SHALL import the requirements file and generate drafts for all its requirements, or only for those named with `--only`.

#### Scenario: Offline run
- **WHEN** the example requirements are generated with the mock provider
- **THEN** the result file holds drafts for all 27 requirements

#### Scenario: Selected requirements
- **WHEN** `--only BCM-001 --only BCM-002` is given
- **THEN** only those two requirements are processed

#### Scenario: Unknown id
- **WHEN** `--only BCM-999` names a requirement that is not in the file
- **THEN** the command stops and names the id

#### Scenario: Import errors
- **WHEN** the requirements file is invalid
- **THEN** the import errors are shown and nothing is sent to the provider

### Requirement: Result file
The result file SHALL be UTF-8 JSON recording the source file, provider, model, creation time, drafts, number findings and failed requirements with reasons. Each finding names the draft, the value, its kind and an explanation.

#### Scenario: Partial failure
- **WHEN** one requirement fails and the others succeed
- **THEN** the file contains the other drafts and lists the failed requirement

#### Scenario: Findings recorded
- **WHEN** a draft contains a number that is not in its requirement
- **THEN** the file contains the unchanged draft and a finding with the draft's id and the value

#### Scenario: File from an earlier version
- **WHEN** a result file without number findings is loaded
- **THEN** it loads with no findings

### Requirement: Protect existing results
The command MUST NOT overwrite an existing result file unless `--force` is given.

#### Scenario: File exists
- **WHEN** the result file already exists and `--force` is absent
- **THEN** the command stops before sending anything and the file is unchanged

### Requirement: Progress and outcome
The command SHALL show which provider and server will receive the requirements, progress per requirement, any import warnings, how many drafts have number warnings and a final count. It SHALL exit with 0 when all succeed, 1 when any requirement fails and 2 when generation cannot start.

#### Scenario: Remote server
- **WHEN** generation starts with the `openai` provider
- **THEN** the server address and model are shown before the first request

#### Scenario: Some requirements fail
- **WHEN** one requirement fails
- **THEN** the exit code is 1 and the summary counts the failure

#### Scenario: Drafts to check
- **WHEN** all requirements succeed and 2 of 5 drafts have number warnings
- **THEN** the summary says 2 drafts need checking and the exit code is 0

#### Scenario: Only test points
- **WHEN** a draft's only findings are test points
- **THEN** it is not counted as needing a check
