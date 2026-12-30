import pytest

from tracespec.importers import ImportFailed, load_requirements

TABLE = [
    ["id", "title", "description", "type", "ASIL", "component"],
    ["R2", "Lamp", "Switch on within 200 ms", "functional", "ASIL B", "Lighting"],
    ["R1", "Lock", "Lock all doors", "", "", ""],
]


def test_csv_and_excel_give_identical_results(write_csv, write_xlsx):
    csv_path = write_csv("".join(",".join(row) + "\n" for row in TABLE))
    xlsx_path = write_xlsx(TABLE)

    from_csv = load_requirements(csv_path)
    from_xlsx = load_requirements(str(xlsx_path))  # a plain string works too

    assert from_csv == from_xlsx
    assert [r.id for r in from_csv.requirements] == ["R2", "R1"]


def test_extension_is_matched_ignoring_case(write_csv):
    path = write_csv("id,title,description\nR1,T,D\n", name="REQ.CSV")

    assert len(load_requirements(path).requirements) == 1


@pytest.mark.parametrize("name", ["old.xls", "spec.docx", "noextension"])
def test_unsupported_format(tmp_path, name):
    with pytest.raises(ImportFailed, match=r"supported: \.csv and \.xlsx"):
        load_requirements(tmp_path / name)


def test_missing_file(tmp_path):
    with pytest.raises(ImportFailed, match="file not found.*nothing.csv"):
        load_requirements(tmp_path / "nothing.csv")
