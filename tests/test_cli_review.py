"""The commands `export` and `matrix`, run in the order a tester would."""

import pytest
from openpyxl import load_workbook

from tracespec import cli
from tracespec.review import COLUMNS

CSV = "id,title,description\nR1,Fuse,Off above 100 N\nR2,Lamp,On\nR3,Horn,Loud\n"


@pytest.fixture
def requirements(write_csv):
    return write_csv(CSV)


@pytest.fixture
def drafts(requirements, tmp_path, monkeypatch, scripted_provider, make_answer):
    """Two drafts for R1, the first with an invented number, and one for R2."""
    answers = [
        make_answer({"expected_result": "Off within 7 s"}, {"expected_result": "Off"}),
        make_answer({"expected_result": "On within TBD ms"}),
    ]
    monkeypatch.setattr(
        cli.generate, "create_provider", lambda settings, name: scripted_provider(answers)
    )
    path = tmp_path / "drafts.json"
    options = ["--only", "R1", "--only", "R2"]
    assert cli.main(["generate", str(requirements), "--out", str(path), *options]) == 0
    return path


@pytest.fixture
def review(drafts, requirements, tmp_path):
    path = tmp_path / "review.xlsx"
    assert run("export", drafts, requirements, path) == 0
    return path


def run(command, file, requirements, out, *options):
    return cli.main(
        [command, str(file), "--requirements", str(requirements), "--out", str(out), *options]
    )


def set_cells(path, column, values):
    workbook = load_workbook(path)
    for row, value in enumerate(values, start=2):
        workbook.active.cell(row, list(COLUMNS).index(column) + 1).value = value
    workbook.save(path)


def test_export(drafts, requirements, tmp_path, capsys):
    review = tmp_path / "review.xlsx"

    assert run("export", drafts, requirements, review) == 0

    output = capsys.readouterr().out
    assert "3 drafts written to" in output
    assert "Drafts to check: 1" in output
    assert load_workbook(review).active.max_row == 4


def test_existing_review_is_kept_unless_forced(review, drafts, requirements, capsys):
    set_cells(review, "Status", ["accepted"])
    before = review.read_bytes()

    assert run("export", drafts, requirements, review) == 2
    assert review.read_bytes() == before
    assert "review decisions" in capsys.readouterr().err

    assert run("export", drafts, requirements, review, "--force") == 0


def test_export_needs_every_requirement(drafts, write_csv, tmp_path, capsys):
    other = write_csv("id,title,description\nR1,Fuse,Off\n", name="other.csv")

    assert run("export", drafts, other, tmp_path / "x.xlsx") == 2
    assert "'R2' is not in the requirements file" in capsys.readouterr().err
    assert not (tmp_path / "x.xlsx").exists()


@pytest.mark.parametrize("name", ["requirements.csv", "missing.json"])
def test_export_needs_a_result_file(requirements, tmp_path, name, capsys):
    assert run("export", tmp_path / name, requirements, tmp_path / "x.xlsx") == 2
    assert name in capsys.readouterr().err


def test_matrix_shows_gaps_and_unfinished_tests(review, requirements, tmp_path, capsys):
    set_cells(review, "Status", ["rejected", "rejected", "accepted"])
    out = tmp_path / "matrix.xlsx"

    assert run("matrix", review, requirements, out) == 0

    output = capsys.readouterr().out
    assert "33 % of 3 requirements covered" in output
    assert "covered: 1\n" in output
    assert "only rejected: 1 (R1)" in output
    assert "not covered: 1 (R3)" in output
    assert "contain TBD: TC-R2-01" in output
    assert load_workbook(out).sheetnames == ["Summary", "Traceability", "Test cases"]


def test_matrix_names_unknown_requirements(review, requirements, tmp_path, capsys):
    set_cells(review, "Requirement ID", ["BCM-099"])

    assert run("matrix", review, requirements, tmp_path / "matrix.xlsx") == 0
    assert "TC-R1-01, unknown requirement BCM-099" in capsys.readouterr().out


def test_matrix_stops_on_an_invalid_review(review, requirements, tmp_path, capsys):
    set_cells(review, "Status", ["accepted", "ok"])
    out = tmp_path / "matrix.xlsx"

    assert run("matrix", review, requirements, out) == 2
    assert "row 3: unknown status 'ok'" in capsys.readouterr().err
    assert not out.exists()


def test_matrix_needs_an_existing_review(requirements, tmp_path, capsys):
    assert run("matrix", tmp_path / "no.xlsx", requirements, tmp_path / "m.xlsx") == 2
    assert "no.xlsx" in capsys.readouterr().err


