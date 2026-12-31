"""Write the traceability matrix to an Excel workbook."""

from datetime import datetime

from openpyxl import Workbook
from openpyxl.cell import Cell
from openpyxl.styles import Alignment, Font, PatternFill

from tracespec.excel import format_table, write_text
from tracespec.models import TestCase
from tracespec.review import test_case_texts
from tracespec.trace.matrix import Coverage, Matrix

MATRIX_COLUMNS = {
    "Requirement ID": 16,
    "Title": 34,
    "ASIL": 8,
    "Component": 20,
    "Coverage": 17,
    "Accepted test cases": 24,
    "Outdated test cases": 24,
    "Accepted": 10,
    "Outdated": 10,
    "Undecided": 11,
    "Rejected": 10,
    "Contains TBD": 24,
}

TEST_CASE_COLUMNS = {
    "Test case ID": 18,
    "Requirement ID": 16,
    "Title": 34,
    "Preconditions": 36,
    "Steps": 46,
    "Expected result": 40,
    "Technique": 25,
    "Priority": 10,
}

_COLOURS = {
    Coverage.COVERED: "C6EFCE",
    Coverage.OUTDATED: "D9C3E8",
    Coverage.AWAITING_REVIEW: "FFEB9C",
    Coverage.ONLY_REJECTED: "F8CBAD",
    Coverage.NOT_COVERED: "FFC7CE",
}


def build_matrix_workbook(
    matrix: Matrix, requirements_file: str, review_file: str, created_at: datetime
) -> Workbook:
    workbook = Workbook()
    _write_summary(workbook, matrix, requirements_file, review_file, created_at)
    _write_matrix(workbook, matrix)
    _write_test_cases(workbook, matrix)
    return workbook


def _ids(test_cases: list[TestCase]) -> str:
    return "\n".join(test_case.id for test_case in test_cases)


def _write(cell: Cell, value: str | int) -> None:
    if isinstance(value, int):
        cell.value = value
    else:
        write_text(cell, value)


def _write_summary(
    workbook: Workbook,
    matrix: Matrix,
    requirements_file: str,
    review_file: str,
    created_at: datetime,
) -> None:
    rows: list[tuple[str, str | int]] = [
        ("Requirements file", requirements_file),
        ("Review workbook", review_file),
        ("Created", created_at.strftime("%Y-%m-%d %H:%M %Z").strip()),
        ("Requirements", len(matrix.rows)),
        *((c.capitalize(), len(matrix.with_coverage(c))) for c in Coverage),
        ("Coverage", f"{matrix.percent_covered} %"),
        (
            "Accepted test cases that contain TBD",
            _ids(matrix.unfinished) or "none",
        ),
        (
            "Outdated test cases: accepted for an earlier version of the requirement "
            "(not counted or included)",
            _ids(matrix.outdated) or "none",
        ),
        (
            "Accepted test cases not checked for changed requirements",
            _ids(matrix.unchecked) or "none",
        ),
        (
            "Test cases for unknown requirements (not counted or included)",
            "\n".join(
                f"{u.test_case.id} ({u.status}) for {u.test_case.requirement_id}"
                for u in matrix.unknown
            )
            or "none",
        ),
    ]
    sheet = workbook.active
    sheet.title = "Summary"
    for number, (label, value) in enumerate(rows, start=1):
        write_text(sheet.cell(number, 1), label)
        sheet.cell(number, 1).font = Font(bold=True)
        _write(sheet.cell(number, 2), value)
        for cell in sheet[number]:
            cell.alignment = Alignment(wrap_text=True, vertical="top", horizontal="left")
    sheet.column_dimensions["A"].width = 40
    sheet.column_dimensions["B"].width = 60


def _write_matrix(workbook: Workbook, matrix: Matrix) -> None:
    sheet = workbook.create_sheet("Traceability")
    sheet.append(list(MATRIX_COLUMNS))
    for number, row in enumerate(matrix.rows, start=2):
        requirement = row.requirement
        values: dict[str, str | int] = {
            "Requirement ID": requirement.id,
            "Title": requirement.title,
            "ASIL": requirement.asil or "",
            "Component": requirement.component or "",
            "Coverage": row.coverage,
            "Accepted test cases": _ids(row.accepted),
            "Outdated test cases": _ids(row.outdated),
            "Accepted": len(row.accepted),
            "Outdated": len(row.outdated),
            "Undecided": len(row.undecided),
            "Rejected": len(row.rejected),
            "Contains TBD": _ids(row.unfinished),
        }
        for column, title in enumerate(MATRIX_COLUMNS, start=1):
            _write(sheet.cell(number, column), values[title])
    format_table(sheet, list(MATRIX_COLUMNS.values()))
    coverage_column = list(MATRIX_COLUMNS).index("Coverage") + 1
    for number, row in enumerate(matrix.rows, start=2):
        sheet.cell(number, coverage_column).fill = PatternFill("solid", fgColor=_COLOURS[row.coverage])


def _write_test_cases(workbook: Workbook, matrix: Matrix) -> None:
    sheet = workbook.create_sheet("Test cases")
    sheet.append(list(TEST_CASE_COLUMNS))
    accepted = [test_case for row in matrix.rows for test_case in row.accepted]
    for number, test_case in enumerate(accepted, start=2):
        texts = test_case_texts(test_case)
        for column, title in enumerate(TEST_CASE_COLUMNS, start=1):
            write_text(sheet.cell(number, column), texts[title])
    format_table(sheet, list(TEST_CASE_COLUMNS.values()))
