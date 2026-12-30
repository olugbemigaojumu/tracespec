"""Read a CSV file into a header row and data rows."""

import csv
import io
from pathlib import Path

from tracespec.importers.common import ImportFailed, Row


def read_csv(path: Path) -> tuple[list[str], list[Row]]:
    try:
        # "utf-8-sig" also removes the byte order mark that Excel adds.
        text = path.read_bytes().decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ImportFailed(
            [f"{path.name} is not UTF-8. In Excel, save it as 'CSV UTF-8'."]
        ) from None

    # Some locales, German for example, export with semicolons.
    first_line = text.split("\n", 1)[0]
    delimiter = ";" if first_line.count(";") > first_line.count(",") else ","

    # newline="" keeps line breaks inside quoted cells intact. strict=True makes
    # a missing closing quote an error instead of swallowing the following rows.
    reader = csv.reader(
        io.StringIO(text, newline=""), delimiter=delimiter, strict=True
    )
    try:
        records = list(reader)
    except csv.Error as error:
        raise ImportFailed(
            [f"{path.name} is not valid CSV near line {reader.line_num}: {error}"]
        ) from None

    if not records:
        raise ImportFailed([f"{path.name} is empty"])
    return records[0], list(enumerate(records[1:], start=2))