def test_existing_matrix_is_kept_unless_forced(review, requirements, tmp_path):
    out = tmp_path / "matrix.xlsx"
    out.write_bytes(b"old")

    assert run("matrix", review, requirements, out) == 2
    assert out.read_bytes() == b"old"
    assert run("matrix", review, requirements, out, "--force") == 0


def test_input_files_are_never_overwritten(review, requirements):
    for path in (review, requirements):
        before = path.read_bytes()
        assert run("matrix", review, requirements, path, "--force") == 2
        assert path.read_bytes() == before


# Changed requirements


@pytest.fixture
def new_requirements(write_csv):
    """R1 has a new limit, R3 is gone and R4 is new."""
    text = CSV.replace("100 N", "90 N").replace("R3,Horn,Loud", "R4,Seat,Warm")
    return write_csv(text, name="new.csv")


def test_matrix_shows_outdated_tests(review, new_requirements, tmp_path, capsys):
    set_cells(review, "Status", ["accepted", "rejected", "accepted"])

    assert run("matrix", review, new_requirements, tmp_path / "matrix.xlsx") == 0

    output = capsys.readouterr().out
    assert "33 % of 3 requirements covered" in output
    assert "outdated: 1 (R1)" in output
    assert "earlier version of the requirement: TC-R1-01\n" in output
    assert "Use tracespec update" in output


def test_matrix_names_unchecked_tests(review, requirements, tmp_path, capsys):
    set_cells(review, "Status", ["accepted", "accepted", "accepted"])
    set_cells(review, "Requirement description", [None, None])

    assert run("matrix", review, requirements, tmp_path / "matrix.xlsx") == 0

    output = capsys.readouterr().out
    assert "no requirement text in the review: TC-R1-01, TC-R1-02\n" in output
    assert "Use tracespec update" not in output


def test_matrix_warns_about_a_workbook_without_asil(review, requirements, tmp_path, capsys):
    workbook = load_workbook(review)
    workbook.active.delete_cols(list(COLUMNS).index("Requirement ASIL") + 1)
    workbook.save(review)

    assert run("matrix", review, requirements, tmp_path / "matrix.xlsx") == 0
    assert "a changed ASIL cannot be found" in capsys.readouterr().err


def test_update_then_matrix(review, new_requirements, tmp_path, capsys):
    set_cells(review, "Status", ["accepted", "rejected", "accepted"])
    before = review.read_bytes()
    updated = tmp_path / "review-2.xlsx"

    assert run("update", review, new_requirements, updated) == 0

    output = capsys.readouterr().out
    assert "Changed requirements: R1\n" in output
    assert "need a new decision: 2" in output
    assert "without test cases in this review: R4" in output
    assert review.read_bytes() == before

    set_cells(updated, "Status", ["accepted"])
    assert run("matrix", updated, new_requirements, tmp_path / "matrix.xlsx") == 0
    assert "covered: 2\n" in capsys.readouterr().out


def test_update_names_removed_requirements(review, write_csv, tmp_path, capsys):
    only_r2 = write_csv("id,title,description\nR2,Lamp,On\n", name="less.csv")

    assert run("update", review, only_r2, tmp_path / "new.xlsx") == 0
    assert "TC-R1-02, unknown requirement R1" in capsys.readouterr().out


def test_nothing_to_update(review, requirements, tmp_path, capsys):
    set_cells(review, "Status", ["accepted", "rejected"])
    updated = tmp_path / "new.xlsx"

    assert run("update", review, requirements, updated) == 0
    assert "No requirement has changed." in capsys.readouterr().out
    status = list(COLUMNS).index("Status") + 1
    sheet = load_workbook(updated).active
    assert [sheet.cell(r, status).value for r in (2, 3, 4)] == ["accepted", "rejected", "draft"]


def test_update_never_overwrites_the_original(review, new_requirements):
    before = review.read_bytes()

    assert run("update", review, new_requirements, review, "--force") == 2
    assert review.read_bytes() == before


def test_update_keeps_another_existing_file_unless_forced(review, requirements, tmp_path):
    out = tmp_path / "other.xlsx"
    out.write_bytes(b"old")

    assert run("update", review, requirements, out) == 2
    assert out.read_bytes() == b"old"
    assert run("update", review, requirements, out, "--force") == 0


def test_update_stops_on_an_invalid_review(review, requirements, tmp_path, capsys):
    set_cells(review, "Status", ["ok"])

    assert run("update", review, requirements, tmp_path / "new.xlsx") == 2
    assert "unknown status 'ok'" in capsys.readouterr().err
    assert not (tmp_path / "new.xlsx").exists()


def test_update_needs_an_existing_review(requirements, tmp_path, capsys):
    assert run("update", tmp_path / "no.xlsx", requirements, tmp_path / "new.xlsx") == 2
    assert "no.xlsx" in capsys.readouterr().err
