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
The result file SHALL be UTF-8 JSON recording the source file, provider, model, creation time, drafts and failed requirements with reasons.

#### Scenario: Partial failure
- **WHEN** one requirement fails and the others succeed
- **THEN** the file contains the other drafts and lists the failed requirement

### Requirement: Protect existing results
The command MUST NOT overwrite an existing result file unless `--force` is given.

#### Scenario: File exists
- **WHEN** the result file already exists and `--force` is absent
- **THEN** the command stops before sending anything and the file is unchanged

### Requirement: Progress and outcome
The command SHALL show which provider and server will receive the requirements, progress per requirement, any import warnings and a final count. It SHALL exit with 0 when all succeed, 1 when any requirement fails and 2 when generation cannot start.

#### Scenario: Remote server
- **WHEN** generation starts with the `openai` provider
- **THEN** the server address and model are shown before the first request

#### Scenario: Some requirements fail
- **WHEN** one requirement fails
- **THEN** the exit code is 1 and the summary counts the failure
