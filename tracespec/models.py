"""Data models shared by every part of TraceSpec.

The value rules live here, so imported requirements and (from Milestone 2)
LLM-generated test cases are checked in exactly one place.
"""

import re
from enum import StrEnum
from typing import Annotated, ClassVar

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

# Text that must still contain something after surrounding spaces are removed.
RequiredText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]

# QM, A-D, or a decomposed value such as B(D): "developed to B, part of a D goal".
_ASIL_PATTERN = re.compile(r"(QM|[A-D])(?:\s*\(\s*([A-D])\s*\))?")
_ASIL_ORDER = ["QM", "A", "B", "C", "D"]


class Requirement(BaseModel):
    """One software requirement."""

    id: RequiredText
    title: RequiredText
    description: RequiredText
    type: str | None = None
    asil: str | None = None
    component: str | None = None

    @field_validator("type", "component")
    @classmethod
    def _empty_means_not_specified(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip() or None

    @field_validator("asil")
    @classmethod
    def _normalise_asil(cls, value: str | None) -> str | None:
        """Turn spellings such as 'asil-b' or 'ASIL B(D)' into 'B' or 'B(D)'."""
        if value is None or not value.strip():
            return None

        text = re.sub(r"^ASIL[\s\-_:]*", "", value.strip().upper())
        match = _ASIL_PATTERN.fullmatch(text)
        if match:
            level, parent = match.groups()
            if parent is None:
                return level
            # A decomposed part can never be higher than the goal it came from.
            if _ASIL_ORDER.index(level) <= _ASIL_ORDER.index(parent):
                return f"{level}({parent})"

        raise ValueError(
            f"invalid ASIL '{value}' (use QM, A, B, C, D or a decomposition such as B(D))"
        )


class Technique(StrEnum):
    """Test design technique used to derive a test case."""

    EQUIVALENCE_PARTITIONING = "equivalence_partitioning"
    BOUNDARY_VALUE_ANALYSIS = "boundary_value_analysis"
    STATE_TRANSITION = "state_transition"
    DECISION_TABLE = "decision_table"


class Priority(StrEnum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class TestCase(BaseModel):
    """One test case, linked to the requirement it verifies."""

    # The class name starts with "Test", so tell pytest not to collect it.
    __test__: ClassVar[bool] = False

    model_config = ConfigDict(str_strip_whitespace=True)

    id: RequiredText
    requirement_id: RequiredText
    title: RequiredText
    preconditions: list[RequiredText] = Field(default_factory=list)
    steps: list[RequiredText] = Field(min_length=1)
    expected_result: RequiredText
    technique: Technique
    priority: Priority
