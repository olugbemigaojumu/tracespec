"""Find numbers in a draft that its requirement does not support.

Language models sometimes invent limits or garble numbers. This check uses only
text rules, so it cannot make the same mistake, and it always gives the same
answer. It warns; it never changes a draft.
"""

import re
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel

from tracespec.models import Requirement, TestCase

UNITS = (
    "µs", "ms", "s", "min", "h", "Hz", "kHz",
    "mm", "cm", "m", "km", "km/h", "rpm",
    "mA", "A", "mV", "V", "W", "N", "Nm", "bar", "kg", "lx", "°C", "%",
)  # fmt: skip

UNIT_WORDS = {
    "millisecond": "ms",
    "milliseconds": "ms",
    "sec": "s",
    "second": "s",
    "seconds": "s",
    "minute": "min",
    "minutes": "min",
    "hour": "h",
    "hours": "h",
    "volt": "V",
    "volts": "V",
    "amp": "A",
    "amps": "A",
    "ampere": "A",
    "amperes": "A",
    "newton": "N",
    "newtons": "N",
    "percent": "%",
}

# Names such as BCM-019 or TC-BCM-001-01. The first part leaves "9 V-16 V"
# alone, where the letter is the unit of the number before it.
_IDENTIFIER = re.compile(r"(?<!\d)(?<!\d )\b[A-Za-z]+[-_]?\d[\w-]*")

# "2-200 ms" is a range, not "2" and "minus 200".
_RANGE_DASH = re.compile(r"(?<=\d)\s*[-–]\s*(?=\d)")

# Longest first, so that "ms" is not read as "m".
_UNIT = "|".join(
    re.escape(unit) for unit in sorted((*UNITS, *UNIT_WORDS), key=len, reverse=True)
)
_NUMBER = re.compile(
    r"((?:(?<![\w%])[-−])?(?<![\w.])\d+(?:\.\d+)?)"  # -40 or 0.5
    rf"(?:(?:[^\S\n]*|-)({_UNIT})(?![\w/]))?"  # an optional unit: "5 s", "5s", "5-second"
)

# A number and its unit; the unit is "" if there is none.
Value = tuple[Decimal, str]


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


def read_values(text: str) -> list[Value]:
    """Return each different value in the text, in order of appearance."""
    text = _IDENTIFIER.sub(" ", text)
    text = _RANGE_DASH.sub(" to ", text)
    values = [
        # Decimal, because 8.1 - 8 is not exactly 0.1 with float.
        (Decimal(number.replace("−", "-")), UNIT_WORDS.get(unit, unit))
        for number, unit in _NUMBER.findall(text)
    ]
    return list(dict.fromkeys(values))  # removes repeats and keeps the order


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
