# Proposal

## Why

TraceSpec can load requirements but cannot yet produce anything from them. Milestone 2 adds the core value of the product: draft test cases generated from each requirement, using a language model the customer chooses, including a local one.

## What Changes

- Add a language model provider interface with two providers: an offline mock and an adapter for OpenAI-compatible APIs (which also covers Ollama).
- Configure the provider through environment variables or a `.env` file. No server address is assumed, so requirements are never sent anywhere the user did not configure.
- Generate draft test cases for each requirement, validate them, and retry invalid responses.
- Assign test case ids and requirement links in the tool, never from the model's answer.
- Add a command, `tracespec generate`, that reads a requirements file and saves drafts and failures to a JSON file.

Out of scope: Azure OpenAI, a native Ollama adapter, review (accept, edit, reject), traceability matrix, quality checks, Excel/CSV export and the UI.

## Capabilities

### New Capabilities
- `llm-providers`: Choosing and configuring the language model that TraceSpec sends requirements to.
- `test-case-generation`: Turning requirements into validated draft test cases linked to their requirement.
- `generation-cli`: Running generation from the command line and saving the results.

### Modified Capabilities

None. Generated test cases must satisfy the existing `test-case-definition` spec, which does not change.

## Impact

- New packages `tracespec/llm/` and `tracespec/generation/`, plus a command-line module.
- New dependencies: `openai` (the client library for OpenAI-compatible servers) and `python-dotenv`.
- `README.md` gains configuration and usage instructions; `.gitignore` gains `output/`.
- Using a remote provider sends requirement text to that server and may cost money.
