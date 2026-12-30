"""Tests for the number check. Much of the wording comes from a model trial."""

from decimal import Decimal

import pytest

from tracespec.generation.number_check import FindingKind, check_numbers, read_values
from tracespec.models import Requirement, TestCase

NEW = FindingKind.NOT_IN_REQUIREMENT
UNIT = FindingKind.DIFFERENT_UNIT
POINT = FindingKind.TEST_POINT


def check(requirement_text, draft_text, **draft_fields):
    """Return {value: kind} for a draft whose expected result is `draft_text`."""
    requirement = Requirement(id="BCM-001", title="Title", description=requirement_text)
    values = {
        "id": "TC-BCM-001-01",
        "requirement_id": "BCM-001",
        "title": "Title",
        "steps": ["Observe"],
        "expected_result": draft_text,
        "technique": "decision_table",
        "priority": "high",
    }
    findings = check_numbers(requirement, TestCase(**(values | draft_fields)))
    return {finding.value: finding.kind for finding in findings}


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("within 200 ms", [("200", "ms")]),
        ("for 50s", [("50", "s")]),
        ("within 0.5 seconds", [("0.5", "s")]),
        ("a 1-second delay", [("1", "s")]),
        ("from -40 °C to 85 °C", [("-40", "°C"), ("85", "°C")]),
        ("at −40 °C", [("-40", "°C")]),
        ("above 15 km/h", [("15", "km/h")]),
        ("50 % ± 5 %.", [("50", "%"), ("5", "%")]),
        ("2-200 ms", [("2", ""), ("200", "ms")]),
        ("4 – 200 mm", [("4", ""), ("200", "mm")]),
        ("9 V-16 V", [("9", "V"), ("16", "V")]),
        ("at most 3 times", [("3", "")]),
        ("drops below 11.8.", [("11.8", "")]),
        ("5 s, then 5 seconds", [("5", "s")]),
        ("5 minutes", [("5", "min")]),
        ("5 metres", [("5", "")]),  # unknown unit: the number still counts
        ("BCM-019, TC-BCM-001-01 and R1", []),
        ("within TBD s", []),
    ],
)
def test_reading_values(text, expected):
    assert read_values(text) == [(Decimal(number), unit) for number, unit in expected]


def test_a_unit_is_not_taken_from_the_next_line():
    assert read_values("Set the level to 5\nV2 is open") == [(Decimal(5), "")]


@pytest.mark.parametrize(
    ("requirement", "draft", "expected"),
    [
        # Not in the requirement
        ("as fast as possible", "moves within 0.5 seconds", {"0.5 s": NEW}),
        ("for more than 500 ms", "for more than 50s", {"50 s": NEW}),
        ("within 200 ms", "within 2-200 ms", {"2": NEW}),
        ("exceeds 100 N", "a force of 150 N", {"150 N": NEW}),
        ("at most 3 times", "after the 4 attempts", {"4": NEW}),
        # Supported
        ("within 200 ms", "within 200 ms, or TBD s", {}),
        ("stays above 3000 lx for 2 s", "wait 2 seconds", {}),
        ("within 200 ms", "within 200", {}),
        ("within 200 ms", "as BCM-019 requires", {}),
        # Different unit
        ("drops below 11.8.", "drops below 11.8 V", {"11.8 V": UNIT}),
        ("exceeds 100 N", "at 100 mm", {"100 mm": UNIT}),
        # Test points
        (
            "exceeds 8 A for more than 500 ms",
            "7.9 A, 8.1 A, 499 ms, 501 ms",
            {"7.9 A": POINT, "8.1 A": POINT, "499 ms": POINT, "501 ms": POINT},
        ),
        ("between 4 mm and 200 mm", "at 3 mm and 201 mm", {"3 mm": POINT, "201 mm": POINT}),
        ("exceeds 8 A", "at 8.2 A", {"8.2 A": NEW}),
    ],
)
def test_findings(requirement, draft, expected):
    assert check(requirement, draft) == expected


def test_every_text_field_is_checked():
    found = check(
        "no numbers here",
        "expects 4 s",
        title="title 1 s",
        preconditions=["precondition 2 s"],
        steps=["step 3 s"],
    )

    assert list(found) == ["1 s", "2 s", "3 s", "4 s"]


def test_numbers_in_the_requirement_title_are_known():
    requirement = Requirement(id="R1", title="Stop at 5 km/h", description="Stop.")
    test_case = TestCase(
        id="TC-R1-01",
        requirement_id="R1",
        title="Stops",
        steps=["Drive at 5 km/h"],
        expected_result="Stopped",
        technique="decision_table",
        priority="low",
    )

    assert check_numbers(requirement, test_case) == []


def test_finding_explains_itself():
    requirement = Requirement(id="R1", title="T", description="below 11.8, above 100 N")
    test_case = TestCase(
        id="TC-R1-01",
        requirement_id="R1",
        title="T",
        steps=["Set 11.8 V", "Apply 101 N"],
        expected_result="Warning within 7 s",
        technique="decision_table",
        priority="low",
    )
    before = test_case.model_copy(deep=True)

    unit, point, new = check_numbers(requirement, test_case)

    assert unit.test_case_id == "TC-R1-01"
    assert unit.message == "the requirement has 11.8 without a unit"
    assert point.message == "beside 100 N in the requirement"
    assert new.message == "this value is not in the requirement"
    assert (unit.is_warning, point.is_warning, new.is_warning) == (True, False, True)
    assert test_case == before
