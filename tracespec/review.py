"""Review of draft test cases in an Excel workbook.

Writing and reading are in one module, so both use the same list of columns.
"""

import re
from copy import copy
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.worksheet import Worksheet
from pydantic import ValidationError

from tracespec.excel import as_text, clean_text, format_table, open_workbook, write_text
from tracespec.generation.number_check import NumberFinding, check_numbers
from tracespec.generation.results import GenerationResult
from tracespec.models import Priority, Requirement, Technique, TestCase

SHEET_NAME = "Review"

# Column titles and widths, in the order shown to the reviewer.
COLUMNS = {
    "Test case ID": 18,
    "Requirement ID": 15,
    "Requirement title": 24,
    "Requirement description": 45,
    "Requirement ASIL": 13,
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


@dataclass(frozen=True)
class RequirementText:
    """The version of a requirement that the reviewer saw.

    None means that the workbook has no such column, so it cannot be compared.
    """

    title: str | None
    description: str
    asil: str | None


@dataclass
class ReviewedTestCase:
    test_case: TestCase
    status: ReviewStatus
    comment: str = ""
    # None if the row has no requirement description, for example because the
    # reviewer added it.
    requirement_text: RequirementText | None = None
    row: int = 0  # the row in the review workbook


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
        findings.setdefault(finding.test_case_id, []).append(_finding_text(finding))

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = SHEET_NAME
    sheet.append(list(COLUMNS))
    for row, test_case in enumerate(result.test_cases, start=2):
        requirement = requirement_by_id[test_case.requirement_id]
        texts = {
            "Requirement title": requirement.title,
            "Requirement description": requirement.description,
            "Requirement ASIL": requirement.asil or "",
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


def _finding_text(finding: NumberFinding) -> str:
    return f"{finding.value}: {finding.message}"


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
            ReviewedTestCase(
                test_case,
                ReviewStatus(status_text),
                comment=texts.get("comment", ""),
                requirement_text=_read_requirement_text(texts),
                row=number,
            )
        )

    if errors:
        raise ReviewError(errors)
    return reviewed


def _read_requirement_text(texts: dict[str, str]) -> RequirementText | None:
    description = texts.get("requirement description")
    if not description:
        return None
    return RequirementText(
        texts.get("requirement title"), description, texts.get("requirement asil")
    )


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


@dataclass
class ChangeCheck:
    """Test case ids whose requirement changed, or could not be compared."""

    changed: set[str]
    unchecked: set[str]


def find_changes(
    requirements: list[Requirement], reviewed: list[ReviewedTestCase]
) -> ChangeCheck:
    """Compare what the reviewer saw with the current requirements.

    Every command uses this function, so they always agree. Test cases for
    unknown requirements are in neither set.
    """
    check = ChangeCheck(changed=set(), unchecked=set())
    for requirement in requirements:
        items = [r for r in reviewed if r.test_case.requirement_id == requirement.id]
        with_text = [r for r in items if r.requirement_text]
        without_text = {r.test_case.id for r in items if not r.requirement_text}

        changed = {
            r.test_case.id
            for r in with_text
            if _is_different(r.requirement_text, requirement)
        }
        check.changed |= changed
        # A row without text follows the other rows of its requirement.
        if changed:
            check.changed |= without_text
        elif not with_text:
            check.unchecked |= without_text
    return check


def _is_different(seen: RequirementText, requirement: Requirement) -> bool:
    pairs = (
        (seen.title, requirement.title),
        (seen.description, requirement.description),
        (seen.asil, requirement.asil or ""),
    )
    return any(old is not None and _plain(old) != _plain(new) for old, new in pairs)


def _plain(text: str) -> str:
    """Ignore layout: Excel and CSV files differ in spaces and line breaks."""
    return " ".join(clean_text(text).split())


# Columns that an update needs, with widths. Missing ones are added at the end.
_UPDATE_COLUMNS = {
    title: COLUMNS[title]
    for title in (
        "Requirement title",
        "Requirement description",
        "Requirement ASIL",
        "Number findings",
    )
} | {"Previous status": 12, "Previous requirement": 45}


@dataclass
class ReviewUpdate:
    workbook: Workbook
    changed: list[ReviewedTestCase]  # these need a new decision
    unchecked: list[ReviewedTestCase]  # no earlier requirement text to compare with
    unknown: list[ReviewedTestCase]  # the requirement is no longer in the file
    without_tests: list[Requirement]


def update_review(path: Path, requirements: list[Requirement]) -> ReviewUpdate:
    """Bring a review up to date with new requirements.

    The workbook is edited, not built again, so that the reviewer's own columns
    and formatting survive. The file at `path` is not changed.
    """
    reviewed = read_review(path)
    check = find_changes(requirements, reviewed)
    requirement_by_id = {r.id: r for r in requirements}

    workbook = open_workbook(path, data_only=False)
    sheet = workbook[SHEET_NAME]
    column_of = _add_missing_columns(sheet)
    _show_all_rows(sheet)

    for item in reviewed:
        requirement = requirement_by_id.get(item.test_case.requirement_id)
        if requirement is None:
            continue
        is_changed = item.test_case.id in check.changed
        texts = {}
        if is_changed:
            # A row still undecided since the last update keeps the version that
            # the reviewer last decided on.
            previous = sheet.cell(item.row, column_of["previous status"]).value
            if item.status is not ReviewStatus.DRAFT or not previous:
                texts["Previous status"] = item.status
                texts["Previous requirement"] = _show_requirement(item.requirement_text)
            findings = check_numbers(requirement, item.test_case)
            texts["Number findings"] = "\n".join(_finding_text(f) for f in findings)
            texts["Status"] = ReviewStatus.DRAFT

        # Fill gaps in unchanged rows too, so the next comparison is complete.
        seen = item.requirement_text or RequirementText(None, "", None)
        if is_changed or seen.title is None:
            texts["Requirement title"] = requirement.title
        if is_changed or not seen.description:
            texts["Requirement title"] = requirement.title
            texts["Requirement description"] = requirement.description
        if is_changed or seen.asil is None:
            texts["Requirement ASIL"] = requirement.asil or ""

        for title, text in texts.items():
            cell = sheet.cell(item.row, column_of[title.lower()])
            write_text(cell, text)
            cell.alignment = Alignment(wrap_text=True, vertical="top")

    with_tests = {r.test_case.requirement_id for r in reviewed}
    return ReviewUpdate(
        workbook,
        changed=[r for r in reviewed if r.test_case.id in check.changed],
        unchecked=[r for r in reviewed if r.test_case.id in check.unchecked],
        unknown=[r for r in reviewed if r.test_case.requirement_id not in requirement_by_id],
        without_tests=[r for r in requirements if r.id not in with_tests],
    )


def _add_missing_columns(sheet: Worksheet) -> dict[str, int]:
    """Return the column number of each title, in lower case."""
    column_of = {
        as_text(cell.value).strip().lower(): cell.column for cell in sheet[1] if cell.value
    }
    for title, width in _UPDATE_COLUMNS.items():
        if title.lower() in column_of:
            continue
        cell = sheet.cell(1, sheet.max_column + 1)
        write_text(cell, title)
        cell._style = copy(sheet.cell(1, column_of["status"])._style)
        sheet.column_dimensions[cell.column_letter].width = width
        column_of[title.lower()] = cell.column
    return column_of


def _show_all_rows(sheet: Worksheet) -> None:
    """Remove filters. A row that needs a new decision must not stay hidden."""
    if sheet.auto_filter.ref:
        sheet.auto_filter.filterColumn = []
        sheet.auto_filter.ref = sheet.dimensions
    for dimension in sheet.row_dimensions.values():
        dimension.hidden = False


def _show_requirement(seen: RequirementText | None) -> str:
    if seen is None:
        return "not recorded"
    asil = "not recorded" if seen.asil is None else seen.asil or "none"
    return f"{seen.title or ''}\n{seen.description}\nASIL: {asil}".strip()
