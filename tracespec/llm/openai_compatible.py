"""Provider for servers that offer the OpenAI chat API, including Ollama."""

from urllib.parse import urlsplit

import httpx2
import openai

from tracespec.llm.base import LLMProvider, Messages, ProviderError


class OpenAICompatibleProvider(LLMProvider):
    name = "openai"

    def __init__(
        self,
        base_url: str,
        model: str,
        api_key: str | None = None,
        http_client: httpx2.Client | None = None,  # lets tests avoid the network
    ):
        self.model = model
        # Shown on screen, so leave out any user name, password or query.
        url = urlsplit(base_url)
        self.address = f"{url.scheme}://{url.netloc.rpartition('@')[2]}{url.path}"

        self._api_key = api_key
        self._client = openai.OpenAI(
            base_url=base_url,
            # Local servers need no key, but the client insists on a value. A
            # placeholder also stops it from picking up OPENAI_API_KEY and
            # sending that key to a different server.
            api_key=api_key or "not-needed",
            http_client=http_client,
        )

    def complete(self, messages: Messages) -> str:
        try:
            response = self._client.chat.completions.create(
                model=self.model, messages=messages
            )
            return response.choices[0].message.content or ""
        except openai.AuthenticationError:
            raise ProviderError(
                f"authentication failed at {self.address}; check TRACESPEC_API_KEY"
            ) from None
        except openai.APIConnectionError as error:
            raise ProviderError(
                f"cannot reach {self.address}: {self._without_key(error)}"
            ) from None
        except openai.OpenAIError as error:
            raise ProviderError(
                f"{self.address} refused the request: {self._without_key(error)}"
            ) from None
        # Raised when the answer is, for example, a web page instead of a reply.
        except (AttributeError, IndexError, TypeError, ValueError):
            raise ProviderError(
                f"{self.address} did not answer like an OpenAI-compatible API; "
                "check TRACESPEC_BASE_URL (it usually ends in /v1)"
            ) from None

    def _without_key(self, error: Exception) -> str:
        """Servers sometimes repeat the key in their error message."""
        text = str(error)
        return text.replace(self._api_key, "***") if self._api_key else text
