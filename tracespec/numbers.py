"""Read numbers and their units from text.

Shared by the number check of drafts and the quality check of requirements.
"""

import re
from dataclasses import dataclass
from decimal import Decimal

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


@dataclass(frozen=True)
class NumberInText:
    """A number, and where it stands in the text that was searched."""

    value: Value
    start: int
    end: int


def simplify(text: str) -> str:
    """Remove what looks like a number but is not, and write ranges with "to"."""
    return _RANGE_DASH.sub(" to ", _IDENTIFIER.sub(" ", text))


def find_numbers(simplified: str) -> list[NumberInText]:
    """Return every number in a text that has been through simplify()."""
    found = []
    for match in _NUMBER.finditer(simplified):
        number, unit = match.group(1), match.group(2) or ""
        # Decimal, because 8.1 - 8 is not exactly 0.1 with float.
        value = (Decimal(number.replace("−", "-")), UNIT_WORDS.get(unit, unit))
        found.append(NumberInText(value, match.start(), match.end()))
    return found


def read_values(text: str) -> list[Value]:
    """Return each different value in the text, in order of appearance."""
    values = [number.value for number in find_numbers(simplify(text))]
    return list(dict.fromkeys(values))  # removes repeats and keeps the order
