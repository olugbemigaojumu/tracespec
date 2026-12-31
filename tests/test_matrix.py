from datetime import datetime, timezone

import pytest

from tracespec.models import Requirement, TestCase
from tracespec.review import RequirementText, ReviewedTestCase, ReviewStatus
from tracespec.trace import Coverage, build_matrix
from tracespec.trace.matrix_workbook import build_matrix_workbook

A, D, R = ReviewStatus.ACCEPTED, ReviewStatus.DRAFT, ReviewStatus.REJECTED
OLD = "accepted for the old text"


def reviewed(requirement_id, status, number=1, **changes):
    values = {
        "id": f"TC-{requirement_id}-{number:02d}",
        "requirement_id": requirement_id,
        "title": "Title",
        "steps": ["Step"],
        "expected_result": "Off within 200 ms",
        "technique": "decision_table",
        "priority": "high",
    }
    return ReviewedTestCase(TestCase(**(values | changes)), status)


def requirements(count):
    return [
        Requirement(id=f"R{n}", title=f"Title {n}", description="Text", asil="B")
        for n in range(1, count + 1)
    ]


def rows_of(sheet):
    header, *rows = sheet.iter_rows(values_only=True)
    return [dict(zip(header, row)) for row in rows]


def workbook_of(matrix):
    return build_matrix_workbook(
        matrix, "reqs.csv", "review.xlsx", datetime(2026, 1, 2, 3, 4, tzinfo=timezone.utc)
    )


@pytest.mark.parametrize(
    ("statuses", "coverage"),
    [
        ([A], Coverage.COVERED),
        ([R, A, R], Coverage.COVERED),
        ([D, A], Coverage.COVERED),
        ([D], Coverage.AWAITING_REVIEW),
        ([R, D], Coverage.AWAITING_REVIEW),
        ([R, R], Coverage.ONLY_REJECTED),
        ([], Coverage.NOT_COVERED),
    ],
)
def test_coverage_status(statuses, coverage):
    test_cases = [reviewed("R1", s, n) for n, s in enumerate(statuses, start=1)]

    assert build_matrix(requirements(1), test_cases).rows[0].coverage is coverage


def test_tbd_is_pointed_out_but_counts_as_covered():
    matrix = build_matrix(
        requirements(2),
        [
            reviewed("R1", A, expected_result="Moves within TBD ms"),
            reviewed("R1", D, 2, expected_result="TBD"),
            reviewed("R2", A),
        ],
    )

    assert matrix.rows[0].coverage is Coverage.COVERED
    assert [t.id for t in matrix.unfinished] == ["TC-R1-01"]
    sheet = workbook_of(matrix)["Traceability"]
    assert [row["Contains TBD"] for row in rows_of(sheet)] == ["TC-R1-01", None]


def test_unknown_requirement_is_listed_and_not_counted():
    matrix = build_matrix(requirements(1), [reviewed("R99", A)])

    assert matrix.rows[0].coverage is Coverage.NOT_COVERED
    assert matrix.percent_covered == 0
    summary = dict(workbook_of(matrix)["Summary"].iter_rows(values_only=True))
    unknown = summary["Test cases for unknown requirements (not counted or included)"]
    assert unknown == "TC-R99-01 (accepted) for R99"


def test_percentage_is_rounded_down():
    accepted = [reviewed(f"R{n}", A) for n in range(1, 200)]

    assert build_matrix(requirements(200), accepted).percent_covered == 99
    assert build_matrix(requirements(199), accepted).percent_covered == 100


def test_summary_sheet():
    accepted = [reviewed(f"R{n}", A) for n in range(1, 21)]
    others = [reviewed("R21", D), reviewed("R22", R)]

    matrix = build_matrix(requirements(27), accepted + others)

    summary = dict(workbook_of(matrix)["Summary"].iter_rows(values_only=True))
    assert summary["Requirements"] == 27
    assert summary["Covered"] == 20
    assert summary["Awaiting review"] == 1
    assert summary["Only rejected"] == 1
    assert summary["Not covered"] == 5
    assert summary["Coverage"] == "74 %"
    assert summary["Requirements file"] == "reqs.csv"
    assert summary["Review workbook"] == "review.xlsx"
    assert summary["Created"] == "2026-01-02 03:04 UTC"


