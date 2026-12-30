import pytest
from openpyxl import Workbook


@pytest.fixture
def write_csv(tmp_path):
    """Write text (or raw bytes) to a temporary CSV file and return its path."""

    def write(content, name="requirements.csv"):
        path = tmp_path / name
        if isinstance(content, str):
            content = content.encode("utf-8")
        path.write_bytes(content)
        return path

    return write


@pytest.fixture
def write_xlsx(tmp_path):
    """Write rows to the first sheet of a temporary workbook and return its path."""

    def write(rows, other_sheet_rows=None, name="requirements.xlsx"):
        workbook = Workbook()
        for row in rows:
            workbook.active.append(row)
        if other_sheet_rows:
            sheet = workbook.create_sheet("other")
            for row in other_sheet_rows:
                sheet.append(row)
        path = tmp_path / name
        workbook.save(path)
        return path

    return write
