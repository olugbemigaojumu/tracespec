"""The `tracespec` command. Each subcommand has its own module."""

import argparse
import sys

from tracespec.cli import check, export, generate, matrix, update
from tracespec.cli.common import CANNOT_START, CannotStart
from tracespec.excel import ExcelError
from tracespec.importers import ImportFailed
from tracespec.llm import ConfigError
from tracespec.review import ReviewError


def main(argv: list[str] | None = None) -> int:
    # Requirements may contain characters an older Windows console cannot show.
    # Print a "?" for those instead of crashing.
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="replace")

    parser = argparse.ArgumentParser(prog="tracespec")
    commands = parser.add_subparsers(required=True, metavar="command")
    for module in (check, generate, export, matrix, update):
        module.add_command(commands)

    args = parser.parse_args(argv)
    try:
        return args.run(args)  # set by the add_command of the chosen command
    except (CannotStart, ConfigError, ExcelError, ImportFailed, ReviewError) as error:
        print(error, file=sys.stderr)
        return CANNOT_START
