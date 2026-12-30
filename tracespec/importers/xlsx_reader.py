"""Read the first worksheet of an Excel file into a header row and data rows."""

from pathlib import Path
from zipfile import BadZipFile

from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException

from tracespec.importers.common import ImportFailed, Row


def read_xlsx(path: Path) -> tuple[list[str], list[Row]]:
    try:
        # data_only=True gives the result of a formula, not the formula itself.
        workbook = load_workbook(path, data_only=True)
    # SyntaxError covers damaged XML inside the file.
    except (BadZipFile, InvalidFileException, KeyError, ValueError, SyntaxError) as error:
        raise ImportFailed(
            [f"{path.name} is not a valid Excel workbook: {error}"]
        ) from None

    sheet = workbook.worksheets[0]
    records = [
        [_as_text(value) for value in row] for row in sheet.iter_rows(values_only=True)
    ]

    if not records:
        raise ImportFailed([f"{path.name} is empty"])
    return records[0], list(enumerate(records[1:], start=2))


def _as_text(value: object) -> str:
    if value is None:
        return ""
    # Excel may store the id 101 as 101.0.
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)
