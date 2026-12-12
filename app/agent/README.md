# Documentation assistant

Answers a question about the Markdown docs using the MCP server's `search_docs` and `read_doc`
tools. Every sentence must cite a section read in the same request (ADR-001); a deterministic
verifier checks this and regenerates once before marking the answer `unverified` (ADR-002).
On the Core track the assistant runs locally; only the server is deployed (`agentcore/agentcore.json`).

## Layout

- `main.py`: entrypoint. `POST /invocations` with `{"prompt": "<question>"}` returns
  `{answer, citations, status, usage, limits_hit}`.
- `assistant/agent.py`: the agent loop and MCP client (one per request, ADR-004).
- `assistant/verifier.py`: citation checks.
- `assistant/budget.py`, `assistant/limits.py`: per-request caps (R6).
- `assistant/auth.py`: Cognito login; sends the access token as a bearer header (D9).
- `model/load.py`: Bedrock model from `BEDROCK_MODEL_ID` and `AWS_REGION`.

## Settings

Copy `.env.local.example` to `.env.local` (git-ignored) and fill it in. `main.py` loads it at
start-up; variables already set in your shell win over the file. `ASSISTANT_ENV_FILE` points to a
different file, and an empty value turns loading off (the tests do this).

```
uv run python main.py          # serves http://127.0.0.1:8080/invocations
```

Ask a question:

```
curl -s -X POST http://127.0.0.1:8080/invocations -H 'Content-Type: application/json' \
     -d '{"prompt": "How do I rotate an API key?"}'
```

Each real question calls Bedrock and costs money (see `docs/cost-estimate.md`). The offline
tests use a scripted model and cost nothing: `pytest` from the project root.
