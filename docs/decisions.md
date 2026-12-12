# Decision log: P05 Documentation service over MCP

Status: local build only. Entries marked **PENDING** need an AWS-side choice or a documentation citation before deploying.

## D1. Citations must point to sections the assistant read
- Date: 2026-12-08
- Context / question: R5.2 says every citation must match a chunk id returned by a tool call. A search hit only carries a 200-character snippet.
- Options considered:
  1. Accept any chunk id returned by any tool call (search hits included).
  2. Accept only chunk ids returned by a successful `read_doc` call.
- Decision and reason: option 2. The glossary defines a citation as pointing to a chunk the assistant actually read, and a snippet is too short to support a claim.
- Consequences / what could go wrong: the model must spend one tool call per cited section. The cap is 8 tool calls per request, for example 2 searches and 6 reads.
- Evidence: `tests/test_assistant.py::test_citation_to_a_chunk_never_read_is_not_verified`, `::test_only_successful_read_doc_results_count_as_read`.

## D2. Model and region
- **CHOSEN (2026-12-11, rationale not recorded):** Claude Sonnet 4, region us-east-1. Model id not yet verified against the account (likely `us.anthropic.claude-sonnet-4-20250514-v1:0`). Cost estimate and price check deferred to before the first real-model run. The model id and region are read from `BEDROCK_MODEL_ID` and `AWS_REGION`, never hard-coded (scoring deduction X1). Record the chosen values and the reason (price, latency, tool-use quality) here once chosen.

## D3. Reused code (C10)
- None. The index, tools, verifier and request budget were written for this project. The Strands agent scaffold from `agentcore create` was kept for `model/load.py` and `main.py`, both rewritten.

## D4. Verifier: deterministic only
- Date: 2026-12-08
- Context / question: R5.4 allows a deterministic checker, a sub-agent, or both. The Core tier requires a deterministic one.
- Options considered: regex plus a registry of read chunk ids; a sub-agent that judges support.
- Decision and reason: deterministic. A sentence is accepted only if it carries a citation and every citation was read in this request. A citation written after the full stop belongs to the sentence before it.
- Consequences / what could go wrong: it proves a citation exists and was read, not that the sentence is actually supported by the section. A sub-agent layer (bonus B1) would cover that.
- UNKNOWN replies: accepted only in the form `UNKNOWN. Try searching: term, term` with no citations and at least one keyword term of at most 3 words. The text returned to the caller is built by code from those terms, so a claim hidden in the model's reply never reaches the user. A malformed reply is regenerated once like any failed check. Remaining gap: a claim could still hide inside a 3-word search term, which is a very small channel.
- Evidence: `tests/test_verifier.py` (18 cases, including one bug found and fixed: a citation after the full stop was attached to the next sentence).

## D5. Failed verification: regenerate once, then return `unverified`
- Context / question: what to return when the check fails twice (design section 6).
- Decision and reason: the answer text is returned with `status: "unverified"` and an empty `citations` list, so a client cannot mistake it for a checked answer. The caller decides whether to show it.
- Evidence: `tests/test_assistant.py::test_citation_to_a_chunk_never_read_is_not_verified` (exactly 3 model calls: draft, one regeneration).

## D6. Chunking by `##` heading, own BM25
- Date: 2026-12-08
- Context / question: R2.1 asks for BM25 or equivalent with no embeddings.
- Options considered: a BM25 library; a small implementation in `server/index.py`.
- Decision and reason: own implementation (about 30 lines), no dependency to ship in the server image. Chunks are the `##` sections; text before the first heading becomes an `overview` section. Document title and section title count toward ranking.
- Consequences / what could go wrong: the stop-word list is short and English-only. A small suffix stemmer (`stem` in `index.py`) maps word forms to one root, for example retry, retries and retrying. It is crude: it can merge unrelated words and does not handle irregular forms.
- Evidence: `eval/recall.py`, see `docs/search-quality.md`.

## D7. One MCP client per request
- Context / question: design decision 3, session management in a Runtime that serves several requests.
- Decision and reason: create the client, open the session, and close it inside each request. No shared mutable state, so any instance can serve any request. The cost is one connection setup per request.

## D8. Deviations from the Core-tier design
- `list_sources` is not implemented (SHOULD tier). The assistant allow-list contains only `search_docs` and `read_doc`.
- No tag-based visibility (R4.3, SHOULD tier). `server/acl.py` does not exist. The `tags` argument of `search_docs` is a caller-supplied filter, not an access control.
- The server uses `FastMCP` from `mcp` 1.30 (`mcp.server.fastmcp`). The design mentions `MCPServer` for `mcp` 2.x; the installed version is 1.30.
- Wrong-typed arguments (for example `k="abc"`) reach our own validation through `SkipValidation`, so callers get `{error, message}` and the advertised schema keeps its types. A call that omits a required argument entirely is still rejected by the MCP framework with its own message, because the schema marks the argument as required.
- Parameter descriptions are set with `Annotated[..., Field(description=...)]`. `FastMCP` ignores the docstring `Args:` section, which a contract test caught.

