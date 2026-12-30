# sample-requirements Specification

## Purpose

Provides a credible synthetic requirement set for demos and tests that contains no employer or client data.

## Requirements

### Requirement: Synthetic body control module set
The project SHALL provide 20 to 30 invented requirements for a fictional BCM ECU, as equivalent CSV and `.xlsx` files that import without errors or warnings.

#### Scenario: Importing the examples
- **WHEN** either example file is imported
- **THEN** 20 to 30 requirements are returned with no errors or warnings

### Requirement: Testing-relevant variety
The set SHALL include numeric limits with units, timing constraints, state-dependent behavior, combinations of conditions, more than one ASIL level including QM, and more than one component.

#### Scenario: Design techniques have material
- **WHEN** a tester reviews the set
- **THEN** there is at least one suitable requirement for each of the four test design techniques

### Requirement: Known weak requirements
The set SHALL include at least three deliberately ambiguous or untestable requirements, and the examples documentation SHALL list their ids and defects.

#### Scenario: Weak requirements are documented
- **WHEN** a reader checks the list of weak requirements
- **THEN** each listed id exists in the set and has a stated defect such as a vague word or a missing tolerance
