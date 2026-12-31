"""The coverage rules. Nothing here depends on Excel."""

import re
from dataclasses import dataclass, field
from enum import StrEnum

from tracespec.models import Requirement, TestCase
from tracespec.review import ReviewedTestCase, ReviewStatus, find_changes


class Coverage(StrEnum):
    COVERED = "covered"
    OUTDATED = "outdated"
    AWAITING_REVIEW = "awaiting review"
    ONLY_REJECTED = "only rejected"
    NOT_COVERED = "not covered"


@dataclass
class MatrixRow:
    """One requirement with its test cases, sorted by review status."""

    requirement: Requirement
    accepted: list[TestCase] = field(default_factory=list)
    # Accepted, but for an earlier version of the requirement.
    outdated: list[TestCase] = field(default_factory=list)
    undecided: list[TestCase] = field(default_factory=list)
    rejected: list[TestCase] = field(default_factory=list)

    @property
    def coverage(self) -> Coverage:
        if self.accepted:
            return Coverage.COVERED
        if self.outdated:
            return Coverage.OUTDATED
        if self.undecided:
            return Coverage.AWAITING_REVIEW
        if self.rejected:
            return Coverage.ONLY_REJECTED
        return Coverage.NOT_COVERED

    @property
    def unfinished(self) -> list[TestCase]:
        """Accepted test cases that cannot be run yet, because a value is TBD."""
        return [test_case for test_case in self.accepted if _contains_tbd(test_case)]


@dataclass
class Matrix:
    rows: list[MatrixRow]
    # Test cases linked to a requirement that is not in the requirements file.
    unknown: list[ReviewedTestCase]
    # Accepted test cases for which the reviewed requirement text is not recorded.
    unchecked: list[TestCase]

    def with_coverage(self, coverage: Coverage) -> list[MatrixRow]:
        return [row for row in self.rows if row.coverage is coverage]

    @property
    def percent_covered(self) -> int:
        """Rounded down, so that 100 % always means there is no gap."""
        covered = len(self.with_coverage(Coverage.COVERED))
        return 100 * covered // len(self.rows) if self.rows else 0

    @property
    def unfinished(self) -> list[TestCase]:
        return [test_case for row in self.rows for test_case in row.unfinished]

    @property
    def outdated(self) -> list[TestCase]:
        return [test_case for row in self.rows for test_case in row.outdated]


def build_matrix(
    requirements: list[Requirement], reviewed: list[ReviewedTestCase]
) -> Matrix:
    """Start from the requirements, so that one without test cases is not missed."""
    row_by_id = {r.id: MatrixRow(r) for r in requirements}
    changes = find_changes(requirements, reviewed)
    unknown = []
    unchecked = []
    for item in reviewed:
        row = row_by_id.get(item.test_case.requirement_id)
        if row is None:
            unknown.append(item)
        elif item.status is ReviewStatus.ACCEPTED:
            if item.test_case.id in changes.changed:
                row.outdated.append(item.test_case)
            else:
                row.accepted.append(item.test_case)
                if item.test_case.id in changes.unchecked:
                    unchecked.append(item.test_case)
        elif item.status is ReviewStatus.REJECTED:
            row.rejected.append(item.test_case)
        else:
            row.undecided.append(item.test_case)
    return Matrix(list(row_by_id.values()), unknown, unchecked)


def _contains_tbd(test_case: TestCase) -> bool:
    texts = [
        test_case.title,
        *test_case.preconditions,
        *test_case.steps,
        test_case.expected_result,
    ]
    return any(re.search(r"\bTBD", text, re.IGNORECASE) for text in texts)
