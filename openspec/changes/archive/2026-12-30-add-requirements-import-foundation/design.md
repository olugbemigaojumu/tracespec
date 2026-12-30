# Design

## Context

The repository holds only `README.md` and the OpenSpec folders; there is no code and no git repository. The development machine is Windows with Python 3.14.4, reachable through `py`; the plain `python` command currently fails. The README sets the layout, asks for pydantic models and simple readable code.

## Goals / Non-Goals

**Goals:**
- A small import path that is easy to read and fully tested offline.
- Models that later milestones can use without rework.

**Non-Goals:**
- Placeholder folders for later milestones. Each milestone adds its own.
- Configurable column mapping, ALM formats and ReqIF.

## Decisions

### `pyproject.toml` with a `dev` extra
One file declares dependencies and pytest settings, and `pip install -e .[dev]` makes `tracespec` importable in tests without path tricks. *Alternative:* `requirements.txt`, which is simpler but needs extra setup for imports.

### Standard `csv` and `openpyxl`, not pandas
pandas guesses column types (an id `007` becomes `7`, empty cells become `NaN`) and is a large dependency. We want every value as the text the author wrote.

### One validation path for both formats
```
csv_reader  ─┐
             ├─> rows of {column: text} ─> build requirements ─> ImportResult
xlsx_reader ─┘
```
Each reader only turns a file into rows. Header mapping, row checks and error collection live in one shared function, so CSV and Excel cannot drift apart.

Layout: `tracespec/models.py`, and `tracespec/importers/` containing `csv_reader.py`, `xlsx_reader.py`, `common.py`, with one `load_requirements(path)` entry point that picks the reader by file extension.

### Errors are collected, then raised once
`load_requirements` returns an `ImportResult` (requirements and warnings) or raises `ImportFailed` carrying all errors. A tester can fix a file in one pass. *Alternative:* import the good rows and skip the bad ones. Rejected because a skipped requirement never shows up as "not covered", which defeats traceability.

### Models hold the value rules
ASIL, technique and priority rules live in the pydantic models, so LLM output in Milestone 2 is checked by the same rules as imported data. Technique and priority are enums. ASIL is text normalised by a validator, because decomposition forms would make a long enum.

A decomposed value `X(Y)` is valid when Y is A to D and X is QM or A to D, not above Y. This checks the notation only, not whether a decomposition pair is complete.

### Delimiter taken from the header line
Use `;` if the header line has more semicolons than commas, otherwise `,`. *Alternative:* `csv.Sniffer`, which can guess wrongly on free-text descriptions.

### Example `.xlsx` is committed and checked against the CSV
The CSV is the source. A test asserts both files import identically, which catches drift.

## Risks / Trade-offs

- [One bad row blocks a large customer file] → All errors are reported together with row numbers.
- [Customer exports use other headers, such as "Object Identifier"] → Users rename columns for now; configurable mapping can be added later.
- [CSV saved by Excel as ANSI is rejected] → The error says to save as CSV UTF-8. Guessing an encoding could silently damage units such as `°C` or `µs`.
- [Excel formulas with no cached value read as empty] → Reported as a missing value, not silently accepted.
