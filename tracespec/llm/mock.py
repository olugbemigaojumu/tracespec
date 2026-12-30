"""A provider for demos and tests that needs no model and no network."""

import json

from tracespec.llm.base import LLMProvider, Messages
from tracespec.models import Technique


class MockProvider(LLMProvider):
    """Gives the same answer every time: one placeholder draft per technique."""

    name = "mock"
    model = "mock"
    address = "none (offline)"

    def complete(self, messages: Messages) -> str:
        drafts = [
            {
                # The marker stops a placeholder from passing for a real draft.
                "title": f"[MOCK] Placeholder for {technique.replace('_', ' ')}",
                "preconditions": ["The ECU is powered and in its default state"],
                "steps": ["Apply the stimulus", "Observe the output"],
                "expected_result": "The output matches the requirement",
                "technique": technique,
                "priority": "medium",
            }
            for technique in Technique
        ]
        return json.dumps({"test_cases": drafts})
