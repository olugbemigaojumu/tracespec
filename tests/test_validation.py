"""Tests for the checks shared by every importer."""

import pytest

from tracespec.importers.common import ImportFailed, build_requirements

HEADER = ["id", "title", "description"]


def errors_of(header, rows):
    with pytest.raises(ImportFailed) as failure:
        build_requirements(header, rows)
    return failure.value.errors


def test_headers_are_matched_ignoring_case_order_and_spaces():
    result = build_requirements(
        ["Title", " ID ", "Description", "asil"], [(2, ["Lamp", "R1", "Text", "B"])]
    )

    requirement = result.requirements[0]
    assert (requirement.id, requirement.title, requirement.asil) == ("R1", "Lamp", "B")
    assert result.warnings == []


def test_missing_required_column():
    assert errors_of(["id", "title"], [(2, ["R1", "Lamp"])]) == [
        "required column 'description' is missing"
    ]


def test_repeated_column():
    errors = errors_of(HEADER + ["ID"], [(2, ["R1", "T", "D", "R2"])])

    assert errors == ["column 'id' appears more than once"]


def test_unknown_column_is_ignored_with_a_warning():
    result = build_requirements(HEADER + ["owner"], [(2, ["R1", "T", "D", "Sam"])])

    assert len(result.requirements) == 1
    assert result.warnings == ["column 'owner' was ignored"]


def test_data_in_a_column_without_header_is_warned_about():
    result = build_requirements(HEADER + [""], [(2, ["R1", "T", "D", "note"])])

    assert result.warnings == ["column 4 has no header and was ignored"]


def test_empty_column_without_header_is_silent():
    result = build_requirements(HEADER + [""], [(2, ["R1", "T", "D", ""])])

    assert result.warnings == []


def test_row_with_more_values_than_columns():
    errors = errors_of(HEADER, [(2, ["R1", "T", "Switch off", " then on"])])

    assert len(errors) == 1
    assert errors[0].startswith("row 2: more values than columns")


def test_empty_required_value_names_row_and_field():
    assert errors_of(HEADER, [(5, ["R1", "  ", "D"])]) == ["row 5: 'title' is empty"]


def test_short_row_reports_the_missing_value():
    assert errors_of(HEADER, [(2, ["R1", "T"])]) == ["row 2: 'description' is empty"]


def test_duplicate_id_names_both_rows():
    errors = errors_of(
        HEADER, [(3, ["BCM-001", "T", "D"]), (9, ["BCM-001 ", "T", "D"])]
    )

    assert errors == ["row 9: duplicate id 'BCM-001' (first used in row 3)"]


def test_blank_rows_are_skipped():
    result = build_requirements(
        HEADER, [(2, ["R1", "T", "D"]), (3, ["", " ", ""]), (4, ["R2", "T", "D"])]
    )

    assert [r.id for r in result.requirements] == ["R1", "R2"]


def test_all_invalid_rows_are_reported_together():
    errors = errors_of(
        HEADER + ["asil"],
        [(2, ["R1", "T", "D", "A"]), (4, ["", "T", "D", ""]), (7, ["R3", "T", "D", "E"])],
    )

    assert errors[0] == "row 4: 'id' is empty"
    assert errors[1].startswith("row 7: 'asil': invalid ASIL 'E'")
    assert len(errors) == 2


@pytest.mark.parametrize("rows", [[], [(2, ["", "", ""])]])
def test_header_only_file_is_an_error(rows):
    assert errors_of(HEADER, rows) == ["no requirements found below the header row"]
