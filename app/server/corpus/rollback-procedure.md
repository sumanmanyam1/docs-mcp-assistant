---
title: Rollback procedure
tags: [engineering, internal]
updated: 2026-05-28
---
Roll back when a release raises errors and the cause is not obvious within 10 minutes.

## Rolling back a service
Run `relayctl rollback <service>` to redeploy the previous image. The command finishes in about 3 minutes.

## Database changes
Rollbacks do not undo database migrations. Only ship migrations that the previous release can still work with.

## After a rollback
Open an incident ticket, post in the engineering channel and block the failing commit from the next release.
