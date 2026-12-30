# Tasks

## 1. Providers

- [x] 1.1 Add `openai` and `python-dotenv` to `pyproject.toml`; verify installation succeeds and the existing tests pass
- [x] 1.2 Add the provider interface and the mock provider in `tracespec/llm/`; verify tests show the mock is deterministic, offline, valid and marked `[MOCK]`
- [x] 1.3 Add the OpenAI-compatible provider; verify tests with a fake HTTP transport cover a successful request, no API key, rejected key (key absent from the error) and unreachable server
- [x] 1.4 Add provider selection and settings; verify tests cover no provider, unknown provider and each missing setting
- [x] 1.5 Document the settings in `README.md` with an example for Ollama and for a hosted API, and add a `.env.example` without secrets; verify every documented name matches the code and `.env` stays ignored

## 2. Generation

- [x] 2.1 Add the prompt builder; verify a test checks the requirement fields, the four techniques and the `TBD` instruction are included
- [x] 2.2 Add response parsing with tool-assigned ids; verify tests cover code fences, invalid JSON, empty list, one invalid test case and wrong ids from the model
- [x] 2.3 Add the generator with retries and provider-failure handling; verify tests with a scripted fake provider cover recovery, three invalid responses and a server failing mid-run

## 3. Command line

- [x] 3.1 Add the result file model and safe writing; verify tests cover content, UTF-8 units and that no partial file remains
- [x] 3.2 Add `tracespec generate` with `--out`, `--provider`, `--only` and `--force`, and the `tracespec` script entry; verify tests cover every scenario in the `generation-cli` spec
- [x] 3.3 Add usage instructions to `README.md` and `output/` to `.gitignore`; verify the documented mock command runs as written and produces drafts for 27 requirements

## 4. Milestone check

- [x] 4.1 Run the full test suite in a fresh virtual environment with no model settings; verify all pass and summarise what was built and what comes next

## Workflow follow-up

- Try generation on a few example requirements (`--only`) against a real model, with Ollama or an API key, and judge the draft quality as a tester.
- Review, then archive this change before proposing Milestone 3 (traceability matrix and Excel export).
