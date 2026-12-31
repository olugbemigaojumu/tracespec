"""Review of draft test cases in an Excel workbook.

Writing and reading are in one module, so both use the same list of columns.
"""

import re
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from openpyxl import Workbook
from openpyxl.worksheet.datavalidation import DataValidation
from pydantic import ValidationError

from tracespec.excel import as_text, format_table, open_workbook, write_text
from tracespec.generation.results import GenerationResult
from tracespec.models import Priority, Requirement, Technique, TestCase

SHEET_NAME = "Review"

# Column titles and widths, in the order shown to the reviewer.
COLUMNS = {
    "Test case ID": 18,
    "Requirement ID": 15,
    "Requirement title": 24,
    "Requirement description": 45,
    "Title": 32,
    "Preconditions": 36,
    "Steps": 45,
    "Expected result": 38,
    "Technique": 24,
    "Priority": 10,
    "Number findings": 32,
    "Status": 12,
    "Comment": 30,
}

# The columns read back into a test case. The others only inform the reviewer.
FIELD_COLUMNS = {
    "id": "Test case ID",
    "requirement_id": "Requirement ID",
    "title": "Title",
    "preconditions": "Preconditions",
    "steps": "Steps",
    "expected_result": "Expected result",
    "technique": "Technique",
    "priority": "Priority",
}

_SPARE_ROWS = 500  # rows below the drafts that also get the drop-down lists


class ReviewStatus(StrEnum):
    DRAFT = "draft"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


@dataclass
class ReviewedTestCase:
    test_case: TestCase
    status: ReviewStatus
    comment: str = ""


class ReviewError(Exception):
    """The review cannot be written or read. `errors` lists every problem."""

    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("Problems with the review:\n" + "\n".join(f"- {e}" for e in errors))


def build_review(result: GenerationResult, requirements: list[Requirement]) -> Workbook:
    """Create the review workbook with one row per draft."""
    requirement_by_id = {r.id: r for r in requirements}
    unknown = dict.fromkeys(
        t.requirement_id
        for t in result.test_cases
        if t.requirement_id not in requirement_by_id
    )
    if unknown:
        raise ReviewError([f"'{id}' is not in the requirements file" for id in unknown])

    findings: dict[str, list[str]] = {}
    for finding in result.number_findings:
        text = f"{finding.value}: {finding.message}"
        findings.setdefault(finding.test_case_id, []).append(text)

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = SHEET_NAME
    sheet.append(list(COLUMNS))
    for row, test_case in enumerate(result.test_cases, start=2):
        requirement = requirement_by_id[test_case.requirement_id]
        texts = {
            "Requirement title": requirement.title,
            "Requirement description": requirement.description,
            "Number findings": "\n".join(findings.get(test_case.id, [])),
            "Status": ReviewStatus.DRAFT,
            "Comment": "",
        } | test_case_texts(test_case)
        for column, title in enumerate(COLUMNS, start=1):
            write_text(sheet.cell(row, column), texts[title])

    format_table(sheet, list(COLUMNS.values()))
    last_row = len(result.test_cases) + 1 + _SPARE_ROWS
    for title, choices in (
        ("Status", ReviewStatus),
        ("Technique", Technique),
        ("Priority", Priority),
    ):
        letter = sheet.cell(1, list(COLUMNS).index(title) + 1).column_letter
        choice_list = DataValidation(type="list", formula1=f'"{",".join(choices)}"')
        choice_list.add(f"{letter}2:{letter}{last_row}")
        sheet.add_data_validation(choice_list)
    return workbook


def test_case_texts(test_case: TestCase) -> dict[str, str]:
    """Return the cell texts of a test case by column title."""
    steps = [f"{n}. {_one_line(s)}" for n, s in enumerate(test_case.steps, start=1)]
    return {
        "Test case ID": test_case.id,
        "Requirement ID": test_case.requirement_id,
        "Title": test_case.title,
        "Preconditions": "\n".join(_one_line(p) for p in test_case.preconditions),
        "Steps": "\n".join(steps),
        "Expected result": test_case.expected_result,
        "Technique": test_case.technique,
        "Priority": test_case.priority,
    }


def _one_line(text: str) -> str:
    """A line break inside a step would look like a second step."""
    return re.sub(r"\s*[\r\n]+\s*", " ", text)


def read_review(path: Path) -> list[ReviewedTestCase]:
    """Read every reviewed test case, or raise with all problems found."""
    # data_only=False: if the reviewer types "=...", we get that text. Reading
    # the result of the formula instead could silently give an empty cell.
    workbook = open_workbook(path, data_only=False)
    if SHEET_NAME not in workbook.sheetnames:
        raise ReviewError([f"{path.name} has no sheet '{SHEET_NAME}'"])

    rows = [
        [as_text(value).strip() for value in row]
        for row in workbook[SHEET_NAME].iter_rows(values_only=True)
    ]
    header = [title.lower() for title in rows[0]] if rows else []
    missing = [
        title for title in (*FIELD_COLUMNS.values(), "Status") if title.lower() not in header
    ]
    if missing:
        raise ReviewError([f"column '{title}' is missing" for title in missing])

    reviewed = []
    errors = []
    first_row_of_id: dict[str, int] = {}
    for number, cells in enumerate(rows[1:], start=2):
        if not any(cells):
            continue
        texts = dict(zip(header, cells))

        test_case_id = texts[FIELD_COLUMNS["id"].lower()]
        if test_case_id in first_row_of_id:
            errors.append(
                f"row {number}: duplicate test case id '{test_case_id}' "
                f"(first used in row {first_row_of_id[test_case_id]})"
            )
        elif test_case_id:
            first_row_of_id[test_case_id] = number

        status_text = texts["status"].lower() or ReviewStatus.DRAFT
        if status_text not in list(ReviewStatus):
            errors.append(
                f"row {number}: unknown status '{texts['status']}' "
                f"(use {', '.join(ReviewStatus)})"
            )
            status_text = ReviewStatus.DRAFT  # keep checking the rest of the row

        try:
            test_case = _read_test_case(texts)
        except ValidationError as error:
            errors.extend(_describe(number, texts, error))
            continue
        reviewed.append(
            ReviewedTestCase(test_case, ReviewStatus(status_text), texts.get("comment", ""))
        )

    if errors:
        raise ReviewError(errors)
    return reviewed


def _read_test_case(texts: dict[str, str]) -> TestCase:
    values: dict[str, object] = {
        field: texts[title.lower()] for field, title in FIELD_COLUMNS.items()
    }
    for field in ("preconditions", "steps"):
        lines = [line.strip() for line in texts[field].split("\n")]
        values[field] = [line for line in lines if line]
    # Remove our own numbering, "1." or "1)". Preconditions have none, and may
    # begin with a value.
    values["steps"] = [re.sub(r"^\d+[.)]\s+", "", step) for step in values["steps"]]
    return TestCase(**values)


def _describe(number: int, texts: dict[str, str], error: ValidationError) -> list[str]:
    messages = []
    for problem in error.errors():
        title = FIELD_COLUMNS[problem["loc"][0]]
        reason = f": {problem['msg']}" if texts[title.lower()] else " is empty"
        messages.append(f"row {number}: '{title}'{reason}")
    return messages
