---
title: Database migrations
tags: [engineering, internal]
updated: 2026-04-30
---
Migrations must be safe to run while the old release is still serving traffic.

## Expand and contract
Add new columns as nullable first, deploy code that writes both, backfill, then remove the old column in a later release.

## Review rules
Every migration needs approval from a database owner and a plan for how long it will run. Migrations that lock a table for more than 1 second are rejected.

## Running migrations
The pipeline runs migrations before the application deploy. Never run a migration by hand in production.
