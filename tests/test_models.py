import pytest
from pydantic import ValidationError

from tracespec.models import Priority, Requirement, Technique, TestCase


def make_requirement(**changes):
    values = {"id": "BCM-001", "title": "Title", "description": "Description"}
    return Requirement(**(values | changes))


def make_test_case(**changes):
    values = {
        "id": "TC-001",
        "requirement_id": "BCM-001",
        "title": "Lamp switches on",
        "steps": ["Set the light switch to ON"],
        "expected_result": "The low beam is on within 200 ms",
        "technique": "boundary_value_analysis",
        "priority": "high",
    }
    return TestCase(**(values | changes))


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("QM", "QM"),
        ("d", "D"),
        ("asil-b", "B"),
        ("ASIL C", "C"),
        ("ASIL B(D)", "B(D)"),
        ("qm (d)", "QM(D)"),
        ("A(A)", "A(A)"),
        ("", None),
        ("   ", None),
        (None, None),
    ],
)
def test_asil_is_normalised(text, expected):
    assert make_requirement(asil=text).asil == expected


@pytest.mark.parametrize("text", ["E", "D(B)", "B(QM)", "ASIL", "B(D", "high"])
def test_invalid_asil_is_rejected(text):
    with pytest.raises(ValidationError, match="invalid ASIL"):
        make_requirement(asil=text)


@pytest.mark.parametrize("field", ["id", "title", "description"])
@pytest.mark.parametrize("value", ["", "   "])
def test_empty_mandatory_requirement_field_is_rejected(field, value):
    with pytest.raises(ValidationError, match=field):
        make_requirement(**{field: value})


def test_requirement_values_are_trimmed():
    requirement = make_requirement(id="  BCM-001 ", component="  ", type=" functional ")

    assert requirement.id == "BCM-001"
    assert requirement.component is None
    assert requirement.type == "functional"


def test_complete_test_case_without_preconditions_is_accepted():
    test_case = make_test_case()

    assert test_case.preconditions == []
    assert test_case.technique is Technique.BOUNDARY_VALUE_ANALYSIS
    assert test_case.priority is Priority.HIGH


def test_test_case_without_requirement_link_is_rejected():
    values = make_test_case().model_dump()
    del values["requirement_id"]

    with pytest.raises(ValidationError, match="requirement_id"):
        TestCase(**values)


@pytest.mark.parametrize(
    "field", ["id", "requirement_id", "title", "expected_result"]
)
def test_empty_mandatory_test_case_field_is_rejected(field):
    with pytest.raises(ValidationError, match=field):
        make_test_case(**{field: "  "})


@pytest.mark.parametrize("steps", [[], [""]])
def test_test_case_without_steps_is_rejected(steps):
    with pytest.raises(ValidationError, match="steps"):
        make_test_case(steps=steps)


@pytest.mark.parametrize("technique", list(Technique))
def test_every_known_technique_is_accepted(technique):
    assert make_test_case(technique=technique.value).technique is technique


def test_unknown_technique_lists_allowed_values():
    with pytest.raises(ValidationError, match="decision_table"):
        make_test_case(technique="guesswork")


def test_unknown_priority_lists_allowed_values():
    with pytest.raises(ValidationError, match="'high', 'medium' or 'low'"):
        make_test_case(priority="urgent")
