"""Checks and exit codes shared by all commands."""

import sys
from pathlib import Path

from tracespec.importers import load_requirements
from tracespec.models import Requirement
from tracespec.review import ReviewedTestCase, read_review

ALL_SUCCEEDED = 0
SOME_FAILED = 1
CANNOT_START = 2


class CannotStart(Exception):
    """The command cannot do its work; nothing has been sent or written."""


def check_output(out: Path, force: bool, inputs: list[Path], warning: str = "") -> None:
    """Refuse to overwrite a file by accident, or an input file at all."""
    if not out.exists():
        return
    if not force:
        raise CannotStart(f"{out} already exists; use --force to overwrite it{warning}")
    # Even --force must never destroy the files the command reads.
    for path in inputs:
        if path.exists() and out.samefile(path):
            raise CannotStart(f"--out must not be the input file {path}")


def read_requirements(path: Path) -> list[Requirement]:
    """Import the requirements and show any warnings."""
    imported = load_requirements(path)
    for warning in imported.warnings:
        print(f"Warning: {warning}", file=sys.stderr)
    return imported.requirements


def read_review_file(path: Path) -> list[ReviewedTestCase]:
    """Read a review workbook and say if its ASIL cannot be compared."""
    try:
        reviewed = read_review(path)
    except OSError as error:
        raise CannotStart(f"cannot read {path}: {error}") from None
    if any(r.requirement_text and r.requirement_text.asil is None for r in reviewed):
        print(
            f"Warning: {path} has no column 'Requirement ASIL', so a changed ASIL "
            "cannot be found",
            file=sys.stderr,
        )
    return reviewed
