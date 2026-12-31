import pytest
from openpyxl import Workbook, load_workbook

from tracespec.excel import ExcelError, MAX_CELL_LENGTH, save_workbook, write_text


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("=1+1", "=1+1"),
        ("#N/A", "#N/A"),
        ("007", "007"),
        ("-40 °C ± 2 µs", "-40 °C ± 2 µs"),
        ("bell\x07 removed", "bell removed"),
        ("line 1\r\nline 2", "line 1\nline 2"),
        ("", None),
    ],
)
def test_text_stays_text(tmp_path, text, expected):
    workbook = Workbook()
    write_text(workbook.active["A1"], text)
    save_workbook(workbook, tmp_path / "new folder" / "book.xlsx")

    # With data_only, a formula would be read back as None.
    cell = load_workbook(tmp_path / "new folder" / "book.xlsx", data_only=True).active["A1"]
    assert cell.value == expected


def test_too_long_text_is_an_error_and_not_cut_off():
    with pytest.raises(ExcelError, match="too long"):
        write_text(Workbook().active["A1"], "x" * (MAX_CELL_LENGTH + 1))


def test_file_open_elsewhere_keeps_the_old_file(tmp_path, monkeypatch):
    path = tmp_path / "book.xlsx"
    path.write_bytes(b"old")

    def fail(source, target):
        raise PermissionError

    monkeypatch.setattr("tracespec.excel.os.replace", fail)

    with pytest.raises(ExcelError, match="open in Excel"):
        save_workbook(Workbook(), path)
    assert path.read_bytes() == b"old"
    assert list(tmp_path.iterdir()) == [path]
