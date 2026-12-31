"""`tracespec generate`: create draft test cases from requirements."""

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

from tracespec.cli.common import (
    ALL_SUCCEEDED,
    SOME_FAILED,
    CannotStart,
    check_output,
    read_requirements,
)
from tracespec.generation import generate
from tracespec.generation.number_check import check_numbers
from tracespec.generation.results import Failure, GenerationResult, save_result
from tracespec.llm import LLMProvider, create_provider, read_settings
from tracespec.models import Requirement


def add_command(commands: argparse._SubParsersAction) -> None:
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
    command.set_defaults(run=run)


def run(args: argparse.Namespace) -> int:
    requirements, provider = _prepare(args)
    return _generate(args, requirements, provider)


def _prepare(args: argparse.Namespace) -> tuple[list[Requirement], LLMProvider]:
    """Do every check that is possible before the first request."""
    check_output(args.out, args.force, inputs=[args.file])
    requirements = read_requirements(args.file)
    if args.only:
        unknown = set(args.only) - {r.id for r in requirements}
        if unknown:
            raise CannotStart(f"not in {args.file}: {', '.join(sorted(unknown))}")
        requirements = [r for r in requirements if r.id in args.only]

    return requirements, create_provider(read_settings(), args.provider)


def _generate(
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
