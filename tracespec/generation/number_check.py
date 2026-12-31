"""Find numbers in a draft that its requirement does not support.

Language models sometimes invent limits or garble numbers. This check uses only
text rules, so it cannot make the same mistake, and it always gives the same
answer. It warns; it never changes a draft.
"""

from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel

from tracespec.models import Requirement, TestCase
from tracespec.numbers import Value, read_values


class FindingKind(StrEnum):
    NOT_IN_REQUIREMENT = "not_in_requirement"
    DIFFERENT_UNIT = "different_unit"
    TEST_POINT = "test_point"  # beside a limit, so probably intended


class NumberFinding(BaseModel):
    test_case_id: str
    value: str
    kind: FindingKind
    message: str

    @property
    def is_warning(self) -> bool:
        return self.kind is not FindingKind.TEST_POINT


def check_numbers(requirement: Requirement, test_case: TestCase) -> list[NumberFinding]:
    """Compare every number in the draft with those in its requirement."""
    known = read_values(f"{requirement.title}\n{requirement.description}")
    draft_text = "\n".join(
        [
            test_case.title,
            *test_case.preconditions,
            *test_case.steps,
            test_case.expected_result,
        ]
    )

    findings = []
    for value in read_values(draft_text):
        problem = _judge(value, known)
        if problem:
            kind, message = problem
            findings.append(
                NumberFinding(
                    test_case_id=test_case.id,
                    value=_show(value),
                    kind=kind,
                    message=message,
                )
            )
    return findings


def _judge(value: Value, known: list[Value]) -> tuple[FindingKind, str] | None:
    """Return the kind of finding and its explanation, or None if supported."""
    number, unit = value
    same_number = [k for k in known if k[0] == number]
    if value in known or (same_number and not unit):
        return None

    if unit:
        # One step of the last written digit: 1 for "101", 0.1 for "8.1".
        step = Decimal(1).scaleb(number.as_tuple().exponent)
        for limit in known:
            if limit[1] == unit and abs(number - limit[0]) <= step:
                return FindingKind.TEST_POINT, f"beside {_show(limit)} in the requirement"

    if same_number:
        shown = ", ".join(_show(k) if k[1] else f"{k[0]} without a unit" for k in same_number)
        return FindingKind.DIFFERENT_UNIT, f"the requirement has {shown}"
    return FindingKind.NOT_IN_REQUIREMENT, "this value is not in the requirement"


def _show(value: Value) -> str:
    return f"{value[0]} {value[1]}".strip()
