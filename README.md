# Project: TraceSpec

AI-assisted test specification generation and requirements traceability for
automotive software teams (ASPICE SWE.6 / ISO 26262 context).

## The problem
Automotive suppliers must show that every software requirement is verified by a
traceable test specification (ASPICE SWE.6). Engineers write thousands of test
specs by hand and maintain trace links in spreadsheets or ALM tools
(Polarion, codebeamer, Jama). Typical pain:
- Writing test specs is slow and repetitive.
- Trace links exist but tests often do not really exercise the requirement.
- Untested or weakly tested requirements are found late, often in audits.

## MVP scope (build this first)
1. Import requirements from CSV or Excel (columns: id, title, description,
   optional: type, ASIL, component).
2. For each requirement, generate draft test cases with an LLM, using proper
   test design techniques (equivalence partitioning, boundary value analysis,
   state transition, decision table) and stating which technique was used.
   Each test case: id, linked requirement id, title, preconditions, steps,
   expected result, technique, priority.
3. Review step: tester can accept / edit / reject each draft (start with a
   simple local web UI, e.g. Streamlit; CLI is fine for the very first version).
4. Traceability matrix: requirement -> accepted test cases, with coverage
   status (covered / not covered / only rejected drafts).
5. Gap and quality check: flag requirements without tests, and use text rules (no
   LLM) to flag ambiguous or untestable requirements (vague words, missing
   values, missing units or tolerances).
6. Export to Excel and CSV (later: ReqIF, Polarion/codebeamer formats).

## Out of scope for the MVP
- User accounts, multi-tenant SaaS, billing.
- Direct ALM integrations (later).
- Test execution.

## Technical guidelines
- Python 3.11+, project managed with a virtual environment and
  requirements.txt (or pyproject.toml).
- Suggested structure:
  - `tracespec/importers/` (CSV, Excel)
  - `tracespec/llm/` (provider abstraction; one interface, swappable backends,
    plus a fake/mock provider for tests and offline demos)
  - `tracespec/generation/` (prompts, test case generation, parsing)
  - `tracespec/quality/` (requirement ambiguity checks, gap analysis)
  - `tracespec/trace/` (traceability matrix, coverage)
  - `tracespec/exporters/`
  - `app/` (Streamlit UI)
  - `tests/` (pytest)
  - `examples/` (synthetic sample requirements)
- Use pydantic models for Requirement and TestCase.
- Ask the LLM for structured JSON output and validate it; retry or report
  clearly on invalid output.
- API keys only via environment variables / .env (never committed).
- Write pytest tests for importers, parsing, the traceability matrix and
  exporters. Use the mock LLM provider in tests so they run offline.
- Keep a README with setup steps and a short demo walkthrough.

## Data rules (important)
- Use ONLY synthetic or public requirements. Never use requirements, documents
  or data from previous employers or clients (NDA).
- Create a realistic synthetic example set in `examples/`, e.g. 20-30
  requirements for a fictional body-control or HVAC ECU (with numeric limits,
  timing, states, ASIL levels) so demos look credible to automotive testers.

## Milestones
1. Project skeleton, models, CSV/Excel import, synthetic example data, tests.
2. LLM provider abstraction + mock provider + test case generation.
3. Traceability matrix + Excel export.
4. Requirement quality/gap checks.
5. Streamlit review UI.
6. README, demo script, screenshots for showing potential clients.

Work milestone by milestone. At the end of each one, run the tests and
summarize what was built and what comes next.

## Setup

Requires Python 3.11 or newer. The commands are for Windows PowerShell; run them
from the project folder.

```powershell
py -m venv .venv
.venv\Scripts\python -m pip install -e ".[dev]"
```

## Run the tests

The tests run offline.

```powershell
.venv\Scripts\python -m pytest
```

## Check the requirements first

A vague requirement leads to a vague test. This finds requirements that are hard
to test, before you generate anything. It uses text rules, not a language model.

```powershell
.venv\Scripts\tracespec check examples/bcm_requirements.csv --out output/findings.xlsx
```

`--out` is optional. It writes the findings to Excel, for example to send them to
the author of the requirements.

| Level | Finding | Example |
|---|---|---|
| problem | Vague words | "as fast as possible", "low vehicle speed" |
| problem | Number without a unit | "below 11.8" |
| problem | Open value | "within TBD ms" |
| hint | Exact value without a tolerance | "retry after 10 s" |
| hint | No value at all | "shall activate the rear wiper" |

A hint is often acceptable, for example if your project defines general
tolerances. Findings never stop the other commands.

The rules work for English text and do not understand its meaning. They cannot
find a contradiction, a missing condition, or a missing reaction time if the
requirement contains another number. Some findings are false alarms: "mode 2" is
reported as a number without a unit.

