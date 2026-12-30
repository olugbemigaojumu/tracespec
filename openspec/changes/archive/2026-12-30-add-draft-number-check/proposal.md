# Proposal

## Why

In a trial with a local model, drafts contained invented limits ("within 0.5 seconds" for "as fast as possible") and garbled numbers ("50s" for 500 ms). These look convincing and are easy to miss in review. A better prompt reduced them but cannot rule them out, so the tool should point them out itself, whichever model is used.

## What Changes

- Compare every number in a draft with the numbers in its requirement, without using a language model.
- Warn about numbers that are not in the requirement, and about numbers whose unit differs from it.
- Record values one step from a stated limit, such as 101 N for a limit of 100 N, as test points and not as warnings.
- Save the findings in the result file and show how many drafts need checking.

Drafts are never changed, rejected or retried because of a finding: the reviewer decides.

Out of scope: checking existing result files, converting units, detecting contradictory or duplicate drafts, invented words such as switch positions, and checking the requirements themselves (Milestone 4).

## Capabilities

### New Capabilities
- `draft-number-check`: Finding numbers in a draft test case that its requirement does not support.

### Modified Capabilities
- `generation-cli`: The result file records the findings, and progress and the final summary show how many drafts to check.

## Impact

- New module in `tracespec/generation/`; small changes to the result file model and the command.
- The result file gains one field. Files from earlier runs still load.
- `README.md` explains the findings. No new dependencies.
