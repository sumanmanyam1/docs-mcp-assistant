# Decision backlog
| # | Decision | Status | Blocks |
|---|---|---|---|
| D2 | Model id and region (read from `BEDROCK_MODEL_ID`, `AWS_REGION`; never hard-coded). Check model availability in ap-south-1. | Chosen: Claude Sonnet 4, us-east-1 (model id via `BEDROCK_MODEL_ID`, unverified; cost estimate not yet updated) | Cost estimate update, deploy |
| D9 | Assistant-to-server auth: JWT bearer (core path) or IAM SigV4 (bonus). Cite AgentCore docs. | Resolved 2026-12-11: JWT bearer via Amazon Cognito (see decisions.md D9). Cognito not yet created | Cognito setup, deploy |
| D10 | AgentCore Runtime MCP contract: port and path (currently `/mcp`, 0.0.0.0:8000). Cite docs. | Resolved 2026-12-11: `0.0.0.0:8000/mcp` confirmed (see decisions.md D10) | none |
| S1 | Create AWS Budget (USD 10, 4 alerts; thresholds are an assumption). See `docs/budget-setup.md`. | Not done | First deploy |

Any deploy or budget creation must pass the Compass target confirmation gate first. `context.json` has no `cloud_account_map` yet.
