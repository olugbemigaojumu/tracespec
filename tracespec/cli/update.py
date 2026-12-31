"""`tracespec update`: bring a review up to date with changed requirements."""

import argparse
from pathlib import Path

from tracespec.cli.common import (
    ALL_SUCCEEDED,
    check_output,
    read_requirements,
    read_review_file,
)
from tracespec.excel import save_workbook
from tracespec.review import ReviewUpdate, update_review


def add_command(commands: argparse._SubParsersAction) -> None:
    command = commands.add_parser(
        "update", help="copy a review and reset the test cases of changed requirements"
    )
    command.add_argument("file", type=Path, help="review workbook (.xlsx)")
    command.add_argument(
        "--requirements", type=Path, required=True, help="new requirements file (.csv or .xlsx)"
    )
    command.add_argument("--out", type=Path, required=True, help="new review workbook (.xlsx)")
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
    requirements = read_requirements(args.requirements)
    read_review_file(args.file)  # reports a missing file or ASIL column
    update = update_review(args.file, requirements)
    save_workbook(update.workbook, args.out)
    _show(update)
    print(f"Saved to {args.out}")
    return ALL_SUCCEEDED


def _show(update: ReviewUpdate) -> None:
    if update.changed:
        ids = dict.fromkeys(r.test_case.requirement_id for r in update.changed)
        print(f"Changed requirements: {', '.join(ids)}")
        print(f"Test cases that need a new decision: {len(update.changed)}")
    else:
        print("No requirement has changed.")
    if update.unchecked:
        ids = ", ".join(r.test_case.id for r in update.unchecked)
        print(f"Not checked, because the review had no requirement text: {ids}")
    for item in update.unknown:
        test_case = item.test_case
        print(f"Left unchanged: {test_case.id}, unknown requirement {test_case.requirement_id}")
    if update.without_tests:
        ids = ", ".join(r.id for r in update.without_tests)
        print(f"Requirements without test cases in this review: {ids}")
