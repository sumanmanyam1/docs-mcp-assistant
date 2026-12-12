---
title: Production launch checklist
tags: [launch, public]
updated: 2026-06-01
---
Run through this list before switching a project to live keys.

## Checklist
Confirm that webhook signatures are verified, that keys are loaded from a secrets manager, that retries use backoff and that idempotency keys are sent on every write.

## Monitoring
Alert on a rise in 5xx responses and on 429 responses. Log the `request_id` from every failed call.

## Go live
Replace `rl_test_` keys with `rl_live_` keys and run one small real transaction before you announce the launch.
