import pytest

from tracespec.importers import ImportFailed, load_requirements

HEADER = ["id", "title", "description"]


def test_only_the_first_sheet_is_read(write_xlsx):
    path = write_xlsx(
        [HEADER, ["R1", "T", "D"]], other_sheet_rows=[HEADER, ["R2", "T", "D"]]
    )

    assert [r.id for r in load_requirements(path).requirements] == ["R1"]


@pytest.mark.parametrize("value", [101, 101.0])
def test_numeric_id_has_no_decimal_point(write_xlsx, value):
    path = write_xlsx([HEADER, [value, "T", "D"]])

    assert load_requirements(path).requirements[0].id == "101"


def test_blank_rows_are_skipped_and_row_numbers_stay_correct(write_xlsx):
    path = write_xlsx([HEADER, ["R1", "T", "D"], [], ["R2", None, "D"]])

    with pytest.raises(ImportFailed) as failure:
        load_requirements(path)

    assert failure.value.errors == ["row 4: 'title' is empty"]


def test_corrupt_file(tmp_path):
    path = tmp_path / "broken.xlsx"
    path.write_bytes(b"this is not a workbook")

    with pytest.raises(ImportFailed, match="broken.xlsx is not a valid Excel workbook"):
        load_requirements(path)