## D9. How the assistant authenticates to the server runtime
- **RESOLVED 2026-12-11:** JWT bearer token from Amazon Cognito (Core path, R4.1/R4.2). Source: https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-oauth.html (read 2026-12-11): SigV4 is the runtime default; JWT is recommended for production with an identity provider. One Cognito user; username and password read from the git-ignored `.env.local`, never hard-coded. The assistant fetches a fresh token at startup. SigV4 can be added later as bonus B2. Cognito cost: USD 0. Lite/Essentials tiers have a free tier of 10,000 MAU per month that does not expire (https://aws.amazon.com/cognito/pricing/, read 2026-12-11); do not choose Plus, which has no free tier. Use user-password login, not machine-to-machine (M2M token requests are billed). Implemented 2026-12-12 in `app/agent/assistant/auth.py` (USER_PASSWORD_AUTH, access token reused until 60 s before expiry; `DOCS_MCP_TOKEN` overrides; no settings = no token for local runs), tests in `tests/test_auth.py`. Reconfirmed 2026-12-12 after considering SigV4: SigV4 would also need a least-privilege IAM identity (R4.2), so it saves no setup. Not yet created; creation must pass the Compass target confirmation gate. Original note: Locally the server needs no authentication. Options are a JWT bearer token from an OIDC provider (the Core-tier path) or IAM SigV4 (bonus B2). Record the choice, the reason, and the AgentCore documentation page (URL and date read).

## D10. AgentCore MCP contract (R3.1)
- **RESOLVED 2026-12-11.** Source: https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-mcp.html (read 2026-12-11). AgentCore expects the MCP server at `0.0.0.0:8000/mcp`; stateless Streamable HTTP is supported (`stateless_http=True`); mcp v1 is usable if pinned `>=1.30,<2`. Set `protocolConfiguration.serverProtocol=MCP` on the runtime. Deploy must set `HOST=0.0.0.0` (code default is 127.0.0.1). A `/ping` health check returning `{"status":"Healthy"}` is recommended; implemented 2026-12-12. `agentcore/agentcore.json` (2026-12-12) declares one runtime, `docs_server` (CodeZip, `app/server`, `app.py`, protocol MCP, env HOST=0.0.0.0, PORT=8000; dependencies in `app/server/pyproject.toml`). The scaffold's assistant runtime was removed: on the Core track the assistant runs locally. The runtime authorizer is still the default AWS_IAM; switch to CUSTOM_JWT (Cognito discoveryUrl + allowedClients) once Cognito exists, before the deploy that is graded for R4. Original note: Cite the AgentCore Runtime MCP page that confirms the port and path. The server currently serves `/mcp` and, in a container, would bind `0.0.0.0:8000` (`HOST` and `PORT` environment variables). Not yet checked against the documentation.

## D11. Local demo web page (an addition outside the requirements)
- Date: 2026-12-12
- Context / question: the owner wanted a page to show the search and citation part of the project during a demo. Requirements section 7 lists "a web UI" as out of scope, and design.md has no UI component.
- Options considered: no page (demo with curl only); a page served by the MCP server; a separate web server.
- Decision and reason: one static page, `app/web/index.html` (React from the unpkg CDN, no build step), served by the MCP server at `/ui` with three read-only JSON routes (`/ui/api/meta`, `/ui/api/search`, `/ui/api/read`). The routes call the same `search_docs` and `read_doc` functions, so the page shows exactly what the assistant sees. No AI, and no question answering: a chat tab was built and then removed, because without a model it would only show made-up answers.
- Safety: the routes are registered only when `SERVE_UI=1`, so the deployed runtime exposes only `/mcp` and `/ping`. Document text is rendered as text, never as HTML, because the corpus contains an injection document.
- Consequences / what could go wrong: it earns no marks and is extra code to explain. It needs internet for the CDN. The page was compiled and its routes tested, but it has only been checked by hand in a browser by the owner.
- Evidence: `tests/test_web_ui.py` (off by default, same results as the tools, no raw HTML).

## D12. Study and reviewer documentation
- Date: 2026-12-12
- Decision and reason: added `docs/project-notes.md` (concepts, requirements map, limits, practice questions), `docs/architecture-local.svg` and `docs/architecture-aws.svg` (official AWS Architecture Icons, release 07312026), `docs/deploy.md` (D1), and a top-level `README.md`. They support viva items V1 to V3 and let a grader run the project from a clean checkout. The earlier combined `docs/architecture.svg` was removed, because the two diagrams replace it. A line-by-line code walkthrough is kept by the owner as a local study file and is not part of the repository.
- Consequences: the documents must be updated when the code changes. Line numbers in the walkthrough match the code as of 2026-12-12.

## D13. Settings loading and resource tags
- Date: 2026-12-12
- Settings: `app/agent/main.py` loads `app/agent/.env.local` with `python-dotenv` (`override=False`, so shell variables win). `ASSISTANT_ENV_FILE` changes the path, and an empty value turns loading off. The tests set it to empty so they can never use real credentials. Reason: the assistant was removed from `agentcore.json` (D10), so `agentcore dev` no longer loads a settings file for it.
- Tags: `agentcore/agentcore.json` has the project tag `course-project=P05`, and the Cognito pool is created with the same tag (`docs/deploy.md` step 5). Reason: the teardown proof (D5 in the scoring sheet) is a tag search that must come back empty. Not yet confirmed that the CLI applies the project tag to every resource it creates. Check with the tag search after the first deploy.