def test_matrix_sheet_lists_every_requirement_in_order():
    matrix = build_matrix(
        requirements(3),
        [reviewed("R2", A, 1), reviewed("R2", A, 2), reviewed("R2", D, 3), reviewed("R3", R)],
    )

    rows = rows_of(workbook_of(matrix)["Traceability"])

    assert [row["Requirement ID"] for row in rows] == ["R1", "R2", "R3"]
    assert rows[1] == {
        "Requirement ID": "R2",
        "Title": "Title 2",
        "ASIL": "B",
        "Component": None,
        "Coverage": "covered",
        "Accepted test cases": "TC-R2-01\nTC-R2-02",
        "Outdated test cases": None,
        "Accepted": 2,
        "Outdated": 0,
        "Undecided": 1,
        "Rejected": 0,
        "Contains TBD": None,
    }


def test_only_accepted_test_cases_are_delivered():
    matrix = build_matrix(
        requirements(1), [reviewed("R1", D, 1), reviewed("R1", A, 2), reviewed("R1", R, 3)]
    )

    rows = rows_of(workbook_of(matrix)["Test cases"])

    assert [(r["Test case ID"], r["Requirement ID"]) for r in rows] == [("TC-R1-02", "R1")]
    assert rows[0]["Steps"] == "1. Step"


# Changed requirements


def reviewed_text(requirement_id, status, number, text="Text"):
    """Like reviewed(), with the requirement text that the reviewer saw."""
    item = reviewed(requirement_id, status, number)
    item.requirement_text = RequirementText(f"Title {requirement_id[1:]}", text, "B")
    return item


@pytest.mark.parametrize(
    ("statuses", "coverage"),
    [
        ([OLD], Coverage.OUTDATED),
        ([OLD, D, R], Coverage.OUTDATED),
        ([OLD, A], Coverage.COVERED),
        ([D, R], Coverage.AWAITING_REVIEW),
    ],
)
def test_rank_of_outdated(statuses, coverage):
    test_cases = [
        reviewed_text("R1", A, n, "Old text") if s == OLD else reviewed_text("R1", s, n)
        for n, s in enumerate(statuses, start=1)
    ]

    assert build_matrix(requirements(1), test_cases).rows[0].coverage is coverage


def test_outdated_test_cases_are_shown_but_not_counted_or_delivered():
    matrix = build_matrix(
        requirements(2),
        [
            reviewed_text("R1", A, 1, "Old text"),
            reviewed_text("R2", A, 1),
            reviewed_text("R2", A, 2, "Old text"),
        ],
    )

    assert matrix.percent_covered == 50
    workbook = workbook_of(matrix)
    first, second = rows_of(workbook["Traceability"])
    assert (first["Coverage"], first["Accepted"], first["Outdated"]) == ("outdated", 0, 1)
    assert first["Outdated test cases"] == "TC-R1-01"
    assert (second["Coverage"], second["Accepted"], second["Outdated"]) == ("covered", 1, 1)
    assert [r["Test case ID"] for r in rows_of(workbook["Test cases"])] == ["TC-R2-01"]
    summary = dict(workbook["Summary"].iter_rows(values_only=True))
    assert summary["Outdated"] == 1
    assert "TC-R1-01\nTC-R2-02" in summary.values()


def test_unchecked_test_case_counts_and_is_named():
    matrix = build_matrix(requirements(1), [reviewed("R1", A)])

    assert matrix.rows[0].coverage is Coverage.COVERED
    summary = dict(workbook_of(matrix)["Summary"].iter_rows(values_only=True))
    assert (
        summary["Accepted test cases not checked for changed requirements"] == "TC-R1-01"
    )
