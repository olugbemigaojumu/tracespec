import json

import pytest
from openpyxl import Workbook

from tracespec.llm import LLMProvider


@pytest.fixture
def write_csv(tmp_path):
    """Write text (or raw bytes) to a temporary CSV file and return its path."""

    def write(content, name="requirements.csv"):
        path = tmp_path / name
        if isinstance(content, str):
            content = content.encode("utf-8")
        path.write_bytes(content)
        return path

    return write


@pytest.fixture
def write_xlsx(tmp_path):
    """Write rows to the first sheet of a temporary workbook and return its path."""

    def write(rows, other_sheet_rows=None, name="requirements.xlsx"):
        workbook = Workbook()
        for row in rows:
            workbook.active.append(row)
        if other_sheet_rows:
            sheet = workbook.create_sheet("other")
            for row in other_sheet_rows:
                sheet.append(row)
        path = tmp_path / name
        workbook.save(path)
        return path

    return write


class ScriptedProvider(LLMProvider):
    """Gives prepared answers in order; an exception in the list is raised."""

    name = "scripted"
    model = "scripted-model"
    address = "http://scripted.test/v1"

    def __init__(self, answers):
        self.answers = list(answers)
        self.requests = []

    def complete(self, messages):
        self.requests.append(messages)
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer


@pytest.fixture
def scripted_provider():
    return ScriptedProvider


@pytest.fixture
def make_answer():
    """Build a model answer with one test case per set of changes given."""

    def make(*changes):
        draft = {
            "title": "Lamp switches on",
            "preconditions": [],
            "steps": ["Set the light switch to LOW"],
            "expected_result": "The low beam is on within 200 ms",
            "technique": "decision_table",
            "priority": "high",
        }
        return json.dumps({"test_cases": [draft | change for change in changes or [{}]]})

    return make
