---
title: Feature flags
tags: [engineering, internal]
updated: 2026-04-17
---
Feature flags decouple deploying code from releasing it.

## Creating a flag
Add the flag in the flag console with an owner and an expiry date. Flags default to off in production.

## Rollout steps
Enable for staff, then 1 percent, 10 percent, 50 percent and 100 percent of accounts, waiting at least one hour between steps.

## Cleanup
Remove the flag and its dead code within 30 days of reaching 100 percent. Expired flags create a ticket for the owner automatically.
