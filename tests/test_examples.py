"""Checks that keep the example data credible and in step with its documentation."""

import re
from pathlib import Path

import pytest

from tracespec.importers import load_requirements

EXAMPLES = Path(__file__).parent.parent / "examples"


@pytest.fixture(scope="module")
def requirements():
    return load_requirements(EXAMPLES / "bcm_requirements.csv").requirements


def test_csv_and_excel_examples_import_identically():
    from_csv = load_requirements(EXAMPLES / "bcm_requirements.csv")
    from_xlsx = load_requirements(EXAMPLES / "bcm_requirements.xlsx")

    assert from_csv == from_xlsx
    assert from_csv.warnings == []


def test_size_and_variety(requirements):
    assert 20 <= len(requirements) <= 30
    assert {"QM", "A", "B", "C"} <= {r.asil for r in requirements}
    assert len({r.component for r in requirements}) > 1


def test_documented_ids_exist(requirements):
    readme = (EXAMPLES / "README.md").read_text(encoding="utf-8")
    documented = set(re.findall(r"BCM-\d{3}", readme))
    weak_section = readme.split("## Deliberately weak requirements")[1]
    weak = re.findall(r"^\| (BCM-\d{3}) \|", weak_section, flags=re.MULTILINE)

    assert len(weak) >= 3
    assert documented <= {r.id for r in requirements}
