"""Load requirements from CSV or Excel files."""

from pathlib import Path

from tracespec.importers.common import ImportFailed, ImportResult, build_requirements
from tracespec.importers.csv_reader import read_csv
from tracespec.importers.xlsx_reader import read_xlsx

__all__ = ["ImportFailed", "ImportResult", "load_requirements"]

_READERS = {".csv": read_csv, ".xlsx": read_xlsx}


def load_requirements(path: str | Path) -> ImportResult:
    """Import a requirements file; raise ImportFailed if anything is wrong."""
    path = Path(path)

    reader = _READERS.get(path.suffix.lower())
    if reader is None:
        supported = " and ".join(_READERS)
        raise ImportFailed(
            [f"{path.name}: unsupported format (supported: {supported})"]
        )
    if not path.is_file():
        raise ImportFailed([f"file not found: {path}"])

    try:
        header, rows = reader(path)
    except OSError as error:  # for example, no permission to read the file
        raise ImportFailed([f"cannot read {path.name}: {error}"]) from None

    return build_requirements(header, rows)
