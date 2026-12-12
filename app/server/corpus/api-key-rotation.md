---
title: Rotating API keys
tags: [security, public]
updated: 2026-06-12
---
Relay API keys should be rotated every 90 days. Rotation never causes downtime because two keys can be active at once.

## Rotate a key
Open Settings, then API Keys, and choose Create new key. Deploy the new key to your services. When traffic on the old key drops to zero, choose Revoke on the old key. Revoked keys stop working within 60 seconds.

## Rotation schedule
Keys older than 90 days show an amber warning in the dashboard. Keys older than 180 days are disabled automatically after a 14 day notice by email.

## If a key leaks
Revoke the key immediately from Settings, then API Keys. Review the audit log for requests made with it and contact security if you see unknown activity.
