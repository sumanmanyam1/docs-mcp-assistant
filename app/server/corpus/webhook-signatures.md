---
title: Verifying webhook signatures
tags: [webhooks, security, public]
updated: 2026-04-02
---
Always verify that a webhook really came from Relay.

## Signature header
Each delivery carries `Relay-Signature` in the form `t=<timestamp>,v1=<hex digest>`. The digest is an HMAC-SHA256 of `<timestamp>.<raw body>` using your endpoint signing secret.

## Verification steps
Recompute the digest from the raw request body, compare it in constant time and reject the request if the timestamp is older than 5 minutes. Parsing the JSON before hashing breaks the check.

## Rotating the signing secret
Roll the secret under Settings, then Webhooks. The old secret stays valid for 24 hours so you can deploy without dropping events.
