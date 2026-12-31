"""`tracespec matrix`: create the traceability matrix from a review workbook."""

import argparse
from datetime import datetime, timezone
from pathlib import Path

from tracespec.cli.common import (
    ALL_SUCCEEDED,
    check_output,
    read_requirements,
    read_review_file,
)
from tracespec.excel import save_workbook
from tracespec.trace import Coverage, Matrix, build_matrix
from tracespec.trace.matrix_workbook import build_matrix_workbook


def add_command(commands: argparse._SubParsersAction) -> None:
    command = commands.add_parser(
        "matrix", help="create the traceability matrix from a review workbook"
    )
    command.add_argument("file", type=Path, help="review workbook (.xlsx)")
    command.add_argument(
        "--requirements", type=Path, required=True, help="requirements file (.csv or .xlsx)"
    )
    command.add_argument("--out", type=Path, required=True, help="matrix workbook (.xlsx)")
    command.add_argument(
        "--force", action="store_true", help="overwrite an existing matrix workbook"
    )
    command.set_defaults(run=run)


def run(args: argparse.Namespace) -> int:
    check_output(args.out, args.force, inputs=[args.file, args.requirements])
    requirements = read_requirements(args.requirements)
    matrix = build_matrix(requirements, read_review_file(args.file))
    workbook = build_matrix_workbook(
        matrix, str(args.requirements), str(args.file), datetime.now(timezone.utc)
    )
    save_workbook(workbook, args.out)
    _show(matrix)
    print(f"Saved to {args.out}")
    return ALL_SUCCEEDED


def _show(matrix: Matrix) -> None:
    print(f"{matrix.percent_covered} % of {len(matrix.rows)} requirements covered")
    for coverage in Coverage:
        rows = matrix.with_coverage(coverage)
        line = f"  {coverage}: {len(rows)}"
        if rows and coverage is not Coverage.COVERED:
            line += f" ({', '.join(row.requirement.id for row in rows)})"
        print(line)

    for test_cases, meaning in (
        (matrix.unfinished, "Accepted test cases that contain TBD"),
        (matrix.outdated, "Accepted for an earlier version of the requirement"),
        (matrix.unchecked, "Not checked for changes, no requirement text in the review"),
    ):
        if test_cases:
            print(f"{meaning}: {', '.join(test_case.id for test_case in test_cases)}")
    if matrix.outdated:
        print("Use tracespec update to review the outdated test cases again.")
    for item in matrix.unknown:
        test_case = item.test_case
        print(f"Not counted: {test_case.id}, unknown requirement {test_case.requirement_id}")
