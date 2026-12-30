"""Validation shared by all importers.

A reader only turns a file into a header row and data rows of text. Everything
else happens here, so CSV and Excel files are always judged the same way.
"""

from dataclasses import dataclass, field

from pydantic import ValidationError

from tracespec.models import Requirement

REQUIRED_COLUMNS = ("id", "title", "description")
OPTIONAL_COLUMNS = ("type", "asil", "component")

# (row number as a spreadsheet shows it, cell texts)
Row = tuple[int, list[str]]


class ImportFailed(Exception):
    """Nothing was imported. `errors` lists every problem found."""

    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("Import failed:\n" + "\n".join(f"- {e}" for e in errors))


@dataclass
class ImportResult:
    requirements: list[Requirement]
    warnings: list[str] = field(default_factory=list)


def build_requirements(header: list[str], rows: list[Row]) -> ImportResult:
    """Check the header and every row; return all requirements or raise."""
    # Skip fully empty rows.
    rows = [(number, cells) for number, cells in rows if any(c.strip() for c in cells)]

    columns, warnings = _map_columns(header, rows)

    requirements = []
    errors = []
    first_row_of_id: dict[str, int] = {}

    for number, cells in rows:
        # A value beyond the last header usually means an unquoted delimiter,
        # which would silently cut a description short.
        if any(c.strip() for c in cells[len(header) :]):
            errors.append(
                f"row {number}: more values than columns "
                "(is there an unquoted delimiter in the text?)"
            )
            continue

        values = {
            name: cells[position].strip() if position < len(cells) else ""
            for name, position in columns.items()
        }

        requirement_id = values["id"]
        if requirement_id in first_row_of_id:
            errors.append(
                f"row {number}: duplicate id '{requirement_id}' "
                f"(first used in row {first_row_of_id[requirement_id]})"
            )
        elif requirement_id:
            first_row_of_id[requirement_id] = number

        try:
            requirements.append(Requirement(**values))
        except ValidationError as error:
            errors.extend(_describe(number, values, error))

    if not rows:
        errors.append("no requirements found below the header row")
    if errors:
        raise ImportFailed(errors)
    return ImportResult(requirements, warnings)


def _map_columns(header: list[str], rows: list[Row]) -> tuple[dict[str, int], list[str]]:
    """Find the position of each known column, ignoring case and spaces."""
    columns: dict[str, int] = {}
    warnings = []
    errors = []

    for position, title in enumerate(header):
        name = title.strip().lower()
        if name in REQUIRED_COLUMNS + OPTIONAL_COLUMNS:
            if name in columns:
                errors.append(f"column '{name}' appears more than once")
            columns[name] = position
        elif name:
            warnings.append(f"column '{title.strip()}' was ignored")
        elif any(position < len(c) and c[position].strip() for _, c in rows):
            warnings.append(f"column {position + 1} has no header and was ignored")

    errors.extend(
        f"required column '{name}' is missing"
        for name in REQUIRED_COLUMNS
        if name not in columns
    )
    if errors:
        raise ImportFailed(errors)
    return columns, warnings


def _describe(number: int, values: dict[str, str], error: ValidationError) -> list[str]:
    """Turn pydantic's error report into one readable line per problem."""
    messages = []
    for problem in error.errors():
        name = problem["loc"][0]
        if not values[name]:
            messages.append(f"row {number}: '{name}' is empty")
        else:
            reason = problem["msg"].removeprefix("Value error, ")
            messages.append(f"row {number}: '{name}': {reason}")
    return messages
