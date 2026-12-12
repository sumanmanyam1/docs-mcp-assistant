# Deploy guide (D1)

How to go from a clean checkout to a working, authenticated MCP server on AgentCore Runtime,
then run the smoke test and tear everything down.

> **Status (2026-12-12): not yet run.** The commands were checked against the installed tools
> (agentcore CLI 1.6.0, AWS CLI 2.36.43) and the AgentCore documentation, but have not been
> executed against AWS. Update this file with anything that differs on the first real deploy.

Every step marked **⚠️ AWS** creates, changes or deletes resources, or costs money. Before the
first one, confirm the account (step 2), and stop if it isn't the intended one.

Sources:
- AgentCore MCP contract, invoke URL and 401 behaviour:
  https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-mcp.html (read 2026-12-12)
- JWT inbound auth with Cognito:
  https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-oauth.html (read 2026-12-11)

---

## 0. Prerequisites

| Tool | Check |
|---|---|
| uv | `uv --version` |
| AWS CLI v2 with credentials for the target account | `aws --version` |
| AgentCore CLI (Node.js) | `agentcore --version` (1.6.0 used here) |
| `jq` (to URL-encode the runtime ARN) | `jq --version` |

Region is **us-east-1** (decision D2). Export it once per shell:

```bash
export AWS_REGION=us-east-1
```

## 1. Clean checkout and offline tests

```bash
git clone https://github.com/sumanmanyam1/docs-mcp-assistant.git
cd docs-mcp-assistant
uv run --project app/agent pytest          # expect: 84 passed, no AWS needed
```

## 2. Confirm the AWS account (read-only)

```bash
aws sts get-caller-identity
```

Check that `Account` is the account you intend to use, and write it down. Every later
command acts on this account. If it's wrong, fix your AWS profile before continuing.

## 3. ⚠️ AWS: create the budget (S1), before anything else

Follow `docs/budget-setup.md`: USD 10 per month and 4 e-mail alerts. Save the proof as
`evidence/budget.png` or `evidence/budget-arn.txt`.

## 4. ⚠️ AWS: enable the model in Bedrock

