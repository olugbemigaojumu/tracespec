# Tasks

## 1. Number check

- [x] 1.1 Add reading of numbers and units in `tracespec/generation/number_check.py`; verify tests cover decimals, negative values, ranges, units with and without a space, spelled-out units, `°C`, `km/h` and identifiers
- [x] 1.2 Add `check_numbers(requirement, test_case)` with the three kinds of finding; verify tests cover every scenario in the `draft-number-check` spec, using wording from the model trial

## 2. Result file and command

- [x] 2.1 Add `number_findings` to the result file; verify tests cover saving, loading and a file from an earlier version
- [x] 2.2 Run the check for each draft and show the number of drafts to check per requirement and in the summary; verify tests cover warnings, only test points, unchanged drafts, no extra model request and exit code 0
- [x] 2.3 Explain the findings and their limits in `README.md`; verify the kinds named there match the code

## 3. Final check

- [x] 3.1 Run the full test suite and `openspec validate --strict`; verify all pass
- [x] 3.2 Generate drafts for `BCM-016`, `BCM-025` and `BCM-027` with the local Ollama model and compare the findings with a manual reading; verify the result is summarised, including anything missed

## Workflow follow-up

- Review, then archive this change before proposing Milestone 3 (traceability matrix and Excel export).
