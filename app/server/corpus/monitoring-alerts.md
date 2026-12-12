---
title: Monitoring and alerts
tags: [operations, internal]
updated: 2026-06-02
---
Alerts should be actionable and tied to customer impact.

## Standard alerts
Page when the API error rate is above 2 percent for 5 minutes or when p95 latency is above 800 ms for 10 minutes. Send a ticket, not a page, for disk usage above 80 percent.

## Alert ownership
Every alert has an owning team and a runbook link. Alerts without a runbook are not allowed in production.

## Silencing
Silence an alert for at most 24 hours and write the reason in the silence comment.
