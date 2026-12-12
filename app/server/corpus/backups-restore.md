---
title: Backups and restore
tags: [data, reliability, public]
updated: 2026-02-27
---
Relay backs up customer databases automatically.

## Backup schedule
Full backups run daily at 02:00 UTC and write-ahead logs are shipped every 5 minutes, so the recovery point objective is 5 minutes.

## Restore requests
Point-in-time restore is available for the last 35 days. The recovery time objective is 4 hours.

## Customer-initiated restore
Scale customers can request a restore of a single project from support. Starter and Growth customers can restore the whole account only.
