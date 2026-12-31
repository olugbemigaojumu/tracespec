"""Read the first worksheet of an Excel file into a header row and data rows."""

from pathlib import Path

from tracespec.excel import ExcelError, as_text, open_workbook
from tracespec.importers.common import ImportFailed, Row


def read_xlsx(path: Path) -> tuple[list[str], list[Row]]:
    try:
        workbook = open_workbook(path, data_only=True)
    except ExcelError as error:
        raise ImportFailed([str(error)]) from None

    sheet = workbook.worksheets[0]
    records = [
        [as_text(value) for value in row] for row in sheet.iter_rows(values_only=True)
    ]

    if not records:
        raise ImportFailed([f"{path.name} is empty"])
    return records[0], list(enumerate(records[1:], start=2))
