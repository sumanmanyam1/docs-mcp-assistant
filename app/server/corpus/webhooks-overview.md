---
title: Webhooks overview
tags: [webhooks, api, public]
updated: 2026-03-30
---
Webhooks push events to your server so you do not need to poll the API.

## Registering an endpoint
Add an HTTPS URL under Settings, then Webhooks. Plain HTTP endpoints are rejected. Each account can register up to 10 endpoints.

## Event types
Common events are `invoice.paid`, `invoice.failed`, `member.added` and `key.revoked`. Subscribe an endpoint to only the types it needs.

## Payload format
The body is JSON with the fields `id`, `type`, `created` and `data`. The `id` is unique per event and is the value to use for deduplication.
