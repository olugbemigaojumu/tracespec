"""Write the traceability matrix to an Excel workbook."""

from datetime import datetime

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from tracespec.excel import format_table, write_text
from tracespec.review import test_case_texts
from tracespec.trace.matrix import Coverage, Matrix

MATRIX_COLUMNS = {
    "Requirement ID": 16,
    "Title": 34,
    "ASIL": 8,
    "Component": 20,
    "Coverage": 17,
    "Accepted test cases": 24,
    "Accepted": 10,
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
            "\n".join(t.id for t in matrix.unfinished) or "none",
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
        if isinstance(value, int):
            sheet.cell(number, 2).value = value
        else:
            write_text(sheet.cell(number, 2), value)
        for cell in sheet[number]:
            cell.alignment = Alignment(wrap_text=True, vertical="top", horizontal="left")
    sheet.column_dimensions["A"].width = 40
    sheet.column_dimensions["B"].width = 60


def _write_matrix(workbook: Workbook, matrix: Matrix) -> None:
    sheet = workbook.create_sheet("Traceability")
    sheet.append(list(MATRIX_COLUMNS))
    for number, row in enumerate(matrix.rows, start=2):
        requirement = row.requirement
        texts = [
            requirement.id,
            requirement.title,
            requirement.asil or "",
            requirement.component or "",
            row.coverage,
            "\n".join(t.id for t in row.accepted),
        ]
        for column, text in enumerate(texts, start=1):
            write_text(sheet.cell(number, column), text)
        for column, group in enumerate((row.accepted, row.undecided, row.rejected), start=7):
            sheet.cell(number, column).value = len(group)
        write_text(sheet.cell(number, 10), "\n".join(t.id for t in row.unfinished))
    format_table(sheet, list(MATRIX_COLUMNS.values()))
    for number, row in enumerate(matrix.rows, start=2):
        sheet.cell(number, 5).fill = PatternFill("solid", fgColor=_COLOURS[row.coverage])


def _write_test_cases(workbook: Workbook, matrix: Matrix) -> None:
    sheet = workbook.create_sheet("Test cases")
    sheet.append(list(TEST_CASE_COLUMNS))
    accepted = [test_case for row in matrix.rows for test_case in row.accepted]
    for number, test_case in enumerate(accepted, start=2):
        texts = test_case_texts(test_case)
        for column, title in enumerate(TEST_CASE_COLUMNS, start=1):
            write_text(sheet.cell(number, column), texts[title])
    format_table(sheet, list(TEST_CASE_COLUMNS.values()))
