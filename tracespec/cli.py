"""The `tracespec` command."""

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

from tracespec.generation import generate
from tracespec.generation.number_check import check_numbers
from tracespec.generation.results import Failure, GenerationResult, save_result
from tracespec.importers import ImportFailed, load_requirements
from tracespec.llm import ConfigError, LLMProvider, create_provider, read_settings
from tracespec.models import Requirement

ALL_SUCCEEDED = 0
SOME_FAILED = 1
CANNOT_START = 2


class CannotStart(Exception):
    """Something is wrong before the first request; nothing has been sent."""


def main(argv: list[str] | None = None) -> int:
    # Requirements may contain characters an older Windows console cannot show.
    # Print a "?" for those instead of crashing.
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="replace")

    args = _parse_arguments(argv)
    try:
        requirements, provider = _prepare(args)
        return _run(args, requirements, provider)
    except (CannotStart, ConfigError, ImportFailed) as error:
        print(error, file=sys.stderr)
        return CANNOT_START


def _parse_arguments(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="tracespec")
    commands = parser.add_subparsers(required=True, metavar="command")

    command = commands.add_parser(
        "generate", help="generate draft test cases from a requirements file"
    )
    command.add_argument("file", type=Path, help="requirements file (.csv or .xlsx)")
    command.add_argument("--out", type=Path, required=True, help="result file (JSON)")
    command.add_argument("--provider", help="mock or openai; overrides TRACESPEC_PROVIDER")
    command.add_argument(
        "--only",
        action="append",
        metavar="ID",
        help="generate for this requirement only (can be repeated)",
    )
    command.add_argument(
        "--force", action="store_true", help="overwrite an existing result file"
    )
    return parser.parse_args(argv)


def _prepare(args: argparse.Namespace) -> tuple[list[Requirement], LLMProvider]:
    """Do every check that is possible before the first request."""
    if args.out.exists():
        if not args.force:
            raise CannotStart(f"{args.out} already exists; use --force to overwrite it")
        # Even --force must never destroy the requirements themselves.
        if args.file.exists() and args.out.samefile(args.file):
            raise CannotStart("--out must not be the requirements file")

    imported = load_requirements(args.file)
    for warning in imported.warnings:
        print(f"Warning: {warning}", file=sys.stderr)

    requirements = imported.requirements
    if args.only:
        unknown = set(args.only) - {r.id for r in requirements}
        if unknown:
            raise CannotStart(f"not in {args.file}: {', '.join(sorted(unknown))}")
        requirements = [r for r in requirements if r.id in args.only]

    return requirements, create_provider(read_settings(), args.provider)


def _run(
    args: argparse.Namespace, requirements: list[Requirement], provider: LLMProvider
) -> int:
    result = GenerationResult(
        source_file=str(args.file),
        provider=provider.name,
        model=provider.model,
        created_at=datetime.now(timezone.utc),
    )
    # Every requirement counts as failed until its drafts exist. If the run is
    # interrupted, the file still says which requirements have none.
    failures = {r.id: "not generated: the run was interrupted" for r in requirements}

    def save() -> None:
        result.failures = [
            Failure(requirement_id=id, reason=reason) for id, reason in failures.items()
        ]
        save_result(result, args.out)

    try:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        save()  # finds an unwritable location before any request is paid for
    except OSError as error:
        raise CannotStart(f"cannot write {args.out}: {error}") from None

    total = len(requirements)
    requirement_by_id = {r.id: r for r in requirements}
    drafts_to_check = 0
    print(f"Provider: {provider.name}, model: {provider.model}")
    print(f"Requirements are sent to: {provider.address}")

    try:
        for number, outcome in enumerate(generate(requirements, provider), start=1):
            if outcome.error is None:
                result.test_cases.extend(outcome.test_cases)
                del failures[outcome.requirement_id]
                status = f"{len(outcome.test_cases)} drafts"

                requirement = requirement_by_id[outcome.requirement_id]
                to_check = 0
                for test_case in outcome.test_cases:
                    findings = check_numbers(requirement, test_case)
                    result.number_findings.extend(findings)
                    if any(finding.is_warning for finding in findings):
                        to_check += 1
                if to_check:
                    status += f", {to_check} to check"
                drafts_to_check += to_check
            else:
                failures[outcome.requirement_id] = outcome.error
                status = f"FAILED: {outcome.error}"
            save()
            print(f"[{number}/{total}] {outcome.requirement_id}: {status}", flush=True)
    except KeyboardInterrupt:
        print("Stopped.", file=sys.stderr)
    except OSError as error:
        print(f"Stopped, cannot write {args.out}: {error}", file=sys.stderr)
        return SOME_FAILED

    print(
        f"{len(result.test_cases)} drafts for {total - len(failures)} of {total} "
        f"requirements, {len(failures)} failed. Saved to {args.out}"
    )
    if drafts_to_check:
        print(
            f"Drafts to check: {drafts_to_check}. They contain numbers that the "
            "requirement does not support; see number_findings in the file."
        )
    return SOME_FAILED if failures else ALL_SUCCEEDED


if __name__ == "__main__":
    sys.exit(main())
