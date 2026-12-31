# Tasks

## 1. Rules

- [x] 1.1 Move number and unit reading to `tracespec/numbers.py` and add positions; verify the existing number check tests pass unchanged
- [x] 1.2 Add the problem rules in `tracespec/quality/`: vague words, missing units, open values; verify tests cover every scenario of these requirements
- [x] 1.3 Add the hint rules: missing tolerance, no measurable value; verify tests cover every scenario, and that the sample set gives exactly the expected problems and at most 6 requirements with only hints

## 2. Command

- [x] 2.1 Add `tracespec check` with screen output; verify tests cover findings, no findings, an invalid file and the exit codes
- [x] 2.2 Add the Excel report with `--out` and `--force`; verify tests read the workbook back and cover an existing file and the input file as output

## 3. Documentation and final check

- [x] 3.1 Update `README.md` (new first step, what the rules cannot find, rules instead of LLM in the MVP description) and `examples/README.md`; verify the documented commands run as written
- [x] 3.2 Run the full test suite and `openspec validate --strict`; verify all pass
- [x] 3.3 Check the sample requirements, open the report in Excel and compare the findings with the documented defects; verify the result is summarised

## Workflow follow-up

- Review, then archive this change before proposing Milestone 5 (review UI).
