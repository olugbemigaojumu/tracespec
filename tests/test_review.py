from datetime import datetime

import pytest
from openpyxl import Workbook, load_workbook

from tracespec.excel import ExcelError, save_workbook
from tracespec.generation.results import GenerationResult
from tracespec.models import Requirement, TestCase
from tracespec.review import (
    COLUMNS,
    RequirementText,
    ReviewError,
    ReviewStatus,
    build_review,
    find_changes,
    read_review,
    update_review,
)

REQUIREMENTS = [
    Requirement(id="R1", title="Stall", description="Off after 500 ms at -40 °C.", asil="B"),
    Requirement(id="R2", title="Lamp", description="On."),
]


def make_test_case(id="TC-R1-01", **changes):
    values = {
        "id": id,
        "requirement_id": "R1",
        "title": "Motor stops",
        "preconditions": ["10 V are applied", "Motor runs"],
        "steps": ["Block the motor", "2. Measure the time"],
        "expected_result": "Off after 500 ms",
        "technique": "boundary_value_analysis",
        "priority": "high",
    }
    return TestCase(**(values | changes))


def make_result(*test_cases, findings=()):
    return GenerationResult(
        source_file="r.csv",
        provider="mock",
        model="mock",
        created_at=datetime(2026, 1, 1),
        test_cases=list(test_cases),
        number_findings=list(findings),
    )


@pytest.fixture
def review(tmp_path):
    """Export test cases, change cells as {(row, column title): value}, save."""

    def make(*test_cases, changes=None):
        workbook = build_review(make_result(*test_cases), REQUIREMENTS)
        for (row, title), value in (changes or {}).items():
            workbook.active.cell(row, list(COLUMNS).index(title) + 1).value = value
        path = tmp_path / "review.xlsx"
        save_workbook(workbook, path)
        return path

    return make


def new_row(row, **changes):
    texts = {
        "Test case ID": "MY-1",
        "Requirement ID": "R2",
        "Title": "Own test",
        "Steps": "Switch on",
        "Expected result": "Lamp is on",
        "Technique": "decision_table",
        "Priority": "low",
    }
    return {(row, title): text for title, text in (texts | changes).items()}


# Writing


def test_one_row_per_draft_with_requirement_and_findings():
    finding = {
        "test_case_id": "TC-R2-01",
        "value": "50 s",
        "kind": "not_in_requirement",
        "message": "this value is not in the requirement",
    }
    result = GenerationResult.model_validate(
        make_result(
            make_test_case("TC-R2-01", requirement_id="R2"), make_test_case()
        ).model_dump()
        | {"number_findings": [finding]}
    )

    rows = list(build_review(result, REQUIREMENTS).active.iter_rows(values_only=True))

    assert rows[0] == tuple(COLUMNS)
    first, second = (dict(zip(COLUMNS, row)) for row in rows[1:])
    assert (first["Test case ID"], second["Test case ID"]) == ("TC-R2-01", "TC-R1-01")
    assert first["Number findings"] == "50 s: this value is not in the requirement"
    assert second["Number findings"] is None
    assert second["Requirement title"] == "Stall"
    assert second["Requirement description"] == "Off after 500 ms at -40 °C."
    assert second["Steps"] == "1. Block the motor\n2. 2. Measure the time"
    assert (first["Requirement ASIL"], second["Requirement ASIL"]) == (None, "B")
    assert (second["Status"], second["Comment"]) == ("draft", None)


def test_status_is_offered_as_a_list(review):
    sheet = load_workbook(review(make_test_case())).active
    lists = {str(v.sqref): v.formula1 for v in sheet.data_validations.dataValidation}

    assert lists["M2:M502"] == '"draft,accepted,rejected"'


def test_unknown_requirement_is_named():
    with pytest.raises(ReviewError, match="'R9' is not in the requirements file"):
        build_review(make_result(make_test_case(requirement_id="R9")), REQUIREMENTS)


# Reading


def test_unedited_workbook_gives_back_the_same_test_cases(review):
    test_cases = [
        make_test_case(),
        make_test_case("TC-R1-02", preconditions=[], steps=["=1+1", "At −40 °C"]),
        make_test_case("007", title="=A1", expected_result="Line 1\nLine 2"),
    ]

    reviewed = read_review(review(*test_cases))

    assert [r.test_case for r in reviewed] == test_cases
    assert {r.status for r in reviewed} == {ReviewStatus.DRAFT}


def test_line_break_in_a_step_becomes_a_space(review):
    path = review(make_test_case(steps=["Press\nand hold"]))

    assert read_review(path)[0].test_case.steps == ["Press and hold"]


@pytest.mark.parametrize(
    ("text", "status"),
    [("Accepted ", "accepted"), ("REJECTED", "rejected"), (None, "draft"), (" ", "draft")],
)
def test_status_spellings(review, text, status):
    path = review(make_test_case(), changes={(2, "Status"): text})

    assert read_review(path)[0].status == status


