from datetime import datetime

import pytest
from openpyxl import Workbook, load_workbook

from tracespec.excel import ExcelError, save_workbook
from tracespec.generation.results import GenerationResult
from tracespec.models import Requirement, TestCase
from tracespec.review import COLUMNS, ReviewError, ReviewStatus, build_review, read_review

REQUIREMENTS = [
    Requirement(id="R1", title="Stall", description="Off after 500 ms at -40 °C."),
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
    assert (second["Status"], second["Comment"]) == ("draft", None)


def test_status_is_offered_as_a_list(review):
    sheet = load_workbook(review(make_test_case())).active
    lists = {str(v.sqref): v.formula1 for v in sheet.data_validations.dataValidation}

    assert lists["L2:L502"] == '"draft,accepted,rejected"'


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
