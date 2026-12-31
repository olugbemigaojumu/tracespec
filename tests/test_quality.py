import re
from pathlib import Path

import pytest
from openpyxl import load_workbook

from tracespec import cli
from tracespec.importers import load_requirements
from tracespec.models import Requirement
from tracespec.quality import Level, check_requirement

EXAMPLES = Path(__file__).parent.parent / "examples"


def found(description, level):
    requirement = Requirement(id="R1", title="Title", description=description)
    return [f.text for f in check_requirement(requirement) if f.level is level]


@pytest.mark.parametrize(
    ("description", "problems"),
    [
        # Vague words
        ("Respond as fast as possible within 5 s.", ["as fast as possible"]),
        ("Reduce it appropriately within 5 s.", ["appropriately"]),
        ("At low vehicle speed, stop within 5 s.", ["low vehicle speed"]),
        ("At high temperatures, stop within 5 s.", ["high temperatures"]),
        ("Dim quickly within 5 s, but not too Quickly.", ["quickly", "Quickly"]),
        ("Dim quickly, then stop quickly within 5 s.", ["quickly"]),
        ("Switch on the low beam within 5 s.", []),
        ("Measure the low beam current within 5 s.", []),
        ("The output goes low after time 5 s ± 1 s.", []),
        ("In SLOW or FAST speed mode, stop within 5 s.", []),
        # Missing units
        ("Warn below 11.8.", ["11.8"]),
        ("Start above 80 and stop below 70 °C.", ["80"]),
        ("Warn below 11.8 for more than 5 s.", ["11.8"]),
        ("Warn between 5 and 10.", ["10"]),
        ("Retry at most 3 times.", []),
        ("Wipe with at most 45 wipes per minute.", []),
        ("Tighten with 4 to 6 Nm.", []),
        ("Tighten with 4-6 Nm.", []),
        ("Run at 21 ± 1 °C.", []),
        ("The level is at most 105 dB.", []),
        ("Send CAN1 message BCM-019 within 5 ms.", []),
        # Open values
        ("Respond within TBD ms.", ["TBD"]),
        ("Respond within ?? ms, tbc.", ["??", "tbc"]),
    ],
)
def test_problems(description, problems):
    assert found(description, Level.PROBLEM) == problems


@pytest.mark.parametrize(
    ("description", "hints"),
    [
        ("Retry after 10 s.", ["10 s"]),
        ("Wait less than 5 s and 10 s later stop.", ["10 s"]),
        ("Reduce the voltage to 5 V.", ["5 V"]),
        ("Send it every 100 ms and every 100 ms again.", ["100 ms"]),
        ("Respond within 200 ms.", []),
        ("Open by at least 125 mm.", []),
        ("Works from 4 mm to 200 mm.", []),
        ("Works at 4 mm to 200 mm.", []),
        ("Works between 4 mm and 200 mm.", []),
        ("Works at 4-200 mm.", []),
        ("Stay on 30 s ± 1 s.", []),
        ("Sample at 100 Hz (±2 Hz).", []),
        ("Supply 12 V nominal, tolerance +/- 5 %.", []),
        ("Wait 10 s, then heat to 21 °C ± 1 °C.", ["10 s"]),
        ("Stay on for 30 s.", []),
        ("A pull of 300 ms or longer.", []),
        ("Draw ≤ 2 mA, at most 3 mA, a maximum of 4 mA.", []),
    ],
)
def test_missing_tolerance(description, hints):
    assert found(description, Level.HINT) == hints


def test_no_value():
    description = "In reverse, the BCM shall activate the rear wiper."
    requirement = Requirement(id="R1", title="Within 5 s", description=description)

    (finding,) = check_requirement(requirement)

    assert finding.level is Level.HINT
    assert "no value" in finding.message
    assert found("Respond within TBD ms.", Level.HINT) == []


def test_sample_requirements_match_their_documentation():
    problems, only_hints = [], []
    for requirement in load_requirements(EXAMPLES / "bcm_requirements.csv").requirements:
        levels = {finding.level for finding in check_requirement(requirement)}
        if Level.PROBLEM in levels:
            problems.append(requirement.id)
        elif levels:
            only_hints.append(requirement.id)

    readme = (EXAMPLES / "README.md").read_text(encoding="utf-8")
    weak_section = readme.split("## Deliberately weak requirements")[1]
    assert problems == re.findall(r"^\| (BCM-\d{3}) \|", weak_section, flags=re.MULTILINE)
    assert len(only_hints) <= 6


# The command

CSV = (
    "id,title,description\n"
    "R1,Dim,Dim quickly and smoothly\n"
    "R2,Retry,Retry after 10 s\n"
    "R3,Stop,Stop within 5 s\n"
)


def test_check_shows_findings(write_csv, capsys):
    path = write_csv(CSV)
    before = path.read_bytes()

    assert cli.main(["check", str(path)]) == 0

    output = capsys.readouterr().out
    assert 'R1 Dim\n  problem: "quickly": vague' in output
    assert '  problem: "smoothly": vague' in output
    assert 'R2 Retry\n  hint: "10 s": exact value without a tolerance' in output
    assert "3 requirements: 1 with problems, 1 with only hints, 1 without" in output
    assert "cannot find every weakness" in output
    assert path.read_bytes() == before


def test_check_without_findings(write_csv, capsys):
    path = write_csv("id,title,description\nR3,Stop,Stop within 5 s\n")

    assert cli.main(["check", str(path)]) == 0

    output = capsys.readouterr().out
    assert "Nothing found in 1 requirements." in output
    assert "cannot find every weakness" in output


def test_check_needs_a_valid_file(write_csv, tmp_path, capsys):
    path = write_csv("id,title,description\nR1,,Stop\n")

    assert cli.main(["check", str(path), "--out", str(tmp_path / "f.xlsx")]) == 2
    assert "title" in capsys.readouterr().err
    assert not (tmp_path / "f.xlsx").exists()


def test_report(write_csv, tmp_path):
    out = tmp_path / "findings.xlsx"

    assert cli.main(["check", str(write_csv(CSV)), "--out", str(out)]) == 0

    header, *rows = load_workbook(out).active.iter_rows(values_only=True)
    rows = [dict(zip(header, row)) for row in rows]
    # Two problems and the hint that there is no value.
    assert [r["Requirement ID"] for r in rows] == ["R1", "R1", "R1", "R2"]
    assert {r["Description"] for r in rows[:3]} == {"Dim quickly and smoothly"}
    assert rows[0] == {
        "Requirement ID": "R1",
        "Title": "Dim",
        "Description": "Dim quickly and smoothly",
        "Level": "problem",
        "Text": "quickly",
        "Finding": "vague; say how this can be measured",
        "Comment": None,
    }
    assert rows[2]["Text"] is None


def test_existing_report_is_kept_unless_forced(write_csv, tmp_path):
    path, out = write_csv(CSV), tmp_path / "findings.xlsx"
    out.write_bytes(b"old")

    assert cli.main(["check", str(path), "--out", str(out)]) == 2
    assert out.read_bytes() == b"old"
    assert cli.main(["check", str(path), "--out", str(out), "--force"]) == 0


def test_report_never_overwrites_the_requirements(write_csv):
    path = write_csv(CSV)
    before = path.read_bytes()

    assert cli.main(["check", str(path), "--out", str(path), "--force"]) == 2
    assert path.read_bytes() == before