def test_reviewer_edits_are_used(review):
    path = review(
        make_test_case(),
        changes={
            (2, "Expected result"): "Off after more than 500 ms",
            (2, "Steps"): "1. Block the motor\n2) Wait\nMeasure 5.5 V\n",
            (2, "Status"): "accepted",
            (2, "Comment"): "Limit corrected",
        },
    )

    reviewed = read_review(path)[0]

    assert reviewed.test_case.expected_result == "Off after more than 500 ms"
    assert reviewed.test_case.steps == ["Block the motor", "Wait", "Measure 5.5 V"]
    assert (reviewed.status, reviewed.comment) == ("accepted", "Limit corrected")


def test_formula_typed_by_the_reviewer_is_not_lost(review):
    path = review(make_test_case(), changes={(2, "Preconditions"): "=U > 9 V"})

    assert read_review(path)[0].test_case.preconditions == ["=U > 9 V"]


def test_added_row_after_a_blank_one(review):
    path = review(make_test_case(), changes=new_row(4, Status="accepted"))

    added = read_review(path)[1]

    assert (added.test_case.id, added.test_case.requirement_id) == ("MY-1", "R2")
    assert added.status == "accepted"


def test_all_problems_are_reported_by_row(review):
    path = review(
        make_test_case(),
        make_test_case("TC-R1-02"),
        changes={
            (3, "Expected result"): None,
            (3, "Steps"): None,
            **new_row(5, Status="ok", Technique="guesswork"),
            **new_row(8, **{"Test case ID": "TC-R1-01"}),
        },
    )

    with pytest.raises(ReviewError) as failure:
        read_review(path)

    errors = failure.value.errors
    assert "row 3: 'Expected result' is empty" in errors
    assert "row 3: 'Steps' is empty" in errors
    assert "row 5: unknown status 'ok' (use draft, accepted, rejected)" in errors
    assert any(e.startswith("row 5: 'Technique'") and "decision_table" in e for e in errors)
    assert "row 8: duplicate test case id 'TC-R1-01' (first used in row 2)" in errors
    assert len(errors) == 5


def test_other_files_are_not_accepted(tmp_path):
    path = tmp_path / "other.xlsx"
    workbook = Workbook()
    save_workbook(workbook, path)
    with pytest.raises(ReviewError, match="no sheet 'Review'"):
        read_review(path)

    workbook.active.title = "Review"
    workbook.active.append(["Test case ID"])
    save_workbook(workbook, path)
    with pytest.raises(ReviewError, match="column 'Status' is missing"):
        read_review(path)

    path.write_bytes(b"not a workbook")
    with pytest.raises(ExcelError, match="not a valid Excel workbook"):
        read_review(path)


# Changed requirements


def changes_after(path, **new_values):
    """Compare a review with requirements in which R1 has new values."""
    r1, r2 = REQUIREMENTS
    return find_changes([r1.model_copy(update=new_values), r2], read_review(path))


def test_requirement_text_is_read_back(review):
    path = review(make_test_case(), make_test_case("TC-R2-01", requirement_id="R2"))

    first, second = read_review(path)

    assert first.requirement_text == RequirementText(
        "Stall", "Off after 500 ms at -40 °C.", "B"
    )
    assert second.requirement_text.asil == ""
    assert (first.row, second.row) == (2, 3)


@pytest.mark.parametrize(
    ("new_values", "changed"),
    [
        ({}, False),
        ({"title": "Stall protection"}, True),
        ({"description": "Off after 400 ms at -40 °C."}, True),
        ({"asil": "C"}, True),
        ({"asil": None}, True),
        ({"description": "Off  after\r\n500 ms\tat -40 °C.\x07 "}, False),
    ],
)
def test_changed_requirement_is_found(review, new_values, changed):
    path = review(make_test_case(), make_test_case("TC-R2-01", requirement_id="R2"))

    check = changes_after(path, **new_values)

    assert check.changed == ({"TC-R1-01"} if changed else set())
    assert check.unchecked == set()


def test_workbook_without_asil_column(review):
    path = review(make_test_case(), changes={(1, "Requirement ASIL"): None})

    assert read_review(path)[0].requirement_text.asil is None
    assert changes_after(path, asil="D").changed == set()
    assert changes_after(path, title="New").changed == {"TC-R1-01"}


def test_added_row_follows_the_other_rows_of_its_requirement(review):
    path = review(
        make_test_case(), changes=new_row(3, **{"Requirement ID": "R1", "Status": "accepted"})
    )

    assert changes_after(path).changed == set()
    assert changes_after(path).unchecked == set()
    assert changes_after(path, title="New").changed == {"TC-R1-01", "MY-1"}


def test_added_row_alone_cannot_be_checked(review):
    path = review(make_test_case(), changes=new_row(3))

    assert changes_after(path).unchecked == {"MY-1"}


# Updating


def update(path, **new_values):
    """Update a review to requirements in which R1 has new values."""
    r1, r2 = REQUIREMENTS
    return update_review(path, [r1.model_copy(update=new_values), r2])


def update_and_save(path, **new_values):
    new_path = path.with_name("updated.xlsx")
    save_workbook(update(path, **new_values).workbook, new_path)
    return new_path


def rows_of(path):
    header, *rows = load_workbook(path).active.iter_rows(values_only=True)
    return [dict(zip(header, row)) for row in rows]