## Choose a language model

TraceSpec sends requirement text only to the server you configure. There is no
default. Copy `.env.example` to `.env` and edit it, or set the same names as
environment variables, which take precedence.

| Setting | Meaning |
|---|---|
| `TRACESPEC_PROVIDER` | `mock` (offline placeholders) or `openai` (any OpenAI-compatible server) |
| `TRACESPEC_BASE_URL` | Server address, usually ending in `/v1` |
| `TRACESPEC_MODEL` | Model name as the server knows it |
| `TRACESPEC_API_KEY` | API key; leave empty for a local server |

Local model with [Ollama](https://ollama.com), so nothing leaves your machine:

```
TRACESPEC_PROVIDER=openai
TRACESPEC_BASE_URL=http://localhost:11434/v1
TRACESPEC_MODEL=<a model you have pulled>
```

Hosted API, which receives your requirement text and may charge for it:

```
TRACESPEC_PROVIDER=openai
TRACESPEC_BASE_URL=https://api.openai.com/v1
TRACESPEC_MODEL=<model name>
TRACESPEC_API_KEY=<your key>
```

Use a hosted API only with requirements you are allowed to share.

## Generate draft test cases

Try it offline with placeholder drafts:

```powershell
.venv\Scripts\tracespec generate examples/bcm_requirements.csv --out output/mock.json --provider mock
```

With a language model configured, start with a few requirements:

```powershell
.venv\Scripts\tracespec generate examples/bcm_requirements.csv --out output/drafts.json --only BCM-001 --only BCM-002
```

- Leave out `--only` to process the whole file.
- An existing result file is kept unless you add `--force`.
- The result file lists the drafts and every requirement that failed, with the
  reason. It is saved after each requirement, so Ctrl+C keeps finished drafts.
- Exit code: 0 if all succeeded, 1 if any requirement failed, 2 if generation
  could not start.

The results are drafts. A tester must review them before use.

### Number findings

Language models sometimes invent limits or garble numbers. TraceSpec compares
every number in a draft with its requirement and lists what it finds under
`number_findings` in the result file. It never changes a draft.

| Kind | Meaning | Counted as "to check" |
|---|---|---|
| `not_in_requirement` | The value is not in the requirement: `0.5 s` for "as fast as possible" | Yes |
| `different_unit` | The number is there, but with another unit or none | Yes |
| `test_point` | One step beside a limit: `101 N` for 100 N | No |

Some flagged values are correct, such as `0.5 s` for 500 ms or a value in the
middle of a range. **No finding does not mean that a draft is correct**: the
check cannot see swapped limits, contradictions, invented names or numbers
written as words.

## Review drafts and create the traceability matrix

1. Write the drafts to an Excel workbook:

   ```powershell
   .venv\Scripts\tracespec export output/mock.json --requirements examples/bcm_requirements.csv --out output/review.xlsx
   ```

2. Open `output/review.xlsx` in Excel. Set the status of each row to `accepted`
   or `rejected`. You can correct any text, add steps on a new line, and add
   your own test cases in new rows. Save the file.

3. Create the matrix:

   ```powershell
   .venv\Scripts\tracespec matrix output/review.xlsx --requirements examples/bcm_requirements.csv --out output/matrix.xlsx
   ```

The matrix workbook has a summary, one row per requirement, and the accepted
test cases. A requirement is:

| Coverage | Meaning |
|---|---|
| covered | At least one test case is accepted |
| outdated | Test cases were accepted, but only for an earlier version of the requirement |
| awaiting review | None is accepted yet, and at least one is still `draft` |
| only rejected | Every test case was rejected |
| not covered | There is no test case |

Good to know:

- Do not edit the requirement title, description or ASIL in the review workbook.
  They record what you reviewed, so an edit makes the test cases outdated.
- An accepted test case that contains `TBD` counts as covered, but the matrix
  names it, because it cannot be run yet.
- Any change of wording makes a requirement `outdated`, even a corrected typo.
  Only spaces and line breaks are ignored.
- Generate all drafts before you export. New drafts cannot be added to a review
  that has begun.
- `--force` replaces an existing workbook, including your review decisions.

### When requirements change

`matrix` compares the requirements file with the text you reviewed, and shows
changed requirements as `outdated`. To review their test cases again:

```powershell
.venv\Scripts\tracespec update output/review.xlsx --requirements examples/bcm_requirements.csv --out output/review-2.xlsx
```

In the new workbook, all test cases of a changed requirement are `draft` again,
also the rejected ones. The columns at the end show your previous status and the
previous requirement. All other decisions are kept, and the original workbook is
not changed. Review the drafts, then run `matrix` with the new workbook.

`update` names new requirements but does not add drafts for them, and it clears
any filter, so that no row to review stays hidden.
