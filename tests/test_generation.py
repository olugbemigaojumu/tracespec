import json

import pytest

from tracespec.generation import generate
from tracespec.generation.parsing import InvalidResponse, parse_test_cases
from tracespec.generation.prompts import EXAMPLE_ANSWER, build_messages
from tracespec.llm import ProviderError
from tracespec.models import Requirement, Technique


def make_requirements(count):
    return [
        Requirement(id=f"BCM-{n:03d}", title=f"Title {n}", description=f"Text {n}")
        for n in range(1, count + 1)
    ]


# Prompt


def test_request_contains_requirement_and_instructions():
    requirement = Requirement(
        id="BCM-001",
        title="Cold start",
        description="Operate at -40 °C.",
        type="functional",
        asil="B",
        component="Power",
    )

    system, user = (message["content"] for message in build_messages(requirement))

    for text in ("BCM-001", "Cold start", "-40 °C", "functional", '"asil": "B"', "Power"):
        assert text in user
    for technique in Technique:
        assert technique in system
    assert "Never invent limits" in system
    assert "TBD" in system


def test_example_in_the_prompt_is_a_valid_answer_without_invented_values():
    test_cases = parse_test_cases(EXAMPLE_ANSWER, "EXAMPLE")

    assert len(test_cases) == 2
    assert "TBD" in test_cases[0].expected_result
    assert not any(character.isdigit() for character in EXAMPLE_ANSWER)


# Parsing


@pytest.mark.parametrize("fence", ["{}", "```json\n{}\n```", "```\n{}\n```\n"])
def test_valid_answer_with_or_without_code_fence(make_answer, fence):
    test_cases = parse_test_cases(fence.replace("{}", make_answer({}, {})), "BCM-001")

    assert [t.id for t in test_cases] == ["TC-BCM-001-01", "TC-BCM-001-02"]


def test_ids_from_the_model_are_ignored(make_answer):
    answer = make_answer({"id": "X1", "requirement_id": "BCM-999"})

    test_case = parse_test_cases(answer, "BCM-001")[0]

    assert (test_case.id, test_case.requirement_id) == ("TC-BCM-001-01", "BCM-001")


@pytest.mark.parametrize(
    ("answer", "reason"),
    [
        ("Here are your tests!", "not valid JSON"),
        ("", "not valid JSON"),
        ('{"test_cases": []}', "no list of test cases"),
        ("[]", "no list of test cases"),
        ('{"test_cases": ["text"]}', "test case 1: not a JSON object"),
    ],
)
def test_unusable_answer_is_rejected(answer, reason):
    with pytest.raises(InvalidResponse, match=reason):
        parse_test_cases(answer, "BCM-001")


def test_one_invalid_test_case_rejects_the_whole_answer(make_answer):
    with pytest.raises(InvalidResponse, match="test case 2: 'technique'.*decision_table"):
        parse_test_cases(make_answer({}, {"technique": "guesswork"}), "BCM-001")


def test_missing_field_is_named(make_answer):
    data = json.loads(make_answer())
    del data["test_cases"][0]["steps"]

    with pytest.raises(InvalidResponse, match="'steps'"):
        parse_test_cases(json.dumps(data), "BCM-001")


# Generator


def test_one_request_per_requirement(scripted_provider, make_answer):
    provider = scripted_provider([make_answer({}, {}), make_answer()])

    first, second = generate(make_requirements(2), provider)

    assert [t.requirement_id for t in first.test_cases] == ["BCM-001", "BCM-001"]
    assert [t.id for t in second.test_cases] == ["TC-BCM-002-01"]
    assert len(provider.requests) == 2


def test_recovers_on_retry_and_tells_the_model_what_was_wrong(
    scripted_provider, make_answer
):
    provider = scripted_provider(["not json", make_answer()])

    outcome = next(generate(make_requirements(1), provider))

    assert outcome.error is None
    assert len(outcome.test_cases) == 1
    retry = provider.requests[1]
    assert retry[:2] == provider.requests[0]
    assert retry[2]["content"] == "not json"
    assert "not valid JSON" in retry[3]["content"]


def test_three_invalid_answers_fail_only_that_requirement(scripted_provider, make_answer):
    provider = scripted_provider(["bad", "bad", "bad", make_answer()])

    first, second = generate(make_requirements(2), provider)

    assert first.test_cases == []
    assert "after 3 attempts" in first.error
    assert "not valid JSON" in first.error
    assert len(second.test_cases) == 1


def test_provider_failure_stops_requests_and_keeps_drafts(scripted_provider, make_answer):
    provider = scripted_provider([make_answer()] * 5 + [ProviderError("server is down")])

    outcomes = list(generate(make_requirements(27), provider))

    assert len(provider.requests) == 6
    assert all(o.test_cases for o in outcomes[:5])
    assert outcomes[5].error == "server is down"
    assert len(outcomes) == 27
    assert all("not attempted" in o.error for o in outcomes[6:])
