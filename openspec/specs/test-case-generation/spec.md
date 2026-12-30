# test-case-generation Specification

## Purpose

Turns each requirement into draft test cases that are structurally valid and reliably linked to that requirement, ready for a tester to review.

## Requirements

### Requirement: Drafts per requirement
The system SHALL request drafts for one requirement at a time, and each successful requirement SHALL have at least one draft satisfying the test case definition.

#### Scenario: Successful generation
- **WHEN** the model returns two valid test cases for `BCM-001`
- **THEN** two drafts linked to `BCM-001` are produced

### Requirement: Generation instructions
Each request SHALL contain the requirement's id, title, description and any type, ASIL and component. It SHALL ask for one of the four design techniques per test case, and tell the model not to invent limits and to mark missing values as `TBD`.

#### Scenario: Request content
- **WHEN** drafts are requested for a requirement with ASIL B
- **THEN** the request contains its text and ASIL, the four techniques and the `TBD` instruction

### Requirement: Tool-assigned identity
The system SHALL assign each draft the id `TC-<requirement id>-<two-digit number>` and the requirement id that was requested, ignoring any ids in the model's response.

#### Scenario: Model names the wrong requirement
- **WHEN** the response for `BCM-001` claims requirement `BCM-999` and test id `X1`
- **THEN** the draft has requirement id `BCM-001` and id `TC-BCM-001-01`

### Requirement: Invalid responses
The system SHALL reject a whole response that is not valid JSON, has no test cases or has any invalid test case, and SHALL retry up to two times, telling the model what was wrong.

#### Scenario: Recovers on retry
- **WHEN** the first response is not JSON and the second is valid
- **THEN** the drafts from the second response are produced

#### Scenario: JSON in a code block
- **WHEN** valid JSON is wrapped in a Markdown code fence
- **THEN** it is accepted

#### Scenario: Still invalid after retries
- **WHEN** three responses for a requirement are invalid
- **THEN** that requirement is recorded as failed with the reason, no drafts are kept for it, and the next requirement is processed

### Requirement: Provider failure
When the provider cannot be reached or refuses a request, the system SHALL stop sending requests, keep the drafts already produced and record the remaining requirements as not generated.

#### Scenario: Server goes down mid-run
- **WHEN** the server becomes unreachable after 5 of 27 requirements
- **THEN** drafts for those 5 are kept and the other 22 are listed with a reason
