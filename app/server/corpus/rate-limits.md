---
title: Rate limits
tags: [api, public]
updated: 2026-04-20
---
The Relay API limits traffic per key to protect all customers.

## Default limits
The Starter plan allows 60 requests per minute. The Growth plan allows 600 requests per minute. The Scale plan allows 6,000 requests per minute. Bursts up to twice the limit are tolerated for 10 seconds.

## Limit headers
Every response includes `X-RateLimit-Limit`, `X-RateLimit-Remaining` and `X-RateLimit-Reset`. The reset value is a Unix timestamp.

## Handling 429
When you exceed the limit the API returns HTTP 429 with a `Retry-After` header in seconds. Wait that long, then retry with exponential backoff and jitter.
