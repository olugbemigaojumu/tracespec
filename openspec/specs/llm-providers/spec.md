# llm-providers Specification

## Purpose

Lets the user decide which language model receives their requirements, including a local one or an offline mock.

## Requirements

### Requirement: Explicit provider choice
The system SHALL use only a provider the user has chosen, `mock` or `openai`, and SHALL NOT fall back to any default.

#### Scenario: No provider chosen
- **WHEN** generation is started without a provider
- **THEN** it stops with a message naming the available providers, and nothing is sent

#### Scenario: Unknown provider
- **WHEN** the provider is `gemini`
- **THEN** it stops with a message naming the available providers

### Requirement: Configuration from the environment
The `openai` provider SHALL require a server address and a model name, taken with an optional API key from environment variables or a `.env` file. Set environment variables SHALL take precedence over the file.

#### Scenario: Missing setting
- **WHEN** the server address or model name is not set
- **THEN** generation stops and names the missing setting, and nothing is sent

#### Scenario: Local server without a key
- **WHEN** the address is a local Ollama server and no key is set
- **THEN** requests are sent without requiring a key

### Requirement: API keys stay secret
The system MUST NOT write an API key to the screen, to output files or into error messages.

#### Scenario: Rejected key
- **WHEN** the server rejects the API key
- **THEN** the error says authentication failed and does not contain the key

### Requirement: Offline mock provider
The `mock` provider SHALL return the same valid drafts every time without any network access, and SHALL begin each title with `[MOCK]`.

#### Scenario: Demo without a model
- **WHEN** generation runs with `mock` and no network or settings
- **THEN** every requirement receives drafts whose titles begin with `[MOCK]`
