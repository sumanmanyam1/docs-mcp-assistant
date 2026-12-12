---
title: Usage metering
tags: [billing, api, public]
updated: 2026-06-10
---
Relay bills by events, and an event is one successful write request.

## What counts
Successful POST, PUT and DELETE requests count as one event each. Reads and failed requests do not count.

## Checking usage
The Usage page updates every 15 minutes. `GET /v1/usage` returns the same numbers for the current period.

## Alerts
Set a usage alert at any percentage of your included events. Relay emails the account owner when the threshold is crossed.
