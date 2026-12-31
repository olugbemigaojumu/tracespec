# Design

## Context

`generation/number_check.py` already reads numbers and units with regular expressions, but returns only the values, not their position in the text. The sample set has four deliberately weak requirements with documented defects. A prototype of the rules below was run on the sample set and on 12 other sentences.

| Prototype result | Requirements |
|---|---|
| Problems | `BCM-024`, `BCM-025`, `BCM-026`, `BCM-027` |
| Hints only | `BCM-005`, `BCM-014`, `BCM-016`, `BCM-017`, `BCM-023` |
| No findings | The other 18 |

## Goals / Non-Goals

**Goals:**
- Few false alarms. A tester who sees many of them stops reading the list.
- Every finding names the exact words and what to do about them.

**Non-Goals:**
- Finding every weakness. The output and the README say so.

## Decisions

### Plain rules, no language model
The user decided this. Results are the same every time, need no model, and no requirement leaves the machine. *Trade-off:* the rules do not understand meaning, so they cannot see a contradiction or a missing condition. A language model check could be added later as a separate source of findings.

### Two levels
A missing unit is a defect. A missing tolerance is often acceptable, because a project may define general tolerances elsewhere. Mixing both would hide the defects among the rest.

### Each rule is one small function
A rule takes the description and returns findings. `tracespec/quality/rules.py` holds the word lists and a tuple of rules, so adding a rule means adding one function. No classes or plug-in mechanism.

### Context decides, not single words
"low" is vague in "low vehicle speed" but not in "low beam". It is reported only before a quantity such as speed, voltage or temperature. *Alternative:* a longer list of single words; the first prototype did this and flagged five sound requirements.

### A number followed by a noun counts something
"3 times" and "45 wipes" need no unit. This also means that an unknown unit, such as `dB`, raises no false alarm.

### Number reading moves to `tracespec/numbers.py`
Two features need it, and `quality` should not depend on `generation`. The move adds the position of each number. The existing tests of the number check must pass unchanged.

### A separate command
`check` works without a model or drafts, as the first step. `generate` is unchanged, so its output and exit codes stay stable.

## Risks / Trade-offs

- ["mode 2" is reported as a missing unit] → Accepted; it is easy to recognise as a false alarm.
- [A duration such as "for 30 s" is never reported] → Accepted: it is usually a waiting time in a condition, and reporting it would add many hints.
- [The rules are tuned to the sample set] → The tests also use sentences that are not in it.
- [No findings is read as "good requirements"] → The output and README state what the rules cannot find.
