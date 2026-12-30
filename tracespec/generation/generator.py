"""Generate draft test cases, one requirement at a time."""

from collections.abc import Iterator
from dataclasses import dataclass, field

from tracespec.generation.parsing import InvalidResponse, parse_test_cases
from tracespec.generation.prompts import build_messages, build_retry
from tracespec.llm import LLMProvider, ProviderError
from tracespec.models import Requirement, TestCase

MAX_ATTEMPTS = 3  # the first request and two retries


@dataclass
class Outcome:
    """The result for one requirement: either test cases or an error."""

    requirement_id: str
    test_cases: list[TestCase] = field(default_factory=list)
    error: str | None = None


def generate(requirements: list[Requirement], provider: LLMProvider) -> Iterator[Outcome]:
    """Yield one outcome per requirement, as soon as it is known.

    Yielding lets the caller show progress and save after every requirement.
    """
    provider_failed = False
    for requirement in requirements:
        if provider_failed:
            yield Outcome(
                requirement.id, error="not attempted: the provider failed earlier"
            )
            continue
        try:
            yield Outcome(requirement.id, _generate_one(requirement, provider))
        except InvalidResponse as error:
            yield Outcome(
                requirement.id,
                error=f"no valid answer after {MAX_ATTEMPTS} attempts: {error}",
            )
        except ProviderError as error:
            # The next request would very likely fail in the same way.
            provider_failed = True
            yield Outcome(requirement.id, error=str(error))


def _generate_one(requirement: Requirement, provider: LLMProvider) -> list[TestCase]:
    first_request = build_messages(requirement)
    messages = first_request
    for attempt in range(1, MAX_ATTEMPTS + 1):
        answer = provider.complete(messages)
        try:
            return parse_test_cases(answer, requirement.id)
        except InvalidResponse as error:
            if attempt == MAX_ATTEMPTS:
                raise
            # Only the latest answer is sent back, to keep the request short.
            messages = first_request + build_retry(answer, str(error))
