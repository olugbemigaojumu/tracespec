# Design

## Context

`generate()` yields validated drafts per requirement, and `tracespec/cli.py` adds them to a `GenerationResult` that is saved after each requirement. See `proposal.md` for motivation.

A prototype was run on the 39 drafts from the local model trial. Flagging every new number marked all 13 drafts for `BCM-016` and `BCM-027`, mostly for legitimate test points. With the test point rule below:

| Trial | Drafts with warnings |
|---|---|
| First prompt | 8 of 9 |
| Improved prompt | 4 of 17 |
| `BCM-016` and `BCM-027` | 7 of 13 |

It caught every invented limit and garbled number found by manual review.

## Goals / Non-Goals

**Goals:**
- Few enough warnings that reviewers keep reading them.
- Predictable rules that can be explained to a customer or an assessor.

**Non-Goals:**
- Understanding what a number means in its sentence.

## Decisions

### Plain text matching, not a second model
The same draft always gives the same findings, at no cost and offline. *Alternative:* ask a model to review the drafts, which can make the same kind of mistake it is meant to find.

### One step of the last written digit defines a test point
101 is one step from 100, 8.1 is one tenth from 8, and 11.79 is one hundredth from 11.8. This matches how testers choose values beside a limit. *Alternative:* a percentage, which would accept 510 ms for 500 ms but reject 3 mm for 4 mm. Values are compared as `Decimal`, because `8.1 - 8` is not exactly `0.1` in binary floating point.

### Test points are recorded, not hidden
A garbled digit can land one step away (3 s for 2 s), so the reviewer can still see them in the file. They are only left out of the count.

### A fixed list of units
Common automotive units, with spelled-out forms mapped to symbols (`seconds` to `s`). An unknown unit is read as no unit, so the number itself is still checked.

### Findings beside the drafts
`GenerationResult` gains `number_findings`, a list with the draft id, value, kind (`not_in_requirement`, `different_unit`, `test_point`) and message. `TestCase` stays unchanged, so the `test-case-definition` spec is unaffected and edits during review cannot leave stale findings inside a test case.

### Layout
`tracespec/generation/number_check.py` with one public function, `check_numbers(requirement, test_case)`, called by the command for each draft.

## Risks / Trade-offs

- [Correct conversions such as 0.5 s for 500 ms are flagged] → Accepted: a warning costs a glance. Conversion can be added if it proves noisy.
- [Mid-range values such as 100 mm in a 4–200 mm range are flagged] → Accepted for the same reason.
- [A wrong number that also appears in the requirement is not found, for example swapped limits] → Documented: no warning does not mean the draft is correct.
- [Number words such as "three" are not read] → Documented limitation.