In the Bedrock console (us-east-1), go to **Model access** and enable **Claude Sonnet 4**.
Then confirm the exact model id (decision D2 says "likely
`us.anthropic.claude-sonnet-4-20250514-v1:0`", not yet verified):

```bash
aws bedrock list-inference-profiles --region us-east-1 \
  --query "inferenceProfileSummaries[?contains(inferenceProfileId,'claude-sonnet-4')].inferenceProfileId"
```

Record the id in `docs/decisions.md` (D2).

## 5. ⚠️ AWS: create Cognito (D9)

The **Lite** tier is free for up to 10,000 monthly active users. The app client has no
secret and allows username and password login.

```bash
POOL_ID=$(aws cognito-idp create-user-pool --pool-name p05-docs-mcp \
  --user-pool-tier LITE --user-pool-tags course-project=P05 \
  --query UserPool.Id --output text)

CLIENT_ID=$(aws cognito-idp create-user-pool-client --user-pool-id "$POOL_ID" \
  --client-name p05-assistant --no-generate-secret \
  --explicit-auth-flows ALLOW_USER_PASSWORD_AUTH ALLOW_REFRESH_TOKEN_AUTH \
  --query UserPoolClient.ClientId --output text)

aws cognito-idp admin-create-user --user-pool-id "$POOL_ID" \
  --username "<your-email>" --message-action SUPPRESS

read -s -p "New password: " PW; echo
aws cognito-idp admin-set-user-password --user-pool-id "$POOL_ID" \
  --username "<your-email>" --password "$PW" --permanent
unset PW

echo "POOL_ID=$POOL_ID CLIENT_ID=$CLIENT_ID"
```

The password is typed at a hidden prompt, so it never lands in shell history or a file
inside the repo.

## 6. Switch the runtime to JWT auth

In `agentcore/agentcore.json`, add these fields to the `docs_server` runtime, replacing the
two placeholders:

```json
"authorizerType": "CUSTOM_JWT",
"authorizerConfiguration": {
  "customJwtAuthorizer": {
    "discoveryUrl": "https://cognito-idp.us-east-1.amazonaws.com/<POOL_ID>/.well-known/openid-configuration",
    "allowedClients": ["<CLIENT_ID>"]
  }
}
```

The pool id and client id are identifiers, not secrets, so they can be committed.

## 7. ⚠️ AWS: deploy

```bash
agentcore deploy 2>&1 | tee evidence/deploy-log.txt
agentcore status
```

On the first deploy, the CLI creates the `default` target from the current account and
region, and bootstraps CDK if needed. `agentcore status` shows the runtime ARN.

## 8. Build the invoke URL

```bash
RUNTIME_ARN="<runtime ARN from agentcore status>"
ENCODED=$(echo -n "$RUNTIME_ARN" | jq -sRr '@uri')
echo "https://bedrock-agentcore.us-east-1.amazonaws.com/runtimes/$ENCODED/invocations?qualifier=DEFAULT"
```

## 9. Prove that an unauthenticated call is rejected (R4.1, demo scenario 5)

```bash
curl -s -i -X POST "<invoke URL>" -H 'Content-Type: application/json' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}' | head -5
```

Expected: `HTTP/1.1 401 Unauthorized` with a `WWW-Authenticate: Bearer ...` header. Save the
output in `evidence/smoke-test.txt`.

## 10. Configure and run the assistant locally

Copy `app/agent/.env.local.example` to `app/agent/.env.local` and fill it in:

```
DOCS_MCP_URL=<invoke URL>
BEDROCK_MODEL_ID=<id from step 4>
AWS_REGION=us-east-1
COGNITO_CLIENT_ID=<CLIENT_ID>
COGNITO_USERNAME=<your-email>
COGNITO_PASSWORD=<password>
```

Then start the assistant:

```bash
uv run --project app/agent python app/agent/main.py
```

## 11. ⚠️ AWS (costs money): smoke test, demo scenarios 1 and 2

```bash
curl -s -X POST http://127.0.0.1:8080/invocations -H 'Content-Type: application/json' \
  -d '{"prompt": "How do I rotate the API key?"}'          # expect status "verified"
curl -s -X POST http://127.0.0.1:8080/invocations -H 'Content-Type: application/json' \
  -d '{"prompt": "What is the refund policy for hardware?"}' # expect status "unknown"
```

Append each output, its time and its latency to `evidence/smoke-test.txt`. Take the request
ids from the traces.

## 12. Observability evidence (D3, D4)

```bash
agentcore traces --help     # pick the trace of a successful call and of the rejected call
agentcore logs --help
```

Save them as `evidence/trace-success.*` and `evidence/trace-rejected-or-limited.*`. Record the
services used in `evidence/services.txt`.

## 13. ⚠️ AWS: teardown (D5)

The CLI has no `destroy` command. Per `agentcore deploy --help`, `--yes` removes the
target's stack when the project declares nothing to deploy:

```bash
agentcore remove all --yes                        # empties agentcore.json (local edit)
agentcore deploy --yes 2>&1 | tee evidence/teardown-log.txt
git checkout agentcore/agentcore.json             # restore the config in the repo

aws cognito-idp delete-user-pool --user-pool-id "$POOL_ID" | tee -a evidence/teardown-log.txt
```

Prove that nothing tagged is left. The project and the user pool carry `course-project=P05`.

```bash
aws resourcegroupstaggingapi get-resources --region us-east-1 \
  --tag-filters Key=course-project,Values=P05 | tee evidence/tag-search.txt
```

Expected: `"ResourceTagMappingList": []`. The tagging index can take a few minutes to update.

The CDK bootstrap stack (`CDKToolkit`) is shared account infrastructure, not part of this
project, so leave it. The next day, check Cost Explorer filtered by the tag and fill in
section 5 of `docs/cost-estimate.md`.
