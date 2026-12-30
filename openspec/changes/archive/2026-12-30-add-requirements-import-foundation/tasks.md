# Tasks

## 1. Project skeleton

- [x] 1.1 Add `pyproject.toml` (Python >=3.11, `pydantic`, `openpyxl`, `dev` extra with `pytest`), `tracespec/__init__.py` and `.gitignore` covering `.env`, `.venv`, `.idea/` and caches; verify `py -m venv .venv` then `.venv\Scripts\python -m pip install -e .[dev]` succeeds
- [x] 1.2 Add setup and test commands to `README.md` without changing the brief; verify the commands run as written and `pytest` starts

## 2. Data models

- [x] 2.1 Add the `Requirement` model with ASIL normalisation in `tracespec/models.py`; verify tests cover plain, prefixed, decomposed, empty and invalid values, and empty mandatory fields
- [x] 2.2 Add the `TestCase` model with technique and priority enums; verify tests cover every scenario in the `test-case-definition` spec

## 3. Import

- [x] 3.1 Add shared header mapping, row validation, error collection and `ImportResult` / `ImportFailed` in `tracespec/importers/common.py`; verify tests cover missing, repeated and unknown columns, empty values, duplicate ids, blank rows and header-only input
- [x] 3.2 Add the CSV reader; verify tests cover comma, semicolon, byte order mark, quoted multi-line text and non-UTF-8 input
- [x] 3.3 Add the Excel reader; verify tests with temporary workbooks cover first-sheet selection, numeric ids, blank rows and a corrupt file
- [x] 3.4 Add `load_requirements(path)`; verify tests cover format selection, unsupported extension, missing file and identical results for equivalent CSV and Excel input

## 4. Example data

- [x] 4.1 Write 20-30 BCM requirements in `examples/bcm_requirements.csv` and save the same table as `examples/bcm_requirements.xlsx`; verify a test imports both identically with no warnings and checks count, ASIL and component variety
- [x] 4.2 Add `examples/README.md` stating the data is synthetic, mapping requirements to the four techniques and listing the weak ids with their defects; verify a test checks every listed weak id exists

## 5. Milestone check

- [x] 5.1 Run the full test suite from a fresh virtual environment with no network-dependent tests; verify all pass and summarise what was built and what comes next

## Workflow follow-up

- Review, then archive this change before proposing Milestone 2 (LLM providers and test case generation).
