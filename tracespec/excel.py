"""Safe reading and writing of Excel files, shared by all workbooks."""

import os
import re
from pathlib import Path
from zipfile import BadZipFile

from openpyxl import Workbook, load_workbook
from openpyxl.cell import Cell
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.utils.exceptions import InvalidFileException
from openpyxl.worksheet.worksheet import Worksheet

MAX_CELL_LENGTH = 32767  # a limit of Excel itself

# Excel files cannot contain these. Tab and line break are allowed.
_CONTROL_CHARACTERS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")

_HEADER_FILL = PatternFill("solid", fgColor="D9E1F2")


class ExcelError(Exception):
    """An Excel file cannot be read or written."""


def clean_text(text: str) -> str:
    """Return the text as an Excel cell can hold it."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return _CONTROL_CHARACTERS.sub("", text)


def write_text(cell: Cell, text: str) -> None:
    """Put text into a cell so that Excel never treats it as a formula."""
    text = clean_text(text)
    if len(text) > MAX_CELL_LENGTH:
        # openpyxl would cut the text off without saying so.
        raise ExcelError(
            f"the text beginning '{text[:40]}' is too long for an Excel cell"
        )
    cell.value = text or None
    if text:
        cell.data_type = "s"  # otherwise "=..." would become a formula


def as_text(value: object) -> str:
    """Return a cell value as the text the author sees."""
    if value is None:
        return ""
    # Excel may store the id 101 as 101.0.
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def format_table(sheet: Worksheet, widths: list[int]) -> None:
    """Style a sheet whose first row is a header."""
    for number, width in enumerate(widths, start=1):
        sheet.column_dimensions[get_column_letter(number)].width = width
    for row in sheet.iter_rows():
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    for cell in sheet[1]:
        cell.font = Font(bold=True)
        cell.fill = _HEADER_FILL
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions


def open_workbook(path: Path, data_only: bool) -> Workbook:
    """Open a workbook. `data_only` gives formula results, not the formulas."""
    try:
        return load_workbook(path, data_only=data_only)
    # SyntaxError covers damaged XML inside the file.
    except (BadZipFile, InvalidFileException, KeyError, ValueError, SyntaxError) as error:
        raise ExcelError(f"{path.name} is not a valid Excel workbook: {error}") from None


def save_workbook(workbook: Workbook, path: Path) -> None:
    """Write the file in one step, so a crash cannot leave half a file."""
    temporary = path.with_name(path.name + ".tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            workbook.save(temporary)
            os.replace(temporary, path)
        finally:
            # Already gone after a successful replace.
            temporary.unlink(missing_ok=True)
    except PermissionError:
        raise ExcelError(
            f"cannot write {path}; if it is open in Excel, close it and try again"
        ) from None
    except OSError as error:
        raise ExcelError(f"cannot write {path}: {error}") from None
