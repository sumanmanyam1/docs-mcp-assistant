# Cost estimate: P05 Documentation service over MCP

Date: 2026-12-08, updated 2026-12-12   Region: **us-east-1** (D2)
Model: **Claude Sonnet 4** on Amazon Bedrock (D2). Price assumption: USD 3 per 1M input tokens and USD 15 per 1M output tokens (still to confirm, see below).
Price sources:
- AgentCore Runtime: https://aws.amazon.com/bedrock/agentcore/pricing/ (read 2026-12-08, re-read 2026-12-12). Consumption prices: arm USD 0.1276 per vCPU-hour and USD 0.0169 per GB-hour; x86 USD 0.1505 per vCPU-hour and USD 0.0199 per GB-hour. The page shows one table, with no separate us-east-1 prices. The arm values are used below. With x86 the Runtime line becomes USD 0.33 instead of 0.28, which changes the totals by less than USD 0.10. Billed per second, no CPU charge while the agent waits on I/O. AgentCore Identity is free with Runtime.
- Model price: **not yet confirmed from AWS.** https://aws.amazon.com/bedrock/pricing/ loads model prices in the browser, so they could not be read with a script on 2026-12-12. Third-party price roundups (December 2026) list Sonnet-class models between USD 2.20 and USD 3.00 per 1M input tokens and USD 11 to USD 15 per 1M output tokens. The upper end is used here so the estimate errs high. Before the first real-model run, open the page, select US East (N. Virginia), and replace these values with the Claude Sonnet 4 prices.
- Amazon Cognito: https://aws.amazon.com/cognito/pricing/ (read 2026-12-11). The Lite and Essentials tiers have a free tier of 10,000 monthly active users that does not expire. One user, so USD 0. User-password login is used; machine-to-machine token requests, which are billed, are not used.
- CloudWatch: **not looked up.** The USD 0.50 per GB figure below is an assumption.

## 1. Scenarios and token budget

Token counts are my estimates from the system prompt (about 350 tokens), the two tool schemas (about 400), search results (about 450 tokens for 5 hits) and a read result (about 300 to 1,100 tokens). Replace them with the measured `usage` values from the first real-model run.

| Scenario | Model calls | Input tokens (sum over calls) | Output tokens (sum) | Model | Est. cost per run |
|---|---|---|---|---|---|
| 1. Verified answer: search, read, answer | 3 | 4,500 | 270 | assumed Sonnet-class | USD 0.0176 |
| 2. Unknown: search, UNKNOWN reply | 2 | 2,100 | 100 | assumed Sonnet-class | USD 0.0078 |
| 5. Call without credentials | 0 | 0 | 0 | none | USD 0 |

`cost per run = input tokens x 3 / 1,000,000 + output tokens x 15 / 1,000,000`
Scenario 1: 4,500 x 3e-6 + 270 x 15e-6 = 0.0135 + 0.00405 = 0.01755. Scenario 2: 2,100 x 3e-6 + 100 x 15e-6 = 0.0063 + 0.0015 = 0.0078.

## 2. AgentCore and other services

| Service | Driver | Quantity expected | Est. cost |
|---|---|---|---|
| AgentCore Runtime (MCP server) | active CPU seconds, GB-seconds of memory | 200 requests at 1 s CPU (1 vCPU) and 60 s of memory (2 GB) each: 200 x (1 x 0.1276/3600 + 60 x 2 x 0.0169/3600) = 200 x 0.0006; plus one hour of deploy and debug time at 1 vCPU and 2 GB: 0.1276 + 2 x 0.0169 = 0.16 | USD 0.28 (allow 0.30) |
| AgentCore Runtime (assistant) | not deployed on the Core track; the assistant runs locally | 0 | USD 0 |
| AgentCore Memory / Code Interpreter / Gateway | not used by this design (`agentcore.json` has `"memories": []`; the unused scaffold `app/agent/memory/` was deleted 2026-12-12) | 0 | USD 0 |
| CloudWatch (logs, traces) | assumed 0.2 GB at USD 0.50 per GB | 0.2 GB | USD 0.10 |
| Other (S3 for the code zip; no ECR with CodeZip) | 100 MB artifact, AWS pricing example gives USD 0.0023 per month | 1 month | USD 0.01 |
| Amazon Cognito user pool (Lite tier) | monthly active users | 1 user (free tier covers 10,000) | USD 0 |

## 3. Worst case

Every cap in the code hit on every request. Per request: 6 model calls (cap), 8 tool calls (cap), each tool result at most about 1,100 tokens. If the first call issues all 8 tools at once, calls 2 to 6 each carry 800 + 8 x 1,100 = 9,600 input tokens: 800 + 5 x 9,600 = 48,800 input tokens. Output at most 500 tokens per call: 3,000.
Cost per request: 48,800 x 3e-6 + 3,000 x 15e-6 = 0.1464 + 0.045 = **USD 0.19**.

`N = 40` real-model requests in total (local and deployed together): 40 x 0.1914 = USD 7.66. Add Runtime at twice the expected value (0.60) and CloudWatch at 1 GB (0.50): **USD 8.76**, which is 88% of the USD 10 budget.

This bound is loose (it assumes the largest possible context on every call), but it shows the budget has little margin if more than about 40 real-model requests run. The Budget alerts below are the control for that.

## 4. Expectation

Plan: 40 real-model requests in total, 24 like scenario 1 and 16 like scenario 2: 24 x 0.01755 + 16 x 0.0078 = 0.42 + 0.12 = USD 0.55.
Expected total: 0.55 (model) + 0.30 (Runtime) + 0.10 (CloudWatch) + 0.01 (S3) = **USD 0.96, about 10% of the USD 10 budget.**

If the real-model request count rises well above 40 during development, redo this section before continuing.

## 5. After the run (fill in next day)

Actual from Cost Explorer (tag `course-project=P05`): USD ____. Difference and reason: ____.
