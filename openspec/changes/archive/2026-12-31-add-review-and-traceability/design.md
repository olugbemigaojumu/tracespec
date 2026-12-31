# Design

## Context

`tracespec generate` writes a `GenerationResult` JSON file with drafts and number findings, but no requirement text. `load_requirements()` reads the requirements file. `tracespec/cli.py` holds one command in about 150 lines. See `proposal.md` for motivation.

Two behaviours of `openpyxl` were confirmed: a text starting with `=` is stored as a formula and read back empty, and control characters make writing fail.

## Goals / Non-Goals

**Goals:**
- The review workbook is comfortable to use in Excel and safe to read back.
- Coverage rules that stay the same when the review UI replaces Excel.

**Non-Goals:**
- Merging workbooks or tracking who reviewed what and when.

## Decisions

### Workflow
```
requirements ─ generate ─> drafts.json ─ export ─> review.xlsx ─ (tester in Excel)
     │                                                              │
     └──────────────────────────── matrix <─────────────────────────┘ ─> matrix.xlsx
```
The matrix is a separate file, so creating it never touches the review.

### The workbook is the truth after export
Decisions and edits live in one place. *Alternative:* write them back into the JSON file, which leaves two versions that can disagree.

### Coverage starts from the requirements file
A requirement without any draft must appear as `not covered`, and only the requirements file knows about it. The requirement text in the review workbook is there for the reviewer and is not read back.

### `awaiting review` as a fourth status
The brief names covered, not covered and only rejected. Without a fourth status, unreviewed drafts would look like missing tests, and the tester could not see what is left to do.

### `TBD` does not block coverage
An accepted test with `TBD` cannot be run, but whether to accept it is the reviewer's decision. The matrix points it out instead of overruling them.

### Cells
- One row per test case; steps are numbered lines in one cell, preconditions one per line. On reading, a leading `1.` or `1)` is removed from steps only, because a precondition may begin with a value.
- Every text cell is forced to be text, and control characters are removed.
- Status uses a drop-down list. Header row frozen, filter on, text wrapped.

### Review status is kept outside `TestCase`
A small `ReviewedTestCase` holds the test case, status and comment. The test case definition stays the same, and the matrix code works on this type, not on Excel cells.

### Layout
- `tracespec/review.py`: review types, writing and reading the workbook. Together, so both use one list of columns.
- `tracespec/trace/matrix.py`: coverage rules, no Excel code.
- `tracespec/trace/matrix_workbook.py`: writes the result.
- `tracespec/excel.py`: safe text cells, sheet formatting, and saving in one step through a temporary file.
- `tracespec/cli.py`: becomes a package, `tracespec/cli/`, with one file per command and shared checks.

## Risks / Trade-offs

- [A requirement changes after its tests were accepted and still shows as covered] → Documented limitation, and a candidate for a later change.
- [`export --force` destroys review decisions] → Refused by default, and the message says that decisions would be lost.
- [Generating again produces the same ids, so new drafts cannot be added to a review] → Documented: generate all drafts first. Reviewers can add rows by hand.
- [The workbook is open in Excel, so it cannot be written] → The message says to close it.
- [Unsaved changes in Excel are not seen] → Mentioned in the README.
