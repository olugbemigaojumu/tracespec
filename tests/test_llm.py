"""Provider tests. The real client runs, but against a fake network."""

import json
import re
from pathlib import Path

import httpx2
import pytest
from dotenv import dotenv_values

from tracespec.llm import ConfigError, ProviderError, config, create_provider, read_settings
from tracespec.llm.mock import MockProvider
from tracespec.llm.openai_compatible import OpenAICompatibleProvider
from tracespec.models import TestCase

ROOT = Path(__file__).parent.parent
MESSAGES = [{"role": "user", "content": "Hello"}]
KEY = "secret-key-123"
OPENAI_SETTINGS = {
    config.PROVIDER: "openai",
    config.BASE_URL: "http://localhost:11434/v1",
    config.MODEL: "some-model",
}


def make_provider(answer, api_key=KEY):
    """`answer` receives the HTTP request and returns the fake response."""
    provider = OpenAICompatibleProvider(
        "http://localhost:11434/v1",
        "some-model",
        api_key,
        http_client=httpx2.Client(transport=httpx2.MockTransport(answer)),
    )
    provider._client.max_retries = 0  # do not wait between attempts in tests
    return provider


def chat_reply(content):
    message = {"role": "assistant", "content": content}
    choice = {"index": 0, "finish_reason": "stop", "message": message}
    return httpx2.Response(200, json={"id": "1", "choices": [choice]})


def test_mock_gives_the_same_valid_marked_drafts_every_time():
    answer = MockProvider().complete(MESSAGES)

    assert answer == MockProvider().complete([])
    drafts = json.loads(answer)["test_cases"]
    assert len(drafts) == 4
    for draft in drafts:
        assert TestCase(id="T", requirement_id="R", **draft).title.startswith("[MOCK]")


def test_successful_request():
    requests = []

    def answer(request):
        requests.append(request)
        return chat_reply("Hi")

    assert make_provider(answer).complete(MESSAGES) == "Hi"
    assert str(requests[0].url) == "http://localhost:11434/v1/chat/completions"
    assert requests[0].headers["authorization"] == f"Bearer {KEY}"
    body = json.loads(requests[0].content)
    assert (body["model"], body["messages"]) == ("some-model", MESSAGES)


def test_without_a_key_another_tools_key_is_not_sent(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "key-for-another-server")
    headers = []

    def answer(request):
        headers.append(str(request.headers.raw))
        return chat_reply("Hi")

    assert make_provider(answer, api_key=None).complete(MESSAGES) == "Hi"
    assert "key-for-another-server" not in headers[0]


def test_empty_answer_is_returned_as_empty_text():
    assert make_provider(lambda request: chat_reply(None)).complete(MESSAGES) == ""


@pytest.mark.parametrize(
    ("status", "message"), [(401, "authentication failed"), (404, "refused the request")]
)
def test_refused_request_does_not_reveal_the_key(status, message):
    def answer(request):
        return httpx2.Response(status, json={"error": {"message": f"problem with {KEY}"}})

    with pytest.raises(ProviderError, match=message) as failure:
        make_provider(answer).complete(MESSAGES)
    assert KEY not in str(failure.value)


def test_unreachable_server():
    def answer(request):
        raise httpx2.ConnectError("connection refused")

    with pytest.raises(ProviderError, match="cannot reach http://localhost:11434/v1"):
        make_provider(answer).complete(MESSAGES)


@pytest.mark.parametrize(
    "response",
    [
        httpx2.Response(200, text="<html>", headers={"content-type": "text/html"}),
        httpx2.Response(200, text="<html>", headers={"content-type": "application/json"}),
        httpx2.Response(200, json={"unexpected": True}),
    ],
)
def test_wrong_kind_of_server(response):
    with pytest.raises(ProviderError, match="TRACESPEC_BASE_URL"):
        make_provider(lambda request: response).complete(MESSAGES)


def test_shown_address_hides_credentials():
    provider = OpenAICompatibleProvider("https://me:pw@example.com:8000/v1?key=x", "m")

    assert provider.address == "https://example.com:8000/v1"


def test_no_provider_chosen():
    with pytest.raises(ConfigError, match="mock or openai"):
        create_provider({})


def test_unknown_provider():
    with pytest.raises(ConfigError, match="unknown provider 'gemini'; choose mock or openai"):
        create_provider({}, "gemini")


@pytest.mark.parametrize("setting", [config.BASE_URL, config.MODEL])
@pytest.mark.parametrize("value", [None, ""])
def test_missing_setting_is_named(setting, value):
    with pytest.raises(ConfigError, match=setting):
        create_provider(OPENAI_SETTINGS | {setting: value})


def test_address_must_be_complete():
    with pytest.raises(ConfigError, match="http://"):
        create_provider(OPENAI_SETTINGS | {config.BASE_URL: "localhost:11434"})


def test_key_is_optional_and_chosen_name_overrides_the_settings():
    assert create_provider(OPENAI_SETTINGS).model == "some-model"
    assert create_provider(OPENAI_SETTINGS, "mock").name == "mock"


def test_environment_variables_win_over_the_env_file(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text(f"{config.MODEL}=from-file\n{config.API_KEY}=a$b\n", encoding="utf-8")
    monkeypatch.delenv(config.API_KEY, raising=False)
    monkeypatch.setenv(config.MODEL, "from-environment")

    settings = read_settings(env_file)

    assert settings[config.MODEL] == "from-environment"
    assert settings[config.API_KEY] == "a$b"


def test_documented_settings_match_the_code():
    names = {config.PROVIDER, config.BASE_URL, config.MODEL, config.API_KEY}
    example = dotenv_values(ROOT / ".env.example")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")

    assert set(example) == names
    assert not example[config.API_KEY]
    assert set(re.findall(r"TRACESPEC_[A-Z_]+", readme)) == names
