# Proposal

## Why

A vague requirement leads to a vague test, or tempts a language model to invent a limit, as the trial with `BCM-025` showed. Finding such requirements before tests are generated saves review work, and gives the tester a concrete list to take back to the requirements author.

## What Changes

- Add `tracespec check <requirements file>`: examine every requirement with plain text rules and show what was found. No language model is used.
- Two levels of finding:
  - **problem**: vague words, numbers without a unit, open values such as `TBD`
  - **hint**: exact values without a tolerance, requirements without any value
- With `--out`, also write the findings to an Excel workbook.
- `README.md` changes the MVP description, which says that the LLM does this check. The user chose rules only.

The gap check that belongs to this milestone, requirements without accepted tests, already exists in `tracespec matrix`.

Out of scope: problems that depend on meaning (contradictions, missing conditions, missing reaction times), a language model check, languages other than English, project-specific word lists, and changes to `generate`.

## Capabilities

### New Capabilities
- `requirement-quality`: Finding requirements that are ambiguous or hard to test.

### Modified Capabilities

None.

## Impact

- New package `tracespec/quality/` and one new command module.
- The code that reads numbers and units moves out of `tracespec/generation/number_check.py` into a shared module. The number check behaves as before.
- `README.md` and `examples/README.md` are updated.
- No new dependencies.
