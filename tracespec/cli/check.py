"""`tracespec check`: find requirements that are hard to test."""

import argparse
from pathlib import Path

from tracespec.cli.common import ALL_SUCCEEDED, check_output, read_requirements
from tracespec.excel import save_workbook
from tracespec.models import Requirement
from tracespec.quality import Level, QualityFinding, check_requirement
from tracespec.quality.report import build_quality_report


def add_command(commands: argparse._SubParsersAction) -> None:
    command = commands.add_parser(
        "check", help="find vague words, missing units and missing values in requirements"
    )
    command.add_argument("file", type=Path, help="requirements file (.csv or .xlsx)")
    command.add_argument("--out", type=Path, help="also write the findings to Excel (.xlsx)")
    command.add_argument(
        "--force", action="store_true", help="overwrite an existing findings workbook"
    )
    command.set_defaults(run=run)


def run(args: argparse.Namespace) -> int:
    if args.out:
        check_output(args.out, args.force, inputs=[args.file])
    checked = [(r, check_requirement(r)) for r in read_requirements(args.file)]
    _show(checked)
    if args.out:
        save_workbook(build_quality_report(checked), args.out)
        print(f"Saved to {args.out}")
    return ALL_SUCCEEDED


def _show(checked: list[tuple[Requirement, list[QualityFinding]]]) -> None:
    problems = hints = 0
    for requirement, findings in checked:
        if not findings:
            continue
        if any(finding.level is Level.PROBLEM for finding in findings):
            problems += 1
        else:
            hints += 1
        print(f"{requirement.id} {requirement.title}")
        for finding in findings:
            quoted = f'"{finding.text}": ' if finding.text else ""
            print(f"  {finding.level}: {quoted}{finding.message}")

    if not problems and not hints:
        print(f"Nothing found in {len(checked)} requirements.")
    else:
        print(
            f"{len(checked)} requirements: {problems} with problems, {hints} with only "
            f"hints, {len(checked) - problems - hints} without findings"
        )
    print("The rules cannot find every weakness, such as a contradiction.")
