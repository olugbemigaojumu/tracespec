"""The rules that find weak requirements.

Each rule is a function that takes a description and returns its findings. To
add a rule, write the function and add it to RULES at the end.

The rules only look at words and numbers. They do not understand the meaning, so
no finding does not prove that a requirement is good.
"""

import re
from dataclasses import dataclass
from enum import StrEnum

from tracespec.models import Requirement
from tracespec.numbers import find_numbers, simplify


class Level(StrEnum):
    PROBLEM = "problem"
    HINT = "hint"  # often acceptable, for example if general tolerances apply


@dataclass(frozen=True)
class QualityFinding:
    level: Level
    text: str  # the words concerned; empty if something is missing altogether
    message: str


def _any_of(*patterns: str) -> str:
    return "(?:" + "|".join(patterns) + ")"


_VAGUE_WORDS = _any_of(
    r"as \w+ as possible",
    r"if (?:possible|necessary)",
    r"(?:in)?appropriate(?:ly)?",
    r"sufficient(?:ly)?",
    r"adequate(?:ly)?",
    r"quick(?:ly)?",
    r"rapid(?:ly)?",
    r"slowly",
    r"soon",
    r"immediate(?:ly)?",
    r"smooth(?:ly)?",
    r"normally",
    r"approximately",
    r"optimal(?:ly)?",
    r"minimal",
    r"user[- ]friendly",
    r"several",
    r"some",
    r"many",
    r"few",
    r"etc",
    r"and/or",
)

# These are vague only before a quantity: "low vehicle speed", but not "low beam"
# or "low beam current", and not "goes low after some time".
_VAGUE_QUANTITY = (
    _any_of("low", "high", "slow", "fast", "small", "large", "long", "short")
    + r"\s+(?!(?:beam|side|pass|circuit|for|after|at|in|and|or|the|when|within)\b)"
    + r"(?:\w+\s+)?"
    + _any_of(
        "speed", "voltage", "temperature", "current", "pressure", "brightness",
        "load", "force", "torque", "time", "delay",
    )
    + "s?"
)  # fmt: skip
_VAGUE = re.compile(rf"\b(?:{_VAGUE_QUANTITY}|{_VAGUE_WORDS})\b", re.IGNORECASE)

_OPEN_VALUE = re.compile(r"\bTB[CD]\b|\?{2,}", re.IGNORECASE)

# After a number, these words do not name a thing that is being counted.
_NOT_COUNTED = _any_of(
    "for", "and", "or", "the", "when", "while", "if", "to", "at", "in", "with",
    "within", "until", "after", "before", "then", "on", "by", "is", "shall", "of",
    "from", "as",
)  # fmt: skip
_COUNTED_THING = re.compile(rf"\s*-?(?!{_NOT_COUNTED}\b)[^\W\d]", re.IGNORECASE)
_ANOTHER_NUMBER = re.compile(r"\s*(?:to|and|or|,|±|/)\s*[-−]?\d")

# What stands before or after a value that is a limit, a range or a duration, or
# that has a tolerance.
_LIMIT_BEFORE = re.compile(
    _any_of(
        r"\bwithin",
        r"\bbelow",
        r"\babove",
        r"\bunder",
        r"\bover",
        r"\bexceed(?:s|ing)?",
        r"\bthan(?: or equal to)?",
        r"\bat (?:least|most)",
        r"\bup to",
        r"\b(?:maximum|minimum)(?: of)?",
        r"\b(?:max|min)\.?",
        r"\b(?:between|from)",
        r"\bbetween\b[^.;]*\d[^.;]*\band",
        r"\d\s*[^\s\d]*\s+to",
        r"\bfor",
        r"[<>≤≥]=?",
        r"±",
        r"\+/-",
    )
    + r"\s*$",
    re.IGNORECASE,
)
_LIMIT_AFTER = re.compile(
    r"[^\d;]{0,20}(?:±|\+/-)"  # also "100 Hz (±2 Hz)" and "12 V, tolerance ± 5 %"
    r"|\s*(?:to\s+[-−]?\d|or (?:longer|shorter|more|less|higher|lower|above|below)\b)",
    re.IGNORECASE,
)


def _vague_words(description: str) -> list[QualityFinding]:
    return [
        QualityFinding(Level.PROBLEM, match.group(), "vague; say how this can be measured")
        for match in _VAGUE.finditer(description)
        # A word in capitals is the name of a state, such as SLOW.
        if not match.group().split()[0].isupper()
    ]


def _open_values(description: str) -> list[QualityFinding]:
    return [
        QualityFinding(Level.PROBLEM, match.group(), "this value is still open")
        for match in _OPEN_VALUE.finditer(description)
    ]


def _missing_units(description: str) -> list[QualityFinding]:
    text = simplify(description)
    findings = []
    for number in find_numbers(text):
        after = text[number.end :]
        has_unit = number.value[1] != ""
        if has_unit or _ANOTHER_NUMBER.match(after) or _COUNTED_THING.match(after):
            continue
        shown = text[number.start : number.end]
        findings.append(QualityFinding(Level.PROBLEM, shown, "this number has no unit"))
    return findings


def _missing_tolerances(description: str) -> list[QualityFinding]:
    text = simplify(description)
    findings = []
    for number in find_numbers(text):
        has_unit = number.value[1] != ""
        is_limit = _LIMIT_BEFORE.search(text[: number.start]) or _LIMIT_AFTER.match(
            text[number.end :]
        )
        if has_unit and not is_limit:
            shown = text[number.start : number.end]
            message = "exact value without a tolerance"
            findings.append(QualityFinding(Level.HINT, shown, message))
    return findings


def _no_value(description: str) -> list[QualityFinding]:
    if find_numbers(simplify(description)) or _OPEN_VALUE.search(description):
        return []
    message = "no value to test against, such as a reaction time"
    return [QualityFinding(Level.HINT, "", message)]


# Problems first, then hints.
RULES = (_vague_words, _missing_units, _open_values, _missing_tolerances, _no_value)


def check_requirement(requirement: Requirement) -> list[QualityFinding]:
    """Return what makes the requirement hard to test, problems first."""
    findings = [finding for rule in RULES for finding in rule(requirement.description)]
    return list(dict.fromkeys(findings))  # a repeated word is reported once
