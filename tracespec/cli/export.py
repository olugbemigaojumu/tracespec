"""`tracespec export`: write drafts to an Excel workbook for review."""

import argparse
from pathlib import Path

from pydantic import ValidationError

from tracespec.cli.common import (
    ALL_SUCCEEDED,
    CannotStart,
    check_output,
    read_requirements,
)
from tracespec.excel import save_workbook
from tracespec.generation.results import GenerationResult
from tracespec.review import build_review


def add_command(commands: argparse._SubParsersAction) -> None:
    command = commands.add_parser("export", help="write drafts to Excel for review")
    command.add_argument("file", type=Path, help="result file of tracespec generate")
    command.add_argument(
        "--requirements", type=Path, required=True, help="requirements file (.csv or .xlsx)"
    )
    command.add_argument("--out", type=Path, required=True, help="review workbook (.xlsx)")
    command.add_argument(
        "--force",
        action="store_true",
        help="overwrite an existing workbook and the decisions in it",
    )
    command.set_defaults(run=run)


def run(args: argparse.Namespace) -> int:
    check_output(
        args.out,
        args.force,
        inputs=[args.file, args.requirements],
        warning=" and lose any review decisions in it",
    )
    result = _read_result(args.file)
    requirements = read_requirements(args.requirements)
    save_workbook(build_review(result, requirements), args.out)

    to_check = {f.test_case_id for f in result.number_findings if f.is_warning}
    print(f"{len(result.test_cases)} drafts written to {args.out}")
    if to_check:
        print(f"Drafts to check: {len(to_check)}; see the column 'Number findings'.")
    print("Set the status of each row to accepted or rejected, then save the file.")
    return ALL_SUCCEEDED


def _read_result(path: Path) -> GenerationResult:
    try:
        return GenerationResult.model_validate_json(path.read_bytes())
    except OSError as error:
        raise CannotStart(f"cannot read {path}: {error}") from None
    except ValidationError:
        raise CannotStart(f"{path} is not a result file of tracespec generate") from None