NEW_TEXT = "Off after 400 ms at -40 °C."


def test_update_resets_only_changed_requirements(review):
    path = review(
        make_test_case(),
        make_test_case("TC-R1-02"),
        make_test_case("TC-R2-01", requirement_id="R2"),
        changes={
            (2, "Status"): "accepted",
            (2, "Comment"): "Good",
            (3, "Status"): "rejected",
            (4, "Status"): "accepted",
        },
    )
    before = path.read_bytes()
    old_rows = rows_of(path)

    result = update(path, description=NEW_TEXT)
    first, second, third = rows_of(update_and_save(path, description=NEW_TEXT))

    assert path.read_bytes() == before
    assert [r.test_case.id for r in result.changed] == ["TC-R1-01", "TC-R1-02"]
    assert (first["Status"], first["Previous status"]) == ("draft", "accepted")
    assert (second["Status"], second["Previous status"]) == ("draft", "rejected")
    assert first["Requirement description"] == NEW_TEXT
    assert first["Previous requirement"] == "Stall\nOff after 500 ms at -40 °C.\nASIL: B"
    # Everything else is as before, and the unchanged requirement completely so.
    kept = ("Title", "Preconditions", "Steps", "Expected result", "Comment")
    assert [first[c] for c in kept] == [old_rows[0][c] for c in kept]
    assert third == old_rows[2] | {"Previous status": None, "Previous requirement": None}


def test_update_replaces_number_findings(review):
    path = review(make_test_case(), changes={(2, "Number findings"): "old finding"})

    assert rows_of(update_and_save(path))[0]["Number findings"] == "old finding"
    findings = rows_of(update_and_save(path, description=NEW_TEXT))[0]["Number findings"]
    assert "500 ms" in findings and "old finding" not in findings


def test_unit_added_to_the_requirement_clears_the_finding(review):
    path = review(
        make_test_case(steps=["Go"], preconditions=[], expected_result="Warns below 11.8 V"),
        changes={(2, "Number findings"): "11.8 V: different unit"},
    )

    row = rows_of(update_and_save(path, description="Warn below 11.8 V"))[0]

    assert row["Number findings"] is None


def test_second_update_keeps_the_last_decided_version(review):
    path = review(
        make_test_case(), make_test_case("TC-R1-02"), changes={(2, "Status"): "accepted"}
    )
    second_path = update_and_save(path, description=NEW_TEXT)
    workbook = load_workbook(second_path)
    status_column = list(COLUMNS).index("Status") + 1
    workbook.active.cell(3, status_column).value = "rejected"
    workbook.save(second_path)

    undecided, decided = rows_of(update_and_save(second_path, description="Off."))

    assert undecided["Previous status"] == "accepted"
    assert "500 ms" in undecided["Previous requirement"]
    assert decided["Previous status"] == "rejected"
    assert "400 ms" in decided["Previous requirement"]
    assert undecided["Requirement description"] == "Off."


def test_update_keeps_own_columns_and_shows_filtered_rows(review):
    path = review(make_test_case())
    workbook = load_workbook(path)
    sheet = workbook.active
    own = sheet.cell(1, sheet.max_column + 1, "Reviewer")
    sheet.cell(2, own.column, "AB")
    sheet.auto_filter.add_filter_column(12, ["accepted"])
    sheet.row_dimensions[2].hidden = True
    workbook.save(path)

    updated = update_and_save(path, title="New")

    assert rows_of(updated)[0]["Reviewer"] == "AB"
    sheet = load_workbook(updated).active
    assert not sheet.row_dimensions[2].hidden
    assert not sheet.auto_filter.filterColumn
    assert sheet.auto_filter.ref == sheet.dimensions
    assert len(sheet.data_validations.dataValidation) == 3


def test_update_fills_in_missing_requirement_text(review):
    path = review(
        make_test_case(),
        changes=new_row(3, Status="accepted") | {(1, "Requirement ASIL"): None},
    )

    result = update(path)
    updated = update_and_save(path)

    assert [r.test_case.id for r in result.unchecked] == ["MY-1"]
    assert result.changed == []
    first, added = rows_of(updated)
    assert first["Requirement ASIL"] == "B"
    assert (added["Requirement title"], added["Requirement description"]) == ("Lamp", "On.")
    assert added["Status"] == "accepted"
    # The next comparison is complete and finds nothing by mistake.
    assert changes_after(updated).changed == changes_after(updated).unchecked == set()
    assert changes_after(updated, asil="D").changed == {"TC-R1-01"}


def test_update_names_new_and_removed_requirements(review):
    path = review(make_test_case(), changes={(2, "Status"): "accepted"})

    result = update_review(path, [REQUIREMENTS[1]])

    assert [r.test_case.id for r in result.unknown] == ["TC-R1-01"]
    assert [r.id for r in result.without_tests] == ["R2"]
    save_workbook(result.workbook, path.with_name("updated.xlsx"))
    row = rows_of(path.with_name("updated.xlsx"))[0]
    assert (row["Status"], row["Requirement title"]) == ("accepted", "Stall")
