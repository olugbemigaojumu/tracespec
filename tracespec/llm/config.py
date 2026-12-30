"""Create the provider the user chose, from their settings."""

import os
from collections.abc import Mapping
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import dotenv_values

from tracespec.llm.base import LLMProvider
from tracespec.llm.mock import MockProvider
from tracespec.llm.openai_compatible import OpenAICompatibleProvider

PROVIDER = "TRACESPEC_PROVIDER"
BASE_URL = "TRACESPEC_BASE_URL"
MODEL = "TRACESPEC_MODEL"
API_KEY = "TRACESPEC_API_KEY"

PROVIDER_NAMES = ("mock", "openai")


class ConfigError(Exception):
    """The settings are missing or wrong; nothing has been sent."""


def read_settings(env_file: Path = Path(".env")) -> dict[str, str | None]:
    """Combine the .env file with environment variables, which win."""
    try:
        # interpolate=False keeps a "$" inside a key as it is written.
        from_file = dotenv_values(env_file, interpolate=False, encoding="utf-8-sig")
    except UnicodeDecodeError:
        raise ConfigError(f"{env_file} is not UTF-8; save it as UTF-8") from None
    return {**from_file, **os.environ}


def create_provider(
    settings: Mapping[str, str | None], name: str | None = None
) -> LLMProvider:
    """Create the provider called `name`, or the one named in the settings.

    There is no default: mock drafts could pass for real ones, and a default
    server could receive confidential requirements by accident.
    """
    name = name or settings.get(PROVIDER)
    available = " or ".join(PROVIDER_NAMES)
    if not name:
        raise ConfigError(f"no provider chosen; set {PROVIDER} or --provider to {available}")
    if name == "mock":
        return MockProvider()
    if name != "openai":
        raise ConfigError(f"unknown provider '{name}'; choose {available}")

    missing = [key for key in (BASE_URL, MODEL) if not settings.get(key)]
    if missing:
        raise ConfigError(f"the openai provider needs {' and '.join(missing)}")

    url = urlsplit(settings[BASE_URL])
    if url.scheme not in ("http", "https") or not url.netloc:
        raise ConfigError(f"{BASE_URL} must be a full address starting with http:// or https://")
    return OpenAICompatibleProvider(
        settings[BASE_URL], settings[MODEL], settings.get(API_KEY)
    )
