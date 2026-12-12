# docs-mcp-assistant

An MCP server that searches and reads a team's Markdown documentation, plus an assistant that
answers questions **only from sections it actually read**, with a citation after every
sentence that a deterministic verifier checks.

Course project **P05: Documentation service over MCP** (Core track): the MCP server runs on
AWS Bedrock AgentCore Runtime, and the assistant runs locally and calls it with a Cognito JWT.

> **Status (2026-12-12):** built and tested locally (84 offline tests passing). The AWS deploy
> (Cognito, AgentCore Runtime, smoke test, teardown) has not been done yet.

## How it works

1. You ask the assistant a question.
2. The assistant (Strands agent + Claude Sonnet 4 on Amazon Bedrock) calls two MCP tools:
   `search_docs` to find sections and `read_doc` to read them.
3. The server ranks 183 sections from 46 Markdown files with its own BM25 index.
4. Every sentence of the answer must cite `[doc-id#section]`, and every citation must be a
   section read in this request. If the check fails, the model gets one retry, and the answer
   is then returned as `unverified`.
5. You get `{answer, citations, status: verified | unknown | unverified | error, usage}`.

| Local | AWS |
|---|---|
| ![Local architecture](docs/architecture-local.svg) | ![AWS architecture](docs/architecture-aws.svg) |

## Quick start

Requires [uv](https://docs.astral.sh/uv/). It installs Python and the dependencies from
`app/agent/uv.lock`.

```bash
git clone https://github.com/sumanmanyam1/docs-mcp-assistant.git
cd docs-mcp-assistant

# Offline test suite: no AWS credentials needed, no cost
uv run --project app/agent pytest

# Search quality: recall@5 on the labelled set (target 0.8)
uv run --project app/agent python eval/recall.py

# MCP server on http://127.0.0.1:8000/mcp (health check: /ping)
uv run --project app/agent python app/server/app.py

# Same server with the local demo page at http://127.0.0.1:8000/ui
SERVE_UI=1 uv run --project app/agent python app/server/app.py
```

### Asking real questions (uses Amazon Bedrock, costs about USD 0.02 per question)

```bash
cp app/agent/.env.local.example app/agent/.env.local   # then fill in the values
uv run --project app/agent python app/agent/main.py    # serves http://127.0.0.1:8080/invocations

curl -s -X POST http://127.0.0.1:8080/invocations \
     -H 'Content-Type: application/json' \
     -d '{"prompt": "How do I rotate the API key?"}'
```

For a local run, set `DOCS_MCP_URL=http://127.0.0.1:8000/mcp` and leave the `COGNITO_*`
settings empty. `.env.local` is git-ignored. Never commit real values.

## Project layout

| Path | Contents |
|---|---|
| `app/server/` | MCP server (`app.py`), BM25 index (`index.py`), limits, corpus of 46 docs |
| `app/agent/` | Assistant: entrypoint (`main.py`), agent loop, verifier, budget caps, Cognito login |
| `app/web/` | Local demo page (React). Off unless `SERVE_UI=1`, never deployed |
| `agentcore/` | AgentCore deploy config: one runtime `docs_server`, protocol MCP, CodeZip |
| `tests/` | 84 offline tests with a scripted model and a fake Cognito |
| `eval/` | Labelled search set and recall@5 script |
| `docs/` | Decisions, ADRs, cost estimate, search quality, code walkthrough, study notes, diagrams |
| `evidence/` | Test output and caps proof |

## Key limits (enforced in code, each proved by a test)

6 model calls, 8 tool calls and 90 seconds per question. 1,500-character questions. At most
10 search results. 4,000 characters per read. See `evidence/caps-proof.txt`.

## Documentation

- [Code walkthrough](docs/code-walkthrough.md): every file and function explained
- [Project notes](docs/project-notes.md): concepts, requirements map, limits, practice questions
- [Deploy guide](docs/deploy.md): clean checkout to AgentCore, smoke test and teardown (not yet run)
- [Decision log](docs/decisions.md) and [ADRs](docs/decisions/adr/)
- [Search quality](docs/search-quality.md) · [Cost estimate](docs/cost-estimate.md)
