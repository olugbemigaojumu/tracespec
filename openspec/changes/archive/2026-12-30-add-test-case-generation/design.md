# Design

## Context

Milestone 1 provides `load_requirements()` and the `Requirement` and `TestCase` models, which already hold the value rules. There is no command line and no network code. No Ollama installation or API key is available on the development machine. See `proposal.md` for motivation.

## Goals / Non-Goals

**Goals:**
- A provider interface small enough that adding Azure later touches only `tracespec/llm/`.
- Every test runs offline.

**Non-Goals:**
- Parallel requests, caching, resuming a run, or cost estimates.
- Judging whether drafts are good tests; that is the reviewer's job.

## Decisions

### The provider only turns a prompt into text
```
requirement ─> prompt ─> provider.complete(messages) ─> text ─> parse + validate ─> TestCase
                              ▲                                      │
                              └──────── retry with the error ────────┘
```
`complete(messages) -> str` is the whole interface. Prompts, parsing and retries live in `tracespec/generation/`, so every provider behaves the same. *Alternative:* a provider that returns test cases, which would repeat validation in each one.

### Official `openai` client with a configurable base URL
It handles timeouts and retries of temporary network errors, and has an Azure variant for later. *Alternative:* hand-written HTTP calls, fewer dependencies but more error handling to get wrong. Ollama is reached through its OpenAI-compatible address (`http://localhost:11434/v1`).

### Plain JSON requested in the prompt, then validated
Strict structured-output features differ between servers, and many local ones lack them. Asking for JSON and validating with pydantic works everywhere. A surrounding code fence is stripped; anything else invalid is retried.

### Settings
`TRACESPEC_PROVIDER`, `TRACESPEC_BASE_URL`, `TRACESPEC_MODEL`, `TRACESPEC_API_KEY`. `--provider` overrides the first. There is deliberately no default provider (mock drafts could pass for real ones) and no default address (requirements could reach a public cloud by accident). `.env` is read by the command only, from the current folder, so tests are not affected by a developer's file.

### The tool owns identity
The model supplies only test content. Ids and `requirement_id` are set in code, so a model mistake cannot create a false trace link.

### A result file, not a database
The result is one JSON file, written through a temporary file and then renamed, so an interrupted write cannot leave half a file. Milestone 3 and the review step can read it. It is rewritten after each requirement, so stopping a long run keeps finished drafts; unprocessed requirements are listed as not generated.

### Layout
`tracespec/llm/` (`base.py`, `mock.py`, `openai_compatible.py`, `config.py`), `tracespec/generation/` (`prompts.py`, `parsing.py`, `generator.py`, `results.py`) and `tracespec/cli.py` using `argparse`.

### Testing the real adapter without a network
Tests give the `openai` client a fake HTTP transport, so the real request and error handling code runs.

## Risks / Trade-offs

- [Small local models often return invalid JSON or wrong technique names] → Retry with the error; failures are reported per requirement.
- [Models invent limits for vague requirements] → The prompt asks for `TBD`; review remains mandatory.
- [Requirement text could contain instructions to the model] → It is marked as data in the prompt, and only validated test fields are kept.
- [One rejected request, such as an over-long requirement, stops the run] → Simple and safe for now; `--only` can generate the rest.
- [Not yet tried against a real model] → Follow-up trial with Ollama or an API key before showing results to anyone.
