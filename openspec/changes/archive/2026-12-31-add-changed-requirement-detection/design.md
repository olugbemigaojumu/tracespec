# Design

## Context

The review workbook already stores the requirement title and description beside each draft, but they are not read back. `build_matrix()` works on `ReviewedTestCase` objects and does not know which version of a requirement was reviewed. It was confirmed that `openpyxl` can load and save a reviewed workbook without losing drop-down lists, filter, column widths or text.

## Goals / Non-Goals

**Goals:**
- Coverage never relies on a decision about a different requirement text.
- Updating a review costs the tester only the work that the change really causes.

**Non-Goals:**
- Judging whether a change matters. A corrected typo is reported too.

## Decisions

### Workflow
```
review.xlsx + new requirements ─ matrix ─> shows what is outdated
review.xlsx + new requirements ─ update ─> review-2.xlsx ─ (review the changed rows) ─ matrix
```

### Compare with the visible text, not a hidden fingerprint
The text in the row is what the reviewer saw, so it is the right evidence, and it lets the update show the previous version. A fingerprint would only say that something changed. *Trade-off:* editing the requirement text in the workbook makes its tests outdated. The README asks reviewers not to do that.

### One comparison, used by both commands
`tracespec/review.py` gains a small `RequirementText` (title, description, ASIL) on each `ReviewedTestCase`, and one function that decides which test cases have changed requirements. `matrix` and `update` use it, so they cannot disagree. Comparison collapses spaces and line breaks, because Excel and CSV files differ there.

### Rejected and undecided test cases are reset too
A test may have been rejected because of a flaw in the requirement that is now fixed, as with the missing unit in `BCM-027`. The previous status stays visible, so confirming it is quick.

### The update edits a copy of the workbook
Loading, changing the affected cells and saving under a new name keeps the reviewer's own columns, colours and widths. *Alternative:* build a new workbook from the data, which would lose them. New columns (`Previous status`, `Previous requirement`, and `Requirement ASIL` in older workbooks) are added at the end if they are missing.

### Rows without requirement text are filled in
Afterwards they can be compared like all others. The update names them, because their earlier version is unknown.

### `outdated` ranks above `awaiting review`
It tells the tester that this requirement was once covered and needs `tracespec update`, which `awaiting review` would hide.

## Risks / Trade-offs

- [A typo fix makes tests outdated] → Accepted: the previous text is shown, so confirming takes seconds. Ignoring a change by mistake would be worse.
- [A test case accepted twice across updates shows only the latest previous version] → Accepted; earlier workbooks remain as separate files.
- [Tests are accepted again without reading them] → The tool cannot prevent this. The previous text beside the new one makes the check easy.
