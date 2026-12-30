"""Turn the model's answer into validated test cases."""

import json
import re

from pydantic import ValidationError

from tracespec.models import TestCase

# The only fields taken from the model. Ids and trace links are set by us, so a
# mistake by the model can never link a test to the wrong requirement.
MODEL_FIELDS = (
    "title",
    "preconditions",
    "steps",
    "expected_result",
    "technique",
    "priority",
)

# Many models wrap JSON in a Markdown block: ```json ... ```
_CODE_FENCE = re.compile(r"```\w*\s*\n(.*?)\n?\s*```", re.DOTALL)


class InvalidResponse(Exception):
    """The answer cannot be used; the message says why."""


def parse_test_cases(answer: str, requirement_id: str) -> list[TestCase]:
    """Return every test case in the answer, or raise if any part is invalid."""
    text = answer.strip()
    fenced = _CODE_FENCE.fullmatch(text)
    if fenced:
        text = fenced.group(1)

    try:
        data = json.loads(text)
    except json.JSONDecodeError as error:
        raise InvalidResponse(f"the answer is not valid JSON: {error}") from None

    drafts = data.get("test_cases") if isinstance(data, dict) else None
    if not isinstance(drafts, list) or not drafts:
        raise InvalidResponse("the answer has no list of test cases in 'test_cases'")

    test_cases = []
    problems = []
    for number, draft in enumerate(drafts, start=1):
        if not isinstance(draft, dict):
            problems.append(f"test case {number}: not a JSON object")
            continue
        content = {name: draft[name] for name in MODEL_FIELDS if name in draft}
        try:
            test_cases.append(
                TestCase(
                    id=f"TC-{requirement_id}-{number:02d}",
                    requirement_id=requirement_id,
                    **content,
                )
            )
        except ValidationError as error:
            for problem in error.errors():
                field = ".".join(str(part) for part in problem["loc"])
                problems.append(f"test case {number}: '{field}': {problem['msg']}")

    if problems:
        raise InvalidResponse("\n".join(problems))
    return test_cases
