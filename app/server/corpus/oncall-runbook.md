---
title: On-call runbook
tags: [operations, internal]
updated: 2026-06-25
---
The on-call engineer holds the pager for one week, from Monday 10:00 to the next Monday 10:00.

## Acknowledging pages
Acknowledge a page within 10 minutes. If you do not, it escalates to the secondary engineer, then to the engineering manager.

## First checks
Open the main dashboard, check the status of the latest deploy and look at the error rate by service. Roll back first if a deploy happened in the last hour.

## Handover
Write a handover note in the on-call channel listing open issues, silenced alerts and anything unusual.
