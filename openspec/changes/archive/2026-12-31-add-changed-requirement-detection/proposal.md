# Proposal

## Why

If a requirement changes after its test cases were accepted, the matrix still shows it as covered, although nobody has checked the tests against the new text. An assessor would treat that as a traceability gap, and the tool should find it before they do.

## What Changes

- Compare the requirement text the reviewer saw, which is stored in the review workbook, with the current requirements file.
- Add the coverage status `outdated`: tests were accepted, but only for an earlier version of the requirement. Such requirements no longer count as covered.
- Leave outdated test cases out of the delivered test case sheet, and name them in the matrix.
- Add the ASIL to the review workbook, so that a changed ASIL is found too.
- Add `tracespec update`: write a copy of a review workbook in which test cases of changed requirements show the new and the previous text and need a new decision. All other decisions are kept.

Out of scope: showing differences word by word, generating new drafts for changed requirements, adding drafts for new requirements to a workbook, and a history beyond the previous version.

## Capabilities

### New Capabilities

None.

### Modified Capabilities
- `draft-review`: The export includes the ASIL, and a review can be updated to a new version of the requirements.
- `traceability-matrix`: Coverage takes changed requirements into account.

## Impact

- Changes to `tracespec/review.py` and `tracespec/trace/`, and one new command module.
- Review workbooks exported before this change still work; the ASIL is not compared for them.
- `README.md`: the workflow gains a step, and the limitation about changed requirements is removed.
- No new dependencies.
