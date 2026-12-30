# Proposal

## Why

TraceSpec has a product brief (`README.md`) but no code. Every later step (test case generation, review, traceability, export) depends on requirements being loaded completely and correctly, so Milestone 1 builds that foundation first.

## What Changes

- Create the Python project skeleton: `tracespec/` package, `tests/`, `examples/`, dependency file and `.gitignore`.
- Define validated data models for requirements and test cases.
- Import requirements from CSV and Excel (`.xlsx`) files, reporting every problem with its row number.
- Reject a file that has any invalid row, so that no requirement is silently lost.
- Add a synthetic requirement set for a fictional body control module (BCM) ECU.
- Add setup and test instructions to `README.md`, keeping the existing brief.

Out of scope (later milestones): LLM providers and test case generation, traceability matrix, quality and gap checks, export, review UI, and any command-line interface.

## Capabilities

### New Capabilities
- `requirements-import`: Loading requirements from CSV and Excel files, with validation and error reporting.
- `test-case-definition`: The fields and allowed values that make up a valid test case.
- `sample-requirements`: The synthetic requirement set used for demos and tests.

### Modified Capabilities

None. `openspec/specs/` is empty.

## Impact

- New code only; nothing existing changes apart from added sections in `README.md`.
- New dependencies: `pydantic` and `openpyxl`, plus `pytest` for development.
- Requires Python 3.11 or newer.
