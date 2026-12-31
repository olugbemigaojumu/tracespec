"""Write quality findings to an Excel workbook for the requirements author."""

from openpyxl import Workbook

from tracespec.excel import format_table, write_text
from tracespec.models import Requirement
from tracespec.quality.rules import QualityFinding

# Column titles and widths.
COLUMNS = {
    "Requirement ID": 16,
    "Title": 28,
    "Description": 60,
    "Level": 10,
    "Text": 24,
    "Finding": 40,
    "Comment": 36,
}


def build_quality_report(
    checked: list[tuple[Requirement, list[QualityFinding]]],
) -> Workbook:
    """Create a workbook with one row per finding."""
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Findings"
    sheet.append(list(COLUMNS))
    row = 2
    for requirement, findings in checked:
        for finding in findings:
            texts = [
                requirement.id,
                requirement.title,
                requirement.description,
                finding.level,
                finding.text,
                finding.message,
            ]
            for column, text in enumerate(texts, start=1):
                write_text(sheet.cell(row, column), text)
            row += 1
    format_table(sheet, list(COLUMNS.values()))
    return workbook
