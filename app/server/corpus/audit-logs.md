---
title: Audit logs
tags: [security, accounts, public]
updated: 2026-06-18
---
Audit logs record who changed what in an account.

## What is recorded
Logins, key creation and revocation, role changes, webhook changes and plan changes. Each entry has an actor, an action, a timestamp and an IP address.

## Retention
Entries are kept for 400 days. Export them with `GET /v1/audit_logs` or as CSV from Settings, then Security.

## Access
Only Owners and Admins can read audit logs.
