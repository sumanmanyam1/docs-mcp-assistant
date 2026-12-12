---
title: Secrets management
tags: [security, internal]
updated: 2026-05-12
---
Secrets live in the company vault, never in code or tickets.

## Storing a secret
Create the secret in the vault under the path of your service. Services read secrets at start-up through short-lived credentials.

## Rotation
Database passwords rotate every 30 days and third-party tokens every 90 days. Rotation is automatic where the vendor allows it.

## Leaked secrets
Treat any secret committed to git as leaked. Revoke it, rotate it and tell the security team in the security channel.
