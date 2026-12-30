"""The result file: drafts, findings and failures of one generation run."""

import os
from datetime import datetime
from pathlib import Path

from pydantic import BaseModel

from tracespec.generation.number_check import NumberFinding
from tracespec.models import TestCase


class Failure(BaseModel):
    requirement_id: str
    reason: str


class GenerationResult(BaseModel):
    source_file: str
    provider: str
    model: str
    created_at: datetime
    test_cases: list[TestCase] = []
    # Empty by default, so that files from earlier versions still load.
    number_findings: list[NumberFinding] = []
    failures: list[Failure] = []


def save_result(result: GenerationResult, path: Path) -> None:
    """Write the file in one step, so a crash cannot leave half a file."""
    temporary = path.with_name(path.name + ".tmp")
    try:
        temporary.write_text(result.model_dump_json(indent=2), encoding="utf-8")
        os.replace(temporary, path)
    finally:
        # Already gone after a successful replace.
        temporary.unlink(missing_ok=True)
