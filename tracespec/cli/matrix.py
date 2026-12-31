"""`tracespec matrix`: create the traceability matrix from a review workbook."""

import argparse
from datetime import datetime, timezone
from pathlib import Path

from tracespec.cli.common import (
    ALL_SUCCEEDED,
    CannotStart,
    check_output,
    read_requirements,
)
from tracespec.excel import save_workbook
from tracespec.review import read_review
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
    try:
        reviewed = read_review(args.file)
    except OSError as error:
        raise CannotStart(f"cannot read {args.file}: {error}") from None

    matrix = build_matrix(requirements, reviewed)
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

    if matrix.unfinished:
        ids = ", ".join(test_case.id for test_case in matrix.unfinished)
        print(f"Accepted test cases that contain TBD: {ids}")
    for item in matrix.unknown:
        test_case = item.test_case
        print(f"Not counted: {test_case.id}, unknown requirement {test_case.requirement_id}")
