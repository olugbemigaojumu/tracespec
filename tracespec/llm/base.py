"""The one interface every language model provider implements."""

from abc import ABC, abstractmethod

# Chat messages in the common form: {"role": "system" | "user" | ..., "content": text}
Messages = list[dict[str, str]]


class ProviderError(Exception):
    """The provider could not be reached or refused the request."""


class LLMProvider(ABC):
    """Turns a prompt into text, and nothing more.

    Prompts, validation and retries live in `tracespec.generation`, so they
    behave the same for every provider.
    """

    name: str
    model: str
    address: str  # where the requirements are sent, shown to the user

    @abstractmethod
    def complete(self, messages: Messages) -> str:
        """Return the model's answer, or raise ProviderError."""
