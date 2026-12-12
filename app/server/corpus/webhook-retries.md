---
title: Webhook delivery and retries
tags: [webhooks, public]
updated: 2026-03-30
---
Relay expects your endpoint to answer with a 2xx status within 5 seconds.

## Retry schedule
A failed delivery is retried 8 times with growing delays: 1 minute, 5 minutes, 30 minutes, 2 hours, 6 hours, 12 hours, 24 hours and 48 hours. After the last attempt the event is marked failed.

## Disabled endpoints
An endpoint that fails every delivery for 7 days is disabled and the account owner receives an email. Re-enable it under Settings, then Webhooks.

## Replaying events
Failed events stay available for 30 days. Use the Replay button on the event or the `POST /v1/events/{id}/replay` call.
